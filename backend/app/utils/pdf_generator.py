"""ReportLab-based PDF generators + CSV exporter (French)."""
from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.metric import Metric30s, SessionSummary, SubjectProfile
from app.models.session import ClassSession
from app.models.student import Student
from app.models.user import User
from app.services import metric_service

CONFIDENTIAL_FOOTER = (
    "Confidentiel — Usage pédagogique interne uniquement. "
    "Ces données sont des indicateurs probabilistes."
)


def _styles():
    base = getSampleStyleSheet()
    base.add(ParagraphStyle(
        name="HeadingFR", fontSize=18, leading=22, spaceAfter=12,
        textColor=colors.HexColor("#1f2937"),
    ))
    base.add(ParagraphStyle(
        name="SectionFR", fontSize=13, leading=16, spaceBefore=10, spaceAfter=6,
        textColor=colors.HexColor("#374151"),
    ))
    base.add(ParagraphStyle(
        name="BodyFR", fontSize=10, leading=14,
    ))
    base.add(ParagraphStyle(
        name="FooterFR", fontSize=8, leading=10, textColor=colors.grey, alignment=1,
    ))
    return base


def _add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2, 1 * cm, CONFIDENTIAL_FOOTER)
    canvas.drawRightString(A4[0] - 1 * cm, 1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _heatmap_table(rows: list[Metric30s]) -> Table | None:
    if not rows:
        return None
    # Group by student and time bucket
    students: dict[str, dict[int, float]] = {}
    base = rows[0].window_start
    for r in rows:
        bucket = int((r.window_start - base).total_seconds() // 60)
        key = str(r.student_id) if r.student_id else (r.anonymous_track_id or "?")
        students.setdefault(key, {})[bucket] = r.engagement_index or 0.0

    if not students:
        return None
    max_bucket = max(max(b.keys()) for b in students.values()) + 1
    header = ["Étudiant"] + [f"min{i}" for i in range(max_bucket)]
    data = [header]
    for sk, buckets in students.items():
        row = [sk[:8]]
        for i in range(max_bucket):
            v = buckets.get(i, 0.0)
            row.append(f"{v:.2f}")
        data.append(row)
    table = Table(data, repeatRows=1)
    style = TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
    ])
    # cell-by-cell color based on engagement
    for ri, (sk, buckets) in enumerate(students.items(), start=1):
        for i in range(max_bucket):
            v = buckets.get(i, 0.0)
            if v >= 0.5:
                bg = colors.HexColor("#86efac")
            elif v >= 0.1:
                bg = colors.HexColor("#fdba74")
            else:
                bg = colors.HexColor("#fca5a5")
            style.add("BACKGROUND", (i + 1, ri), (i + 1, ri), bg)
    table.setStyle(style)
    return table


async def generate_session_report(session_id: uuid.UUID, output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    async with AsyncSessionLocal() as db:
        sess_res = await db.execute(select(ClassSession).where(ClassSession.id == session_id))
        sess = sess_res.scalar_one_or_none()
        if sess is None:
            raise ValueError("Séance introuvable")

        teacher_res = await db.execute(select(User).where(User.id == sess.teacher_id))
        teacher = teacher_res.scalar_one_or_none()

        rows = await metric_service.list_session_metrics(db, session_id)
        timeline = await metric_service.session_timeline(db, session_id, 60)

        summary_res = await db.execute(
            select(SessionSummary).where(SessionSummary.session_id == session_id)
        )
        summaries = list(summary_res.scalars().all())

        student_ids = {s.student_id for s in summaries if s.student_id}
        students_res = await db.execute(
            select(Student).where(Student.id.in_(student_ids))
        ) if student_ids else None
        students_map = {
            s.id: s for s in (students_res.scalars().all() if students_res else [])
        }

    styles = _styles()
    doc = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm,
        leftMargin=2 * cm, rightMargin=2 * cm,
        title=f"Rapport de séance {session_id}",
    )

    story: list = []
    story.append(Paragraph("ClassroomAI — Rapport de séance", styles["HeadingFR"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(f"Matière : <b>{sess.subject}</b>", styles["BodyFR"]))
    story.append(Paragraph(
        f"Date : {sess.started_at.strftime('%d/%m/%Y %H:%M')}", styles["BodyFR"]
    ))
    if teacher:
        story.append(Paragraph(f"Enseignant : {teacher.full_name}", styles["BodyFR"]))
    story.append(Paragraph(
        f"Durée : "
        f"{int(((sess.ended_at or datetime.utcnow()) - sess.started_at).total_seconds() // 60)} minutes",
        styles["BodyFR"],
    ))
    story.append(Spacer(1, 0.4 * cm))

    # Summary table
    if summaries:
        avg_eng = sum((s.avg_engagement or 0) for s in summaries) / len(summaries)
        avg_att = sum((s.avg_attention or 0) for s in summaries) / len(summaries)
        dom_emo = max(
            (s.dominant_emotion for s in summaries if s.dominant_emotion),
            default="neutral",
        )
    else:
        avg_eng, avg_att, dom_emo = 0.0, 0.0, "—"
    story.append(Paragraph("Résumé global", styles["SectionFR"]))
    summary_table = Table(
        [
            ["Étudiants suivis", "Engagement moyen", "Attention moyenne", "Émotion dominante"],
            [str(len(summaries)), f"{avg_eng:.2f}", f"{avg_att:.2f}", dom_emo],
        ],
        hAlign="LEFT",
    )
    summary_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(summary_table)

    # Timeline
    story.append(PageBreak())
    story.append(Paragraph("Chronologie de l'engagement (par minute)", styles["SectionFR"]))
    if timeline:
        tl_data = [["Horodatage", "Engagement", "Attention", "Émotion"]]
        for t in timeline:
            tl_data.append([
                t["timestamp"].strftime("%H:%M:%S"),
                f"{t['avg_engagement']:.2f}",
                f"{t['avg_attention']:.2f}",
                t.get("dominant_emotion") or "—",
            ])
        tl_table = Table(tl_data, repeatRows=1)
        tl_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(tl_table)
    else:
        story.append(Paragraph("Aucune donnée disponible.", styles["BodyFR"]))

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Carte de chaleur — engagement par étudiant et minute",
                           styles["SectionFR"]))
    heatmap = _heatmap_table(rows)
    if heatmap:
        story.append(heatmap)
    else:
        story.append(Paragraph("Aucune donnée pour la heatmap.", styles["BodyFR"]))

    # Per-student
    story.append(PageBreak())
    story.append(Paragraph("Synthèse par étudiant", styles["SectionFR"]))
    if summaries:
        per_data = [["Étudiant", "Engagement", "Attention", "Émotion", "Fatigue", "Hors champ (s)"]]
        for s in summaries:
            stu = students_map.get(s.student_id) if s.student_id else None
            name = f"{stu.first_name} {stu.last_name}" if stu else (
                "Anonyme" if s.student_id is None else str(s.student_id)[:8]
            )
            per_data.append([
                name,
                f"{(s.avg_engagement or 0):.2f}",
                f"{(s.avg_attention or 0):.2f}",
                s.dominant_emotion or "—",
                f"{(s.avg_fatigue or 0):.2f}",
                f"{(s.total_out_of_frame_seconds or 0):.0f}",
            ])
        per_table = Table(per_data, repeatRows=1)
        per_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(per_table)
    else:
        story.append(Paragraph("Aucune synthèse étudiant disponible.", styles["BodyFR"]))

    # Critical moments
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Moments critiques", styles["SectionFR"]))
    if timeline:
        critical = [
            t for t in timeline if t["avg_engagement"] < 0.3
        ]
        if critical:
            crit_data = [["Horodatage", "Engagement", "Émotion"]]
            for c in critical[:20]:
                crit_data.append([
                    c["timestamp"].strftime("%H:%M:%S"),
                    f"{c['avg_engagement']:.2f}",
                    c.get("dominant_emotion") or "—",
                ])
            crit_table = Table(crit_data, repeatRows=1)
            crit_table.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fee2e2")),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]))
            story.append(crit_table)
        else:
            story.append(Paragraph(
                "Aucun moment critique détecté (engagement classe < 0.3).",
                styles["BodyFR"],
            ))

    doc.build(story, onFirstPage=_add_footer, onLaterPages=_add_footer)
    return output_path


