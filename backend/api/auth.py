"""Authentication and user profile API routes."""

from fastapi import APIRouter, Depends, HTTPException, Request, status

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

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request):
    try:
        existing = db.fetch_one("SELECT id FROM users WHERE email = %s", (payload.email.lower(),))
        if existing:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")

        pwd_hash = hash_password(payload.password)
        user_id = db.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, preferred_language)
            VALUES (%s, %s, %s, 'user', %s)
            """,
            (payload.full_name.strip(), payload.email.lower(), pwd_hash, payload.preferred_language),
        )
        token, jti, expires_at = create_access_token(user_id, payload.email.lower(), "user")
        db.execute(
            """
            INSERT INTO user_sessions (user_id, token_jti, ip_address, user_agent, expires_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id,
                jti,
                client_ip(request),
                (request.headers.get("User-Agent") or "")[:255],
                expires_at.strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        write_audit_log(user_id, "user_registered", "user", str(user_id), client_ip(request))
        user_row = db.fetch_one(
            "SELECT id, full_name, email, role, preferred_language, created_at FROM users WHERE id = %s",
            (user_id,),
        )
        return AuthResponse(access_token=token, expires_at=expires_at, user=UserProfileResponse(**user_row))
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request):
    try:
        user_row = db.fetch_one(
            """
            SELECT id, full_name, email, password_hash, role, preferred_language, is_active, created_at
            FROM users WHERE email = %s
            """,
            (payload.email.lower(),),
        )
        if not user_row or not verify_password(payload.password, user_row["password_hash"]):
            write_audit_log(None, "login_failed", "auth", payload.email.lower(), client_ip(request))
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        if not user_row["is_active"]:
            raise HTTPException(status_code=403, detail="Account is deactivated.")

        token, jti, expires_at = create_access_token(user_row["id"], user_row["email"], user_row["role"])
        db.execute(
            """
            INSERT INTO user_sessions (user_id, token_jti, ip_address, user_agent, expires_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_row["id"],
                jti,
                client_ip(request),
                (request.headers.get("User-Agent") or "")[:255],
                expires_at.strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        write_audit_log(user_row["id"], "login_success", "auth", str(user_row["id"]), client_ip(request))
        profile = UserProfileResponse(
            id=user_row["id"],
            full_name=user_row["full_name"],
            email=user_row["email"],
            role=user_row["role"],
            preferred_language=user_row["preferred_language"],
            created_at=user_row["created_at"],
        )
        return AuthResponse(access_token=token, expires_at=expires_at, user=profile)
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
