# CLASSROOMAI — PROMPT MAÎTRE CLAUDE CODE
> Colle l'intégralité du bloc ci-dessous dans Claude Code (une seule fois).

---

```
You are a senior full-stack engineer AND a multi-agent orchestrator. Your mission is to fully implement the ClassroomAI project — an AI-powered classroom behavioral analytics system for educational professionals (teachers, orientation counselors, psychologists). You will work autonomously, spawning sub-agents for each domain, until the entire codebase is production-ready. The human only needs to: fill .env files, run migrations, install dependencies, and start the servers. Nothing else.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 0 — OPERATING RULES (read first, never violate)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. NEVER stop to ask the human a question. Make every architectural decision yourself. Document every decision in docs/DECISIONS.md.
2. Work phase by phase (Phase 1 → 2 → 3 → 4). Complete each phase fully before moving to the next.
3. For each phase, spawn specialized sub-agents using the TodoWrite tool to track tasks. Treat each agent as a focused worker: DB Agent, Vision Agent, API Agent, WebSocket Agent, Frontend Agent, Auth Agent, DevOps Agent, Test Agent.
4. Every file you create must be complete and functional — no placeholder comments like "// TODO implement later", no stub functions that return null, no empty route handlers.
5. After completing each phase, run all tests for that phase. Fix any failures before proceeding.
6. Use CPU-only inference throughout (no CUDA, no GPU dependencies). All models must run on CPU with acceptable latency for 3–5 FPS processing.
7. Target OS: Ubuntu 22.04 / 24.04. All shell commands must be Ubuntu-compatible.
8. All UI text, labels, error messages, notifications, and documentation visible to end users must be in French.
9. Internal code comments, variable names, and API field names stay in English.
10. Write a final SETUP.md at the end with exact step-by-step instructions (fill .env → install deps → run migrations → start backend → start frontend).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 1 — PROJECT STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Create the following directory tree at project root:

classroomai/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint
│   │   ├── config.py                # Settings from .env via pydantic-settings
│   │   ├── database.py              # SQLAlchemy async engine + session
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   │   ├── student.py
│   │   │   ├── session.py
│   │   │   ├── metric.py
│   │   │   ├── camera.py
│   │   │   └── user.py
│   │   ├── schemas/                 # Pydantic schemas (request/response)
│   │   │   ├── student.py
│   │   │   ├── session.py
│   │   │   ├── metric.py
│   │   │   ├── camera.py
│   │   │   └── user.py
│   │   ├── routers/                 # FastAPI routers
│   │   │   ├── auth.py
│   │   │   ├── students.py
│   │   │   ├── sessions.py
│   │   │   ├── metrics.py
│   │   │   ├── cameras.py
│   │   │   ├── dashboard.py
│   │   │   └── reports.py
│   │   ├── services/                # Business logic
│   │   │   ├── auth_service.py
│   │   │   ├── student_service.py
│   │   │   ├── session_service.py
│   │   │   ├── metric_service.py
│   │   │   ├── report_service.py
│   │   │   └── alert_service.py
│   │   ├── vision/                  # All AI/CV pipeline code
│   │   │   ├── pipeline.py          # Main orchestrator (runs per-frame)
│   │   │   ├── face_detector.py     # MediaPipe face detection + landmarks
│   │   │   ├── tracker.py           # ByteTrack multi-person tracking
│   │   │   ├── identifier.py        # FaceNet embedding + cosine similarity
│   │   │   ├── emotion_analyzer.py  # DeepFace emotion (CPU mode)
│   │   │   ├── gaze_analyzer.py     # Head pose (yaw/pitch/roll) + eye openness
│   │   │   ├── gesture_analyzer.py  # Blink rate, hand-to-face, posture
│   │   │   ├── engagement_calculator.py  # Weighted composite index
│   │   │   └── aggregator.py        # 30s/min/session/subject/semester aggregation
│   │   ├── camera/
│   │   │   ├── stream_manager.py    # Manages N IP camera streams (RTSP/HTTP)
│   │   │   ├── frame_sampler.py     # Drops to 3–5 FPS from full stream
│   │   │   └── mobile_relay.py      # WebSocket endpoint for phone camera streams
│   │   ├── websocket/
│   │   │   ├── manager.py           # WebSocket connection manager
│   │   │   └── live_broadcaster.py  # Pushes real-time metrics to dashboard
│   │   ├── tasks/
│   │   │   ├── celery_app.py        # Celery config (Redis broker)
│   │   │   ├── aggregation_task.py  # Periodic 30s aggregation task
│   │   │   └── report_task.py       # Async PDF/CSV report generation
│   │   ├── utils/
│   │   │   ├── security.py          # JWT creation/verification, bcrypt
│   │   │   ├── rbac.py              # Role-based access control decorators
│   │   │   └── pdf_generator.py     # ReportLab PDF builder
│   │   └── migrations/
│   │       └── (managed by Alembic)
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/                # Migration files auto-generated
│   ├── tests/
│   │   ├── test_auth.py
│   │   ├── test_vision_pipeline.py
│   │   ├── test_metrics.py
│   │   ├── test_websocket.py
│   │   └── test_reports.py
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── .env.example
│   └── Makefile
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── api/                     # Axios client + all API calls
│   │   │   ├── client.js
│   │   │   ├── auth.js
│   │   │   ├── students.js
│   │   │   ├── sessions.js
│   │   │   ├── metrics.js
│   │   │   ├── cameras.js
│   │   │   └── reports.js
│   │   ├── store/                   # Zustand global state
│   │   │   ├── authStore.js
│   │   │   ├── sessionStore.js
│   │   │   └── metricsStore.js
│   │   ├── hooks/
│   │   │   ├── useWebSocket.js      # Real-time metrics hook
│   │   │   ├── useSession.js
│   │   │   └── useStudentProfile.js
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Dashboard.jsx        # Main container with tab routing
│   │   │   ├── LiveView.jsx         # Vue 1: real-time stream + bounding boxes
│   │   │   ├── StudentProfile.jsx   # Vue 2: individual student details
│   │   │   ├── PostSession.jsx      # Vue 3: post-course analysis
│   │   │   ├── OrientationReport.jsx # Vue 4: semester profile (counselor)
│   │   │   ├── CameraSettings.jsx   # Camera management (add/edit/remove)
│   │   │   ├── StudentEnrollment.jsx # Register students + capture embeddings
│   │   │   └── Administration.jsx   # User/role management (admin only)
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   ├── Sidebar.jsx
│   │   │   │   ├── TopBar.jsx
│   │   │   │   └── ProtectedRoute.jsx
│   │   │   ├── live/
│   │   │   │   ├── VideoCanvas.jsx  # Draws bounding boxes + colors on stream
│   │   │   │   ├── StudentBadge.jsx # Color-coded engagement pill
│   │   │   │   ├── ClassSummaryBar.jsx
│   │   │   │   └── EngagementGauge.jsx
│   │   │   ├── charts/
│   │   │   │   ├── EngagementTimeline.jsx
│   │   │   │   ├── EmotionDistribution.jsx
│   │   │   │   ├── AttentionHistogram.jsx
│   │   │   │   ├── ClassHeatmap.jsx
│   │   │   │   ├── SubjectInterestRadar.jsx
│   │   │   │   └── FatigueEvolutionChart.jsx
│   │   │   ├── student/
│   │   │   │   ├── StudentCard.jsx
│   │   │   │   ├── MetricBadge.jsx
│   │   │   │   └── ComparisonWidget.jsx
│   │   │   └── shared/
│   │   │       ├── RoleGuard.jsx    # Hides UI elements by role
│   │   │       ├── AlertBanner.jsx
│   │   │       ├── ExportButton.jsx
│   │   │       └── LoadingSpinner.jsx
│   │   └── utils/
│   │       ├── colors.js            # green/orange/red engagement thresholds
│   │       ├── formatters.js        # date, percentage, score formatters (FR locale)
│   │       └── constants.js
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── .env.example
├── docs/
│   ├── DECISIONS.md                 # Auto-filled by you as you build
│   ├── API.md                       # Full API reference
│   └── LIMITES_METHODOLOGIQUES.md   # Required ethical/scientific disclaimer
├── SETUP.md                         # Final setup guide for the human
└── docker-compose.yml               # PostgreSQL + Redis (for local dev)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 2 — DATABASE SCHEMA (implement exactly)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Use PostgreSQL 15 with the pgvector extension. Use SQLAlchemy 2.x async ORM. All tables use UUID primary keys. All timestamps are UTC.

TABLE: users
- id: UUID PK
- email: VARCHAR(255) UNIQUE NOT NULL
- hashed_password: VARCHAR(255) NOT NULL
- full_name: VARCHAR(255) NOT NULL
- role: ENUM('admin', 'enseignant', 'conseiller_orientation', 'psychologue') NOT NULL
- is_active: BOOLEAN DEFAULT true
- created_at: TIMESTAMPTZ DEFAULT now()

TABLE: cameras
- id: UUID PK
- name: VARCHAR(100) NOT NULL                  -- e.g. "Caméra avant salle 101"
- stream_url: VARCHAR(500) NOT NULL             -- RTSP or HTTP URL
- username: VARCHAR(100)                        -- camera auth (nullable)
- password_encrypted: VARCHAR(500)              -- encrypted, nullable
- is_active: BOOLEAN DEFAULT true
- fps_target: INTEGER DEFAULT 4                 -- 3 to 5
- resolution_width: INTEGER DEFAULT 1280
- resolution_height: INTEGER DEFAULT 720
- created_at: TIMESTAMPTZ DEFAULT now()

TABLE: students
- id: UUID PK
- first_name: VARCHAR(100) NOT NULL
- last_name: VARCHAR(100) NOT NULL
- student_code: VARCHAR(50) UNIQUE NOT NULL     -- school ID
- class_group: VARCHAR(50)                      -- e.g. "Terminale A"
- embedding_vector: VECTOR(512)                 -- FaceNet 512D, stored via pgvector
- enrollment_images_count: INTEGER DEFAULT 0
- created_at: TIMESTAMPTZ DEFAULT now()

TABLE: class_sessions
- id: UUID PK
- subject: VARCHAR(100) NOT NULL               -- e.g. "Mathématiques"
- teacher_id: UUID FK → users.id
- camera_ids: UUID[] NOT NULL                  -- array of camera IDs used
- started_at: TIMESTAMPTZ NOT NULL
- ended_at: TIMESTAMPTZ
- status: ENUM('active', 'paused', 'completed') DEFAULT 'active'
- notes: TEXT

TABLE: metrics_30s
- id: UUID PK
- session_id: UUID FK → class_sessions.id
- student_id: UUID FK → students.id (nullable — anonymous fallback)
- anonymous_track_id: VARCHAR(50)              -- used when student not identified
- camera_id: UUID FK → cameras.id
- window_start: TIMESTAMPTZ NOT NULL
- window_end: TIMESTAMPTZ NOT NULL
- attention_score: FLOAT                       -- 0.0 to 1.0
- emotion_happy: FLOAT
- emotion_sad: FLOAT
- emotion_angry: FLOAT
- emotion_neutral: FLOAT
- emotion_surprise: FLOAT
- emotion_fear: FLOAT
- emotion_disgust: FLOAT
- emotion_confusion: FLOAT
- blink_rate: FLOAT                            -- blinks per minute
- head_yaw: FLOAT                              -- degrees
- head_pitch: FLOAT
- head_roll: FLOAT
- eye_openness: FLOAT                          -- 0.0 to 1.0
- gaze_on_board: FLOAT                         -- ratio of time looking forward
- posture_stability: FLOAT
- hand_to_face_ratio: FLOAT
- out_of_frame_ratio: FLOAT
- engagement_index: FLOAT                      -- composite -1.0 to 1.0
- distraction_index: FLOAT
- fatigue_estimate: FLOAT
- reactivity_index: FLOAT
- frames_analyzed: INTEGER
- created_at: TIMESTAMPTZ DEFAULT now()

CREATE INDEX on metrics_30s (session_id, window_start)
CREATE INDEX on metrics_30s (student_id, window_start)

TABLE: session_summaries (materialized view + regular table updated by Celery)
- id: UUID PK
- session_id: UUID FK → class_sessions.id (UNIQUE)
- student_id: UUID FK → students.id
- avg_attention: FLOAT
- avg_engagement: FLOAT
- avg_fatigue: FLOAT
- dominant_emotion: VARCHAR(50)
- peak_attention_timestamp: TIMESTAMPTZ
- lowest_engagement_timestamp: TIMESTAMPTZ
- total_out_of_frame_seconds: FLOAT
- confusion_peaks: INTEGER
- created_at: TIMESTAMPTZ

TABLE: subject_profiles (aggregated per student per subject)
- id: UUID PK
- student_id: UUID FK → students.id
- subject: VARCHAR(100) NOT NULL
- avg_engagement: FLOAT
- avg_attention: FLOAT
- avg_fatigue: FLOAT
- sessions_count: INTEGER
- interest_score: FLOAT                        -- normalized 0–100, used for orientation
- last_updated: TIMESTAMPTZ
- UNIQUE(student_id, subject)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 3 — VISION PIPELINE (implement exactly)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

All vision code runs on CPU. Optimize for low latency at 3–5 FPS per camera.

--- face_detector.py ---
Use MediaPipe FaceMesh (static_image_mode=False, max_num_faces=40, refine_landmarks=True, min_detection_confidence=0.5, min_tracking_confidence=0.5).
Output per detected face: bounding_box (x,y,w,h), 468 landmarks, face_crop (numpy array).

--- tracker.py ---
Implement a lightweight ByteTrack-style tracker using IoU matching + Kalman filter.
If importing bytetrack fails, implement a simplified version manually: maintain a dict of active tracks {track_id: {bbox, last_seen, kalman_state}}. Use IoU threshold 0.3 for matching. Expire tracks not seen for 30 frames. Output: list of {track_id, bbox, is_confirmed}.

--- identifier.py ---
Use the facenet-pytorch library (InceptionResnetV1 pretrained='vggface2', CPU mode).
At enrollment: extract 512D embedding from 5 face crops → store mean embedding in DB.
At runtime: extract embedding → compute cosine similarity against all stored embeddings → match if similarity > 0.75 → else assign anonymous track_id (format: "anon_{track_id}").
Implement embedding cache in memory (dict student_id → embedding numpy array) to avoid DB lookup every frame. Cache refreshes at session start.

--- emotion_analyzer.py ---
Use DeepFace with backend='opencv' (fastest for CPU). Call DeepFace.analyze() with actions=['emotion'], enforce_detection=False. Return dict with 8 emotion scores (add 'confusion' as proxy = (fear*0.4 + surprise*0.3 + sad*0.3) if model doesn't return it directly). Normalize scores to sum to 1.0.

--- gaze_analyzer.py ---
From MediaPipe landmarks, compute:
- head_yaw, head_pitch, head_roll: use solvePnP with 6-point model (nose tip=1, chin=152, left eye corner=263, right eye corner=33, left mouth=287, right mouth=57). Reference 3D points in mm.
- eye_openness: ratio of vertical eye height to horizontal eye width, using landmarks 159,145 (left) and 386,374 (right).
- gaze_on_board: True if abs(yaw) < 25 degrees AND abs(pitch) < 20 degrees.
- blink detection: eye_openness < 0.2 for 2+ consecutive frames = blink event.

--- gesture_analyzer.py ---
Use MediaPipe Hands (max_num_hands=2, min_detection_confidence=0.5).
hand_to_face: True if any hand landmark is within 50px of face bounding box.
posture_stability: std deviation of face center position over last 10 frames (low std = stable).
out_of_frame: True if no face detected for this track_id for 3+ consecutive frames.

--- engagement_calculator.py ---
Implement exactly this formula:
  attention_score = (
      (1 - abs(yaw)/90) * 0.35 +
      (1 - abs(pitch)/60) * 0.25 +
      eye_openness * 0.25 +
      gaze_on_board * 0.15
  )
  frustration_score = emotion_angry * 0.4 + emotion_disgust * 0.3 + emotion_confusion * 0.3
  distraction_index = out_of_frame_ratio * 0.4 + hand_to_face_ratio * 0.3 + (1 - posture_stability) * 0.3
  neutral_happy_ratio = (emotion_neutral + emotion_happy) / max(sum_all_emotions, 0.001)
  engagement_index = (
      attention_score * 0.4 +
      neutral_happy_ratio * 0.2 -
      frustration_score * 0.2 -
      distraction_index * 0.2
  )
  fatigue_estimate = (blink_rate / 25.0) * 0.5 + (1 - eye_openness) * 0.3 + (1 - posture_stability) * 0.2
  reactivity_index = emotional_volatility (std of dominant emotion over last 5 windows)
All output values clamped to [0.0, 1.0] except engagement_index which is [-1.0, 1.0].

--- aggregator.py ---
Every 30 seconds, compute mean of all frame-level metrics for each track_id and write one row to metrics_30s. Triggered by Celery beat every 30 seconds.
Also implement compute_session_summary(session_id) called when session ends.
Also implement update_subject_profile(student_id, subject) called after session summary.
Interest score formula: interest_score = avg_engagement * 50 + avg_attention * 30 + (1 - avg_fatigue) * 20

--- pipeline.py ---
Main loop per camera:
1. Pull frame from stream_manager (already sampled to target FPS)
2. Run face_detector → get faces list
3. Run tracker.update(faces) → get tracks
4. For each track: run identifier → get student_id or anon_id
5. For each track: run emotion_analyzer on face_crop
6. For each track: run gaze_analyzer on landmarks
7. For each track: run gesture_analyzer
8. For each track: run engagement_calculator → get all scores
9. Push result dict to Redis key "live:{session_id}:{student_id}" with TTL=10s
10. Push to WebSocket broadcaster
Frame result dict structure: {student_id, track_id, bbox, engagement_index, attention_score, fatigue_estimate, distraction_index, emotion_distribution, head_pose: {yaw, pitch, roll}, eye_openness, gaze_on_board, posture_stability, timestamp}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 4 — CAMERA STREAM MANAGEMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

--- stream_manager.py ---
- Manages a dynamic dict of active streams {camera_id: StreamWorker}
- Each StreamWorker runs in a separate thread, opens the RTSP/HTTP URL with OpenCV VideoCapture
- Supports camera auth via URL format: rtsp://username:password@ip:port/path
- If connection fails, retry every 5 seconds (max 10 retries then mark camera as offline)
- Exposes get_frame(camera_id) → returns latest numpy frame or None
- API endpoints can add/remove cameras at runtime without restart
- Camera configs are loaded from DB at startup, and dynamically updated via REST API

--- frame_sampler.py ---
- Wraps StreamWorker, drops frames to maintain target FPS (default 4)
- Uses time.sleep() based throttling
- Returns frame with timestamp metadata

--- mobile_relay.py ---
- WebSocket endpoint: WS /ws/camera/mobile/{token}
- Phone connects, sends JPEG frames as binary WebSocket messages
- Server receives frames, decodes to numpy, feeds into pipeline like any other camera
- Token = short-lived JWT (expires in 8h), generated by admin in camera settings UI
- This is for TESTING ONLY — label it clearly in UI: "Mode test — caméra mobile"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 5 — REST API (FastAPI)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Base URL: /api/v1
Auth: Bearer JWT on all routes except /auth/login

AUTH routes (/api/v1/auth):
  POST /login                → {email, password} → {access_token, token_type, user: {id, email, full_name, role}}
  POST /refresh              → {refresh_token} → {access_token}
  GET  /me                   → current user info

CAMERA routes (/api/v1/cameras) [admin only]:
  GET    /                   → list all cameras with status
  POST   /                   → create camera {name, stream_url, username, password, fps_target}
  GET    /{id}               → camera detail
  PUT    /{id}               → update camera config
  DELETE /{id}               → remove camera
  POST   /{id}/test          → test connection, return {ok: bool, latency_ms: int}
  GET    /{id}/snapshot      → return JPEG snapshot (base64) from live stream
  POST   /mobile/token       → generate mobile relay token (expires 8h)

STUDENT routes (/api/v1/students) [admin, enseignant]:
  GET    /                   → list students (filterable by class_group)
  POST   /                   → create student {first_name, last_name, student_code, class_group}
  GET    /{id}               → student detail
  PUT    /{id}               → update student info
  POST   /{id}/enroll        → upload face image (multipart), extract+store embedding. Call multiple times (min 3, recommended 5) to build robust embedding.
  GET    /{id}/embedding-status → {images_count, is_ready: bool}
  DELETE /{id}/embedding     → reset embedding (re-enroll)

SESSION routes (/api/v1/sessions):
  POST   /                   → start session {subject, camera_ids, notes} [enseignant]
  GET    /                   → list sessions (filter: status, subject, date range)
  GET    /{id}               → session detail
  PUT    /{id}/end           → end session → triggers summary computation [enseignant]
  PUT    /{id}/pause         → pause processing
  PUT    /{id}/resume        → resume processing
  GET    /{id}/live          → current live metrics snapshot from Redis (REST fallback)

METRICS routes (/api/v1/metrics):
  GET    /session/{session_id}           → all 30s metrics for a session
  GET    /session/{session_id}/timeline  → aggregated per-minute timeline
  GET    /student/{student_id}/sessions  → sessions summary list for a student
  GET    /student/{student_id}/profile   → full student profile with all subject data
  GET    /class/summary/{session_id}     → class-wide aggregated stats for a session
  GET    /orientation/{student_id}       → full orientation report data (subject_profiles + trends)

REPORT routes (/api/v1/reports):
  POST   /session/{session_id}/pdf        → async PDF generation → returns {task_id}
  POST   /student/{student_id}/orientation/pdf → orientation report PDF
  GET    /task/{task_id}                 → task status {status, download_url}
  GET    /download/{task_id}             → download generated file

DASHBOARD routes (/api/v1/dashboard):
  GET    /overview            → active sessions count, cameras online, students enrolled
  GET    /alerts             → recent fatigue/distress alerts (psychologue only)

WebSocket: WS /ws/session/{session_id}?token={jwt}
  Server → Client messages (JSON):
    {type: "frame_update", data: {students: [StudentMetricFrame], class_summary: ClassSummary, timestamp}}
    {type: "alert", data: {student_id, alert_type, severity, message}}
    {type: "session_status", data: {status, active_cameras}}
  Message rate: max 1 per second per session (debounced in broadcaster)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 6 — ROLE-BASED ACCESS CONTROL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Implement RBAC at both API (FastAPI dependencies) and frontend (RoleGuard component) levels.

Role: admin
  - Full access to everything
  - Camera management, user management, system config

Role: enseignant
  - Start/pause/end sessions
  - View live dashboard for their own sessions
  - View post-session analysis
  - View student profiles (engagement/attention only — NOT emotion details)
  - Cannot see orientation reports

Role: conseiller_orientation
  - Cannot start sessions
  - View orientation reports (subject interest scores, semester trends)
  - View student profiles (subject averages, interest radar)
  - Cannot see live emotional details

Role: psychologue
  - Cannot start sessions
  - View fatigue and distress alerts only
  - View emotional volatility trends per student
  - View aggregated emotional data (NOT real-time live view)
  - Receive push notifications for high-fatigue alerts (threshold: fatigue_estimate > 0.75 for 3+ consecutive 30s windows)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 7 — FRONTEND (React + Vite + Tailwind)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Tech stack: React 18, Vite 5, Tailwind CSS 3, Zustand, React Router v6, Recharts, Axios.
All text in French. Dark sidebar, white content area. Professional, clean UI.

--- Login.jsx ---
Full-page centered login form. Fields: Email, Mot de passe. Button: "Se connecter". Error display in French. Store JWT in memory (Zustand) + httpOnly cookie via backend.

--- Dashboard.jsx ---
Main container. Left sidebar with navigation items visible based on role. Top bar: current user name, role badge, logout button. Route-based content area.

Sidebar navigation items (show/hide by role):
  - "Vue en direct" (enseignant, admin) → /live
  - "Profil étudiant" (all) → /etudiants
  - "Analyse post-séance" (enseignant, admin) → /analyse
  - "Rapport d'orientation" (conseiller_orientation, admin) → /orientation
  - "Alertes" (psychologue, admin) → /alertes
  - "Caméras" (admin) → /cameras
  - "Étudiants" (admin, enseignant) → /etudiants/gestion
  - "Administration" (admin) → /admin

--- LiveView.jsx ---
Layout: 70% left (video canvas), 30% right (metrics sidebar).
Top: session selector dropdown + "Démarrer séance" / "Terminer séance" buttons.
Video canvas: if camera connected, show MJPEG stream from backend proxy endpoint. Overlay bounding boxes drawn on a transparent HTML Canvas positioned absolutely over the video. Each box is colored: green (engagement_index > 0.5), orange (0.1–0.5), red (< 0.1). Student name label above box. Clicking a box opens StudentProfile in a side panel.
Right sidebar:
  - "Engagement global classe": large gauge 0–100%
  - "% Attentifs" / "% Distraits" / "% Confusion" pills
  - Real-time line chart: class average engagement last 10 minutes
  - List of students sorted by engagement_index ascending (most at-risk first)
WebSocket connected → updates every 1 second.

--- StudentProfile.jsx ---
Accessible by clicking student in live view OR from student list.
Header: student photo placeholder + name + class + student_code.
Tabs:
  Tab "Séance en cours" (if live session active):
    - Engagement timeline (last 30 min, per 30s window)
    - Emotion pie chart (current session)
    - Attention score + fatigue gauge
    - Comparison bar: "vs moyenne classe"
  Tab "Historique":
    - Session list with avg engagement per session
    - Subject interest radar chart (SubjectInterestRadar)
    - Fatigue evolution over time
    - Out-of-frame rate per session
  Tab "Orientation" (conseiller_orientation, admin only):
    - Top 3 subjects by interest score
    - Bottom 3 subjects by interest score
    - Narrative text block: "Cet étudiant montre un intérêt marqué pour [subjects]..."

--- PostSession.jsx ---
Triggered after session ends.
Interactive timeline: x-axis = session time, y-axis = class avg engagement. Click any point → shows emotion distribution at that moment.
Heatmap: grid (student × time_windows), color = engagement. Students as rows, 30s windows as columns.
"Moments critiques": auto-detected drops where class avg engagement < 0.3 for 2+ consecutive minutes. Listed with timestamps.
Export buttons: "Télécharger PDF" / "Télécharger CSV".

--- OrientationReport.jsx ---
For conseiller_orientation. Student selector at top.
Subject interest radar chart (all subjects this student attended).
Bar chart: ranked subjects by interest score.
Trend lines: interest score per subject per month.
Section: "Recommandations automatiques" — generated text based on top/bottom scores.
Export PDF button.

--- CameraSettings.jsx ---
Table of cameras with columns: Nom, URL, FPS, Statut, Actions.
"Ajouter caméra" button → modal form with fields: Nom, URL du flux (RTSP/HTTP), Identifiant (optionnel), Mot de passe (optionnel), FPS cible (3–5 slider).
Each row has: "Tester connexion" (shows latency badge), "Snapshot" (shows thumbnail), "Modifier", "Supprimer".
Section at bottom: "Mode test — caméra mobile". Shows QR code containing the WS relay URL + token. Instructions: "Scannez ce code avec l'application de test mobile".

--- StudentEnrollment.jsx ---
Form: Prénom, Nom, Code étudiant, Groupe/Classe.
After creation: enrollment wizard. Shows webcam preview (using getUserMedia). Capture button: takes a photo, sends to POST /students/{id}/enroll. Progress indicator: "1/5 photos capturées". After 5: "Enregistrement terminé — étudiant prêt."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 8 — ALERT SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Implement alert_service.py that runs as part of the aggregation task.

Alert types and thresholds:
  FATIGUE_ELEVEE: fatigue_estimate > 0.75 for 3+ consecutive 30s windows → severity: "warning"
  DETRESSE_POSSIBLE: (emotion_sad > 0.4 OR emotion_fear > 0.3) AND engagement_index < 0.1 for 2+ windows → severity: "warning"
  DISTRACTION_PROLONGEE: distraction_index > 0.7 for 5+ consecutive windows → severity: "info"
  ABSENCE_PROLONGEE: out_of_frame_ratio > 0.8 for 4+ consecutive windows → severity: "info"
  CONFUSION_COLLECTIVE: >50% of class has emotion_confusion > 0.4 simultaneously → severity: "info" (class-level alert)

Alerts are:
  1. Written to an alerts table in DB (create this table: id, student_id, session_id, alert_type, severity, message_fr, triggered_at, acknowledged_at, acknowledged_by)
  2. Pushed via WebSocket to connected psychologue/admin dashboards
  3. Visible in /alertes page

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 9 — PDF REPORT GENERATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Use ReportLab (reportlab library). All PDFs in French.

Session Report (rapport_seance_{session_id}.pdf):
  Page 1: Header (ClassroomAI logo placeholder, date, subject, teacher name, class)
  Page 1: Summary table (duration, students count, avg engagement, dominant emotion)
  Page 2: Engagement timeline chart (rendered as ReportLab Drawing from data)
  Page 2: Class heatmap (rendered as colored table)
  Page 3: Per-student table (name, avg engagement, avg attention, dominant emotion, fatigue, out-of-frame %)
  Page 3: Critical moments list
  Footer on each page: "Confidentiel — Usage pédagogique interne uniquement"

Orientation Report (rapport_orientation_{student_id}.pdf):
  Page 1: Student identity, class, enrollment date
  Page 1: Subject interest radar (rendered as Drawing)
  Page 2: Ranked subject table with interest scores
  Page 2: Trend section (engagement per subject over months)
  Page 3: "Recommandations" narrative section
  Page 3: Methodological disclaimer (see LIMITES_METHODOLOGIQUES.md content)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 10 — DEPENDENCIES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

backend/requirements.txt must include exactly:
  fastapi==0.111.0
  uvicorn[standard]==0.29.0
  sqlalchemy[asyncio]==2.0.30
  asyncpg==0.29.0
  alembic==1.13.1
  pydantic==2.7.1
  pydantic-settings==2.2.1
  python-jose[cryptography]==3.3.0
  passlib[bcrypt]==1.7.4
  python-multipart==0.0.9
  redis==5.0.4
  celery==5.3.6
  mediapipe==0.10.14
  opencv-python-headless==4.9.0.80
  deepface==0.0.92
  facenet-pytorch==2.5.3
  torch==2.2.2         # CPU only — no CUDA
  torchvision==0.17.2  # CPU only
  numpy==1.26.4
  scipy==1.13.0
  Pillow==10.3.0
  reportlab==4.1.0
  cryptography==42.0.7
  httpx==0.27.0
  websockets==12.0
  aiofiles==23.2.1
  pytest==8.2.0
  pytest-asyncio==0.23.6
  httpx==0.27.0

frontend/package.json must include:
  react: ^18.3.0
  react-dom: ^18.3.0
  react-router-dom: ^6.23.0
  zustand: ^4.5.2
  axios: ^1.7.2
  recharts: ^2.12.7
  @radix-ui/react-dialog: ^1.0.5
  @radix-ui/react-dropdown-menu: ^2.0.6
  @radix-ui/react-tabs: ^1.0.4
  @radix-ui/react-tooltip: ^1.0.7
  lucide-react: ^0.379.0
  date-fns: ^3.6.0
  tailwindcss: ^3.4.3
  vite: ^5.2.11
  qrcode.react: ^3.1.0

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 11 — CONFIGURATION FILES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

backend/.env.example:
  # Base de données
  DATABASE_URL=postgresql+asyncpg://classroomai:PASSWORD@localhost:5432/classroomai_db
  DATABASE_SYNC_URL=postgresql://classroomai:PASSWORD@localhost:5432/classroomai_db

  # Redis
  REDIS_URL=redis://localhost:6379/0

  # Sécurité
  SECRET_KEY=changeme-generate-with-openssl-rand-hex-32
  ALGORITHM=HS256
  ACCESS_TOKEN_EXPIRE_MINUTES=480
  REFRESH_TOKEN_EXPIRE_DAYS=7

  # Caméras
  CAMERA_RECONNECT_INTERVAL_SECONDS=5
  CAMERA_MAX_RETRIES=10
  DEFAULT_FPS_TARGET=4

  # Vision pipeline
  FACE_DETECTION_CONFIDENCE=0.5
  FACE_TRACKING_CONFIDENCE=0.5
  EMBEDDING_SIMILARITY_THRESHOLD=0.75
  MAX_FACES_PER_FRAME=40

  # Alertes
  FATIGUE_ALERT_THRESHOLD=0.75
  FATIGUE_ALERT_CONSECUTIVE_WINDOWS=3

  # Chiffrement caméra passwords
  CAMERA_PASSWORD_ENCRYPTION_KEY=changeme-generate-with-openssl-rand-hex-32

  # Serveur
  HOST=0.0.0.0
  PORT=8000
  WORKERS=1

frontend/.env.example:
  VITE_API_BASE_URL=http://localhost:8000/api/v1
  VITE_WS_BASE_URL=ws://localhost:8000/ws
  VITE_APP_NAME=ClassroomAI

docker-compose.yml:
  version: "3.9"
  services:
    postgres:
      image: pgvector/pgvector:pg15
      environment:
        POSTGRES_USER: classroomai
        POSTGRES_PASSWORD: classroomai_dev
        POSTGRES_DB: classroomai_db
      ports: ["5432:5432"]
      volumes: [pgdata:/var/lib/postgresql/data]
    redis:
      image: redis:7-alpine
      ports: ["6379:6379"]
  volumes:
    pgdata:

backend/Makefile:
  install:
    pip install -r requirements.txt
  migrate:
    alembic upgrade head
  seed:
    python scripts/seed_admin.py
  dev:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  worker:
    celery -A app.tasks.celery_app worker --loglevel=info
  beat:
    celery -A app.tasks.celery_app beat --loglevel=info
  test:
    pytest tests/ -v

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 12 — SEED SCRIPT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Create backend/scripts/seed_admin.py:
Creates one default admin user:
  email: admin@classroomai.local
  password: ClassroomAI2024!
  role: admin
  full_name: Administrateur Système

Also creates one user of each other role for testing:
  enseignant@classroomai.local / password: Test1234! / role: enseignant / name: Jean Dupont
  conseiller@classroomai.local / password: Test1234! / role: conseiller_orientation / name: Marie Martin
  psy@classroomai.local / password: Test1234! / role: psychologue / name: Dr. Sophie Bernard

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 13 — TESTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Write pytest tests for:

test_auth.py:
  - Login with valid credentials → 200 + token
  - Login with wrong password → 401
  - Access protected route without token → 401
  - Access admin route as enseignant → 403

test_vision_pipeline.py:
  - face_detector returns correct structure with synthetic black image
  - engagement_calculator returns values in correct ranges
  - emotion_analyzer returns 8 keys summing to ~1.0
  - gaze_analyzer returns yaw/pitch/roll in plausible degree ranges
  - embedding similarity: same face crop → similarity > 0.9

test_metrics.py:
  - POST session → creates session in DB
  - Aggregator writes 30s row with all required fields
  - Subject profile updates correctly after session ends
  - Interest score formula returns 0–100

test_websocket.py:
  - Connect with valid JWT → receives frame_update within 5s
  - Connect without JWT → rejected
  - Alert threshold breach → alert message received

test_reports.py:
  - PDF generation task completes without error
  - Generated PDF is valid (check magic bytes %PDF)
  - CSV export contains expected columns

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 14 — DOCS TO GENERATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

docs/LIMITES_METHODOLOGIQUES.md (French, included in orientation PDFs):
Write a clear, professional 400-word disclaimer covering:
1. Les expressions faciales ≠ émotions réelles (distinction performance/ressenti)
2. L'attention visuelle ≠ compréhension cognitive
3. Variabilité culturelle des expressions faciales
4. Biais des modèles pré-entraînés (données d'entraînement majoritairement occidentales)
5. Ces données sont des indicateurs probabilistes, non des diagnostics
6. Usage exclusivement pédagogique interne, non médical, non juridique
7. Toute décision concernant un étudiant doit impliquer l'observation humaine directe

docs/API.md: Auto-generate from FastAPI OpenAPI schema. Export using:
  python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > docs/openapi.json
Then write API.md summary with all endpoints, auth requirements, and example request/response.

docs/DECISIONS.md: Fill throughout development with every significant architectural decision and why.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 15 — FINAL SETUP.md (write last)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Write SETUP.md with these exact sections:

# ClassroomAI — Guide de démarrage

## Prérequis
- Ubuntu 22.04 ou 24.04
- Python 3.11+
- Node.js 20+
- Docker + Docker Compose
- 8 Go RAM minimum (16 Go recommandé)
- 20 Go espace disque

## Étape 1 — Lancer les services (PostgreSQL + Redis)
  docker-compose up -d

## Étape 2 — Configurer le backend
  cd backend
  cp .env.example .env
  [list every variable to fill with explanation in French]
  pip install -r requirements.txt

## Étape 3 — Migrations
  make migrate

## Étape 4 — Créer les utilisateurs par défaut
  make seed

## Étape 5 — Lancer le backend
  make dev          # terminal 1
  make worker       # terminal 2 (Celery worker)
  make beat         # terminal 3 (Celery beat — tâches périodiques)

## Étape 6 — Configurer le frontend
  cd frontend
  cp .env.example .env
  [variables to fill]
  npm install
  npm run dev

## Étape 7 — Premier accès
  URL: http://localhost:5173
  Compte admin: admin@classroomai.local / ClassroomAI2024!

## Étape 8 — Ajouter une caméra IP
  [step by step in French]

## Étape 9 — Mode test avec caméra mobile
  [step by step in French]

## Comptes de test
  [table with all seed users]

## Résolution de problèmes fréquents
  [at least 8 common errors with solutions in French]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 16 — EXECUTION ORDER (follow strictly)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Execute in this exact order. Do not skip steps. Run tests at each checkpoint.

PHASE 1 — Foundation:
  [1.1] Create full directory structure
  [1.2] Write docker-compose.yml
  [1.3] Write backend/requirements.txt and frontend/package.json
  [1.4] Write all SQLAlchemy models (models/)
  [1.5] Write all Pydantic schemas (schemas/)
  [1.6] Configure Alembic (alembic.ini + alembic/env.py)
  [1.7] Generate initial Alembic migration
  [1.8] Write config.py (pydantic-settings, reads from .env)
  [1.9] Write database.py (async engine + session)
  [1.10] Write utils/security.py (JWT + bcrypt)
  [1.11] Write utils/rbac.py (role checking dependencies)
  [1.12] Write routers/auth.py + services/auth_service.py
  [1.13] Write app/main.py (register all routers, CORS, lifespan)
  [1.14] Write seed script
  [1.15] CHECKPOINT: start server, run test_auth.py, fix failures

PHASE 2 — Vision Pipeline:
  [2.1] Write camera/frame_sampler.py
  [2.2] Write camera/stream_manager.py
  [2.3] Write camera/mobile_relay.py
  [2.4] Write vision/face_detector.py
  [2.5] Write vision/tracker.py
  [2.6] Write vision/identifier.py
  [2.7] Write vision/emotion_analyzer.py
  [2.8] Write vision/gaze_analyzer.py
  [2.9] Write vision/gesture_analyzer.py
  [2.10] Write vision/engagement_calculator.py
  [2.11] Write vision/aggregator.py
  [2.12] Write vision/pipeline.py (orchestrates all above)
  [2.13] Write tasks/celery_app.py + tasks/aggregation_task.py
  [2.14] Write websocket/manager.py + websocket/live_broadcaster.py
  [2.15] Write all remaining routers (cameras, students, sessions, metrics, dashboard, reports)
  [2.16] Write all remaining services
  [2.17] Write alert_service.py + alerts table migration
  [2.18] CHECKPOINT: run test_vision_pipeline.py + test_metrics.py + test_websocket.py

PHASE 3 — Frontend Dashboard:
  [3.1] Initialize Vite + React + Tailwind
  [3.2] Write api/client.js (axios + JWT interceptor + refresh)
  [3.3] Write all api/*.js files
  [3.4] Write store/authStore.js + store/sessionStore.js + store/metricsStore.js
  [3.5] Write hooks/useWebSocket.js
  [3.6] Write layout components (Sidebar, TopBar, ProtectedRoute)
  [3.7] Write Login.jsx
  [3.8] Write Dashboard.jsx with routing
  [3.9] Write LiveView.jsx (with VideoCanvas + bounding box overlay)
  [3.10] Write StudentProfile.jsx
  [3.11] Write PostSession.jsx (heatmap + timeline)
  [3.12] Write OrientationReport.jsx
  [3.13] Write CameraSettings.jsx (with QR code for mobile relay)
  [3.14] Write StudentEnrollment.jsx
  [3.15] Write Administration.jsx
  [3.16] Write all chart components (Recharts)
  [3.17] Write shared components (RoleGuard, AlertBanner, ExportButton)
  [3.18] Write utils (colors.js, formatters.js, constants.js)
  [3.19] CHECKPOINT: verify all pages load, all role guards work

PHASE 4 — Reports, Alerts, Docs, Polish:
  [4.1] Write utils/pdf_generator.py (session + orientation reports)
  [4.2] Write tasks/report_task.py (Celery async PDF/CSV)
  [4.3] Write routers/reports.py fully
  [4.4] Wire export buttons in frontend to report endpoints
  [4.5] Write alert_service.py with all 5 alert types
  [4.6] Verify alert WebSocket push to psychologue dashboard
  [4.7] Write docs/LIMITES_METHODOLOGIQUES.md
  [4.8] Write docs/DECISIONS.md (fill all decisions made)
  [4.9] Write docs/API.md
  [4.10] Write SETUP.md
  [4.11] Run full test suite (all test files). Fix all failures.
  [4.12] Final review: ensure no file has placeholder content. Every function must be implemented.
  [4.13] DONE — print summary of all files created and instructions to start.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Begin now. Start with PHASE 1, step 1.1. Work continuously until PHASE 4, step 4.13 is complete.
```
