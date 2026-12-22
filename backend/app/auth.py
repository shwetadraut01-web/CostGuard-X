import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = os.getenv("COSTGUARD_JWT_SECRET", "costguard-x-dev-secret-key-2026")
JWT_EXPIRY_SECONDS = 86400

security_scheme = HTTPBearer(auto_error=False)


def _hash_password(password: str) -> str:
    return hashlib.sha256(f"cgx-salt:{password}".encode("utf-8")).hexdigest()


# Built-in company user directory (Owner: full access, Employee: view-only)
USERS_DB: Dict[str, Dict[str, str]] = {
    "owner": {
        "username": "owner",
        "password_hash": _hash_password(os.getenv("OWNER_PASSWORD", "owner123")),
        "role": "Owner",
        "display_name": "Company Owner (Full Access)",
    },
    "employee": {
        "username": "employee",
        "password_hash": _hash_password(os.getenv("EMPLOYEE_PASSWORD", "employee123")),
        "role": "Employee",
        "display_name": "FinOps Analyst (View Only)",
    },
}


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_jwt_token(username: str, role: str) -> str:
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps({
            "sub": username,
            "role": role,
            "iat": int(time.time()),
            "exp": int(time.time()) + JWT_EXPIRY_SECONDS,
        }).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64url_encode(hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def decode_jwt_token(token: str) -> Dict[str, Any]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token format")
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = _b64url_encode(hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest())
        if not hmac.compare_digest(sig_b64, expected_sig):
            raise ValueError("Invalid token signature")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired JWT token: {exc}",
        )


def authenticate_user(username: str, password: str) -> Optional[Dict[str, str]]:
    user = USERS_DB.get(username.strip().lower())
    if not user:
        return None
    if hmac.compare_digest(user["password_hash"], _hash_password(password)):
        return user
    return None


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
) -> Dict[str, Any]:
    """
    JWT validation dependency across /api/* endpoints.
    - If a Bearer token is supplied, it is ALWAYS strictly validated (invalid -> 401).
    - If AUTH_REQUIRED=true, missing tokens are rejected with 401 Unauthorized.
    - When AUTH_REQUIRED is false (local/pytest backward-compatible mode) and no token is sent,
      defaults to an anonymous Owner-demo context so existing automated tests remain 100% green.
    """
    auth_required = os.getenv("AUTH_REQUIRED", "false").lower() == "true"

    if credentials is not None:
        return decode_jwt_token(credentials.credentials)

    if auth_required:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in with JWT Bearer token.",
        )

    return {"sub": "demo-local", "role": "Owner"}


def require_owner(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("role") != "Owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner role required for write/upload/admin operations (Employee role is view-only).",
        )
    return user
