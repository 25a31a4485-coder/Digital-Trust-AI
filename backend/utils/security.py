"""Security utilities: password hashing, JWT tokens, SSRF protection, file validation, PII masking."""

from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import os
from pathlib import Path
import re
import socket
from typing import Optional, Set, Tuple
from urllib.parse import urlparse
import uuid

import bcrypt
import jwt
from fastapi import UploadFile

from backend.config import get_settings

PRIVATE_HOSTNAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}

ALLOWED_AUDIO_EXTS = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".webm"}
ALLOWED_PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
ALLOWED_DOC_EXTS = {".txt", ".md", ".csv"}


class SecurityValidationError(ValueError):
    """Raised when an input fails security validation (SSRF, file type, size, malformed URL)."""


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: int, email: str, role: str) -> Tuple[str, str, datetime]:
    settings = get_settings()
    jti = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return token, jti, expires_at


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


def _is_forbidden_ip(ip_obj: ipaddress._BaseAddress) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_external_url(raw_url: str, resolve_dns: bool = False) -> Tuple[str, str, bool]:
    """Validate URL syntax and guard against SSRF / private IP / unsafe scheme targets.

    Returns: (normalized_url, normalized_hostname, ssrf_blocked)
    """
    if not raw_url or not raw_url.strip():
        raise SecurityValidationError("URL cannot be empty.")

    candidate = raw_url.strip()
    if len(candidate) > 2048:
        raise SecurityValidationError("URL exceeds maximum allowed length of 2048 characters.")

    if "://" not in candidate:
        candidate = "http://" + candidate

    parsed = urlparse(candidate)
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        raise SecurityValidationError(f"Unsupported URL scheme '{scheme}'. Only http and https are permitted.")

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname or "." not in hostname and hostname not in PRIVATE_HOSTNAMES:
        try:
            ipaddress.ip_address(hostname)
        except ValueError as exc:
            raise SecurityValidationError("Malformed URL hostname.") from exc

    ssrf_blocked = False
    if hostname in PRIVATE_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        ssrf_blocked = True

    try:
        ip_obj = ipaddress.ip_address(hostname)
        if _is_forbidden_ip(ip_obj):
            ssrf_blocked = True
    except ValueError:
        if resolve_dns and not ssrf_blocked:
            try:
                addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if scheme == "https" else 80))
                for entry in addr_info:
                    resolved_ip = entry[4][0]
                    if _is_forbidden_ip(ipaddress.ip_address(resolved_ip)):
                        ssrf_blocked = True
                        break
            except socket.gaierror:
                # Unresolvable external domain is still analyzable lexically without connecting.
                pass

    return candidate, hostname, ssrf_blocked


async def save_validated_upload(
    upload: UploadFile,
    subdir: str,
    allowed_exts: Set[str],
    max_size_mb: int,
    verify_image: bool = False,
) -> Tuple[Path, str, int]:
    """Read, validate extension/size/non-empty content, hash, and store upload safely."""
    settings = get_settings()
    if not upload or not upload.filename:
        raise SecurityValidationError("No file provided.")

    ext = Path(upload.filename).suffix.lower()
    if ext not in allowed_exts:
        raise SecurityValidationError(
            f"Invalid file format '{ext or 'none'}'. Allowed formats: {', '.join(sorted(allowed_exts))}."
        )

    max_bytes = max_size_mb * 1024 * 1024
    content = await upload.read(max_bytes + 1)
    if not content:
        raise SecurityValidationError("Uploaded file is empty.")
    if len(content) > max_bytes:
        raise SecurityValidationError(f"Uploaded file exceeds the {max_size_mb} MB limit.")

    if verify_image:
        from PIL import Image, UnidentifiedImageError
        import io

        try:
            with Image.open(io.BytesIO(content)) as img_check:
                img_check.verify()
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise SecurityValidationError(
                "Uploaded file is not a valid or readable image (JPG, JPEG, PNG, WEBP)."
            ) from exc

    target_dir = settings.upload_path / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = target_dir / safe_name
    dest.write_bytes(content)

    sha256_hex = hashlib.sha256(content).hexdigest()
    return dest, sha256_hex, len(content)


def build_attachment_url(subdir: str, stored_filename: str) -> str:
    """Return the safe API path used by the UI to display persisted photo attachments."""
    return f"/api/attachments/{subdir}/{stored_filename}"


def redact_pii(text: str) -> str:
    """Mask personal phone numbers, email addresses, and Aadhaar-like 12-digit numbers."""
    if not text:
        return text
    masked = re.sub(r"(\+?\d[\d\s\-]{7,13}\d)", "[REDACTED_PHONE]", text)
    masked = re.sub(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", "[REDACTED_EMAIL]", masked)
    masked = re.sub(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b", "[REDACTED_ID]", masked)
    return masked


def safe_remove_file(path_str: Optional[str]) -> bool:
    if not path_str:
        return False
    try:
        p = Path(path_str)
        if p.exists() and p.is_file():
            os.remove(p)
            return True
    except OSError:
        return False
    return False
