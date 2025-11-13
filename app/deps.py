from typing import Optional, Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.db import get_db
from app.models.user import User
from app.services.auth_service import get_secret_key

logger = logging.getLogger(__name__)


security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user from JWT token"""
    if credentials is None or credentials.scheme.lower() != "bearer":
        logger.warning("Authentication failed: No bearer token provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please provide a valid bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    try:
        # Validate token with explicit options
        payload = jwt.decode(
            token,
            get_secret_key(),
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]}  # Require expiration and subject
        )
        
        # Extract user ID
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject"
            )
        
        user_id = int(user_id_str)
        
    except jwt.ExpiredSignatureError:
        logger.warning("Authentication failed: Token expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError as e:
        logger.warning(f"Authentication failed: Invalid token - {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    user = await db.get(User, user_id)
    if not user:
        logger.warning(f"Authentication failed: User {user_id} not found")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


def require_role(*allowed_roles: str) -> Callable[[User], User]:
    """Require user to have one of the specified roles"""
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            logger.warning(
                f"Access denied: User {user.email} (role={user.role}) "
                f"attempted to access endpoint requiring roles: {allowed_roles}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {', '.join(allowed_roles)}"
            )
        return user
    return checker


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Returns None if no/invalid credentials instead of raising.
    Useful for routes that allow public access for bootstrap logic.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    
    token = credentials.credentials
    
    try:
        payload = jwt.decode(
            token,
            get_secret_key(),
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]}
        )
        user_id_str = payload.get("sub")
        if not user_id_str:
            return None
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        return None
    
    user = await db.get(User, user_id)
    return user


