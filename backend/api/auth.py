"""Authentication and user profile API routes."""

from datetime import datetime, timezone
import json
import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool

from backend.database import DatabaseUnavailableError, db
from backend.middleware.auth import client_ip, get_current_user
from backend.schemas.common import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UpdateProfileRequest,
    UserProfileResponse,
)
from backend.services.scan_persistence import write_audit_log
from backend.utils.security import create_access_token, hash_password, verify_password

logger = logging.getLogger("digital_trust.auth")
router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _register_sync(payload: RegisterRequest, ip: str, user_agent: str) -> AuthResponse:
    t0 = time.perf_counter()
    email = payload.email.lower()
    full_name = payload.full_name.strip()

    # Precompute bcrypt hash only after duplicate check inside a single pooled connection
    with db.get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail="An account with this email already exists.")
            t_check = time.perf_counter()

            pwd_hash = hash_password(payload.password)
            t_hash = time.perf_counter()

            cursor.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role, preferred_language)
                VALUES (%s, %s, %s, 'user', %s)
                """,
                (full_name, email, pwd_hash, payload.preferred_language),
            )
            user_id = int(cursor.lastrowid)
            token, jti, expires_at = create_access_token(user_id, email, "user")
            cursor.execute(
                """
                INSERT INTO user_sessions (user_id, token_jti, ip_address, user_agent, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, jti, ip, user_agent[:255], expires_at.strftime("%Y-%m-%d %H:%M:%S")),
            )
            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, action, resource_type, resource_id, ip_address, details_json)
                VALUES (%s, 'user_registered', 'user', %s, %s, %s)
                """,
                (user_id, str(user_id), ip, json.dumps({})),
            )
            conn.commit()
            t_end = time.perf_counter()
            logger.info(
                "User register user_id=%s completed in %.1fms (check=%.1fms, bcrypt=%.1fms, write=%.1fms)",
                user_id,
                (t_end - t0) * 1000.0,
                (t_check - t0) * 1000.0,
                (t_hash - t_check) * 1000.0,
                (t_end - t_hash) * 1000.0,
            )
            profile = UserProfileResponse(
                id=user_id,
                full_name=full_name,
                email=email,
                role="user",
                preferred_language=payload.preferred_language,
                created_at=datetime.now(timezone.utc),
            )
            return AuthResponse(access_token=token, expires_at=expires_at, user=profile)
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def _login_sync(payload: LoginRequest, ip: str, user_agent: str) -> AuthResponse:
    t0 = time.perf_counter()
    email = payload.email.lower()
    with db.get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT id, full_name, email, password_hash, role, preferred_language, is_active, created_at
                FROM users WHERE email = %s
                """,
                (email,),
            )
            user_row = cursor.fetchone()
            t_lookup = time.perf_counter()

            valid_pwd = bool(user_row) and verify_password(payload.password, user_row["password_hash"])
            t_bcrypt = time.perf_counter()

            if not user_row or not valid_pwd:
                cursor.execute(
                    """
                    INSERT INTO audit_logs (user_id, action, resource_type, resource_id, ip_address, details_json)
                    VALUES (NULL, 'login_failed', 'auth', %s, %s, %s)
                    """,
                    (email[:80], ip, json.dumps({})),
                )
                conn.commit()
                raise HTTPException(status_code=401, detail="Invalid email or password.")
            if not user_row["is_active"]:
                raise HTTPException(status_code=403, detail="Account is deactivated.")

            token, jti, expires_at = create_access_token(user_row["id"], user_row["email"], user_row["role"])
            cursor.execute(
                """
                INSERT INTO user_sessions (user_id, token_jti, ip_address, user_agent, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_row["id"], jti, ip, user_agent[:255], expires_at.strftime("%Y-%m-%d %H:%M:%S")),
            )
            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, action, resource_type, resource_id, ip_address, details_json)
                VALUES (%s, 'login_success', 'auth', %s, %s, %s)
                """,
                (user_row["id"], str(user_row["id"]), ip, json.dumps({})),
            )
            conn.commit()
            t_end = time.perf_counter()
            logger.info(
                "User login user_id=%s completed in %.1fms (lookup=%.1fms, bcrypt=%.1fms, session=%.1fms)",
                user_row["id"],
                (t_end - t0) * 1000.0,
                (t_lookup - t0) * 1000.0,
                (t_bcrypt - t_lookup) * 1000.0,
                (t_end - t_bcrypt) * 1000.0,
            )
            profile = UserProfileResponse(
                id=user_row["id"],
                full_name=user_row["full_name"],
                email=user_row["email"],
                role=user_row["role"],
                preferred_language=user_row["preferred_language"],
                created_at=user_row["created_at"],
            )
            return AuthResponse(access_token=token, expires_at=expires_at, user=profile)
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request):
    try:
        return await run_in_threadpool(
            _register_sync,
            payload,
            client_ip(request),
            request.headers.get("User-Agent") or "",
        )
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, request: Request):
    try:
        return await run_in_threadpool(
            _login_sync,
            payload,
            client_ip(request),
            request.headers.get("User-Agent") or "",
        )
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/logout")
def logout(request: Request, current_user: dict = Depends(get_current_user)):
    try:
        db.execute(
            "UPDATE user_sessions SET is_revoked = 1 WHERE token_jti = %s",
            (current_user["token_jti"],),
        )
        write_audit_log(current_user["id"], "logout", "auth", str(current_user["id"]), client_ip(request))
        return {"message": "Signed out successfully."}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    row = db.fetch_one(
        "SELECT id, full_name, email, role, preferred_language, created_at FROM users WHERE id = %s",
        (current_user["id"],),
    )
    return UserProfileResponse(**row)


@router.patch("/me", response_model=UserProfileResponse)
def update_me(payload: UpdateProfileRequest, current_user: dict = Depends(get_current_user)):
    updates = []
    params = []
    if payload.full_name is not None:
        updates.append("full_name = %s")
        params.append(payload.full_name.strip())
    if payload.preferred_language is not None:
        updates.append("preferred_language = %s")
        params.append(payload.preferred_language)
    if updates:
        params.append(current_user["id"])
        db.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = %s", tuple(params))
    row = db.fetch_one(
        "SELECT id, full_name, email, role, preferred_language, created_at FROM users WHERE id = %s",
        (current_user["id"],),
    )
    return UserProfileResponse(**row)
