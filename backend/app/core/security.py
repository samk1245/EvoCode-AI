"""Authentication, Argon2 password hashing, JWT tokens, and RBAC dependencies."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.db.session import get_db
from backend.app.models.platform import User, WorkspaceMember

_password_hasher = PasswordHasher()
_bearer_scheme = HTTPBearer(auto_error=False)

ROLE_WEIGHT = {"viewer": 1, "editor": 2, "developer": 2, "owner": 3, "admin": 4}


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password with Argon2."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_access_token(user_id: str, role: str, expires_minutes: Optional[int] = None) -> str:
    """Mint a signed JWT access token."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload: Dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if not payload.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token payload.",
            )
        return payload
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is invalid or expired.",
        ) from exc


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return the authenticated User if a valid Bearer token is present, else None."""
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
    except HTTPException:
        return None

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user or not user.is_active:
        return None
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Require a valid Bearer JWT and return the active authenticated user."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has been deactivated.",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Enforce admin role for privileged endpoints."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator permissions are required for this action.",
        )
    return current_user


def get_workspace_membership(
    db: Session, workspace_id: str, user_id: str
) -> Optional[WorkspaceMember]:
    """Return membership row if user belongs to the workspace."""
    return (
        db.query(WorkspaceMember)
        .filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        .first()
    )


def ensure_resource_access(
    db: Session,
    owner_id: Optional[str],
    workspace_id: Optional[str],
    visibility: str,
    user: Optional[User],
    require_write: bool = False,
) -> bool:
    """Check strict multi-user and workspace access isolation.

    Public demo resources are readable by anyone, editable only by owner or admin.
    Private resources are strictly isolated to owner (or admin only for audit/moderation if read? No—strict isolation: even admins only manage system/users, not snoop private code unless owner).
    Workspace resources are accessible to verified WorkspaceMembers according to role.
    """
    if visibility == "public_demo" and not require_write:
        return True

    if not user:
        return False

    if owner_id and owner_id == user.id:
        return True

    if workspace_id and visibility == "workspace":
        member = get_workspace_membership(db, workspace_id, user.id)
        if not member:
            return False
        if require_write and ROLE_WEIGHT.get(member.role, 0) < ROLE_WEIGHT["editor"]:
            return False
        return True

    return False
