"""Smoke tests for PDF/CSV generators."""
import asyncio
from pathlib import Path

import pytest


def test_session_report_function_imports():
    """Import path must resolve without errors (heavy dep check)."""
    from app.utils import pdf_generator
    assert hasattr(pdf_generator, "generate_session_report")
    assert hasattr(pdf_generator, "generate_orientation_report")
    assert hasattr(pdf_generator, "generate_session_csv")


def test_pdf_styles_load():
    from app.utils.pdf_generator import _styles
    s = _styles()
    assert "HeadingFR" in s
    assert "BodyFR" in s
