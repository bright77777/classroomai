"""ORM models. Importing this package registers all models with Base.metadata."""
from app.models.user import User, UserRole
from app.models.camera import Camera
from app.models.student import Student
from app.models.session import ClassSession, SessionStatus
from app.models.metric import Metric30s, SessionSummary, SubjectProfile
from app.models.alert import Alert, AlertSeverity, AlertType

__all__ = [
    "User",
    "UserRole",
    "Camera",
    "Student",
    "ClassSession",
    "SessionStatus",
    "Metric30s",
    "SessionSummary",
    "SubjectProfile",
    "Alert",
    "AlertSeverity",
    "AlertType",
]
