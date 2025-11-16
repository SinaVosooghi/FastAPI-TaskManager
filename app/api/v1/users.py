# app/api/v1/users.py
"""User authentication endpoints."""
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.db.session import get_unit_of_work
from app.db.unit_of_work import UnitOfWork
from app.schemas.pydantic_models import UserCreate, UserOut, Token
from app.services.auth_service import register_user, authenticate_user, get_user_by_id
from app.core.security import create_access_token, decode_access_token
from app.core.exceptions import IntegrityError
from app.core.responses import raise_http_exception
from app.core.constants import ApiRoute, RouterTag, ErrorCode, ErrorMessage
from app.core.constants.security import JWTClaim, TokenType
from datetime import timedelta

router = APIRouter(prefix=ApiRoute.AUTH_PREFIX, tags=[RouterTag.AUTH])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=ApiRoute.TOKEN_URL)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate, 
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> UserOut:
    """
    Register a new user.
    
    Args:
        user_data: User registration data
        uow: Unit of Work instance
        
    Returns:
        UserOut: Created user information
        
    Raises:
        IntegrityError: If username or email already exists (handled by exception handler)
    """
    return await register_user(uow, user_data)


@router.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> Token:
    """
    Login and get access token.
    
    Args:
        form_data: OAuth2 password request form (username, password)
        uow: Unit of Work instance
        
    Returns:
        Token: JWT access token
        
    Raises:
        HTTPException: If credentials are invalid
    """
    user = await authenticate_user(uow, form_data.username, form_data.password)
    if not user:
        raise_http_exception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code=ErrorCode.INVALID_CREDENTIALS,
            message=ErrorMessage.INCORRECT_CREDENTIALS
        )
    
    access_token = create_access_token(data={JWTClaim.SUB: str(user.id), JWTClaim.USERNAME: user.username})
    return Token(access_token=access_token, token_type=TokenType.BEARER)  # type: ignore[arg-type]


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> UserOut:
    """
    Get current authenticated user from JWT token.
    
    This is a dependency function used to protect endpoints that require authentication.
    
    Args:
        token: JWT token from Authorization header
        uow: Unit of Work instance
        
    Returns:
        UserOut: Current authenticated user information
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    payload = decode_access_token(token)
    if payload is None:
        raise_http_exception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code=ErrorCode.INVALID_TOKEN,
            message=ErrorMessage.INVALID_CREDENTIALS
        )
    
    user_id_str: str | None = payload.get(JWTClaim.SUB)
    if user_id_str is None:
        raise_http_exception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code=ErrorCode.INVALID_TOKEN,
            message=ErrorMessage.INVALID_CREDENTIALS
        )
    
    user_id: int = int(user_id_str)
    user = await get_user_by_id(uow, user_id)
    return UserOut.model_validate(user)