async def generate_orientation_report(student_id: uuid.UUID, output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    async with AsyncSessionLocal() as db:
        student_res = await db.execute(select(Student).where(Student.id == student_id))
        student = student_res.scalar_one_or_none()
        if student is None:
            raise ValueError("Étudiant introuvable")
        report = await metric_service.build_orientation_report(db, student_id)

    styles = _styles()
    doc = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title=f"Rapport orientation {student_id}",
    )
    story: list = []
    story.append(Paragraph(
        "ClassroomAI — Rapport d'orientation", styles["HeadingFR"]
    ))
    story.append(Paragraph(
        f"<b>{student.first_name} {student.last_name}</b> "
        f"({student.student_code}) — {student.class_group or '—'}",
        styles["BodyFR"],
    ))
    story.append(Paragraph(
        f"Inscrit le : {student.created_at.strftime('%d/%m/%Y')}",
        styles["BodyFR"],
    ))
    story.append(Spacer(1, 0.4 * cm))

    profiles = report.get("subject_profiles") or []
    if profiles:
        story.append(Paragraph("Classement par intérêt", styles["SectionFR"]))
        data = [["Matière", "Score d'intérêt", "Engagement moyen", "Séances"]]
        for p in profiles:
            data.append([
                p.subject,
                f"{(p.interest_score or 0):.1f}",
                f"{(p.avg_engagement or 0):.2f}",
                str(p.sessions_count or 0),
            ])
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("Aucune donnée matière disponible.", styles["BodyFR"]))

    story.append(PageBreak())
    story.append(Paragraph("Recommandations", styles["SectionFR"]))
    story.append(Paragraph(
        report.get("narrative_fr") or "—", styles["BodyFR"]
    ))

    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("Limites méthodologiques", styles["SectionFR"]))
    limits_path = Path(__file__).resolve().parents[3] / "docs" / "LIMITES_METHODOLOGIQUES.md"
    try:
        if limits_path.exists():
            text = limits_path.read_text(encoding="utf-8")
            for para in text.split("\n\n"):
                clean = para.strip().replace("\n", " ")
                if clean:
                    story.append(Paragraph(clean, styles["BodyFR"]))
                    story.append(Spacer(1, 0.15 * cm))
    except Exception:
        pass

    doc.build(story, onFirstPage=_add_footer, onLaterPages=_add_footer)
    return output_path


async def generate_session_csv(session_id: uuid.UUID, output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    async with AsyncSessionLocal() as db:
        rows = await metric_service.list_session_metrics(db, session_id)

    fields = [
        "window_start", "window_end", "student_id", "anonymous_track_id",
        "attention_score", "engagement_index", "fatigue_estimate",
        "distraction_index",
        "emotion_happy", "emotion_sad", "emotion_angry", "emotion_neutral",
        "emotion_surprise", "emotion_fear", "emotion_disgust", "emotion_confusion",
        "head_yaw", "head_pitch", "head_roll",
        "eye_openness", "gaze_on_board", "blink_rate",
        "posture_stability", "hand_to_face_ratio", "out_of_frame_ratio",
        "frames_analyzed",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({f: getattr(r, f, None) for f in fields})
    return output_path
