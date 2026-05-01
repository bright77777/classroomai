"""Auth tests — JWT logic + password hashing (no DB needed)."""
import pytest

from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    encrypt_camera_password,
    decrypt_camera_password,
    hash_password,
    verify_password,
)


def test_password_hashing_round_trip():
    raw = "S3cret-Pass!"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_round_trip():
    token = create_access_token("user-123", {"role": "admin"})
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_refresh_token_type():
    token = create_refresh_token("user-456")
    payload = decode_token(token)
    assert payload["type"] == "refresh"
    assert payload["sub"] == "user-456"


def test_decode_invalid_token_raises():
    with pytest.raises(ValueError):
        decode_token("not-a-real-token")


def test_camera_password_encryption_round_trip():
    secret = "rtsp-camera-pass!"
    enc = encrypt_camera_password(secret)
    assert enc and enc != secret
    assert decrypt_camera_password(enc) == secret


def test_camera_password_handles_none():
    assert encrypt_camera_password(None) is None
    assert decrypt_camera_password(None) is None


def test_camera_password_invalid_token():
    assert decrypt_camera_password("garbage") is None


def test_rbac_role_check():
    from fastapi import HTTPException

    from app.models.user import User, UserRole
    from app.utils.rbac import require_roles

    checker = require_roles(UserRole.admin)
    teacher = User(
        id=None, email="t@x", hashed_password="x", full_name="t", role=UserRole.enseignant
    )
    admin = User(
        id=None, email="a@x", hashed_password="x", full_name="a", role=UserRole.admin
    )

    import asyncio

    async def call(user):
        return await checker(user=user)

    assert asyncio.run(call(admin)) is admin
    with pytest.raises(HTTPException) as exc:
        asyncio.run(call(teacher))
    assert exc.value.status_code == 403
