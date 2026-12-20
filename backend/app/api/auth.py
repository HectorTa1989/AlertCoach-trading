from fastapi import APIRouter, HTTPException
from sqlalchemy import or_, select

from app.dependencies import CurrentUser, DbSession
from app.models import User
from app.schemas import AuthRequest, AuthResponse
from app.security import create_access_token
from app.services.auth import verify_apple_token, verify_google_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.delete("/account", status_code=204)
async def delete_account(current_user: CurrentUser, db: DbSession) -> None:
    """Permanently delete the authenticated user's account and all owned data."""
    await db.delete(current_user)
    await db.commit()


async def _authenticate(db: DbSession, provider: str, request: AuthRequest) -> AuthResponse:
    verifier = verify_google_token if provider == "google" else verify_apple_token
    try:
        identity = await verifier(request.identity_token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"invalid {provider} identity token") from exc

    provider_column = User.google_id if provider == "google" else User.apple_id
    user = await db.scalar(
        select(User).where(
            or_(provider_column == identity["provider_id"], User.email == identity["email"])
        )
    )
    if user is None:
        values = {f"{provider}_id": identity["provider_id"]}
        user = User(email=identity["email"], **values)
        db.add(user)
    else:
        setattr(user, f"{provider}_id", identity["provider_id"])
    await db.commit()
    await db.refresh(user)
    return AuthResponse(access_token=create_access_token(user.id), user=user)


@router.post("/google", response_model=AuthResponse)
async def google_auth(request: AuthRequest, db: DbSession) -> AuthResponse:
    return await _authenticate(db, "google", request)


@router.post("/apple", response_model=AuthResponse)
async def apple_auth(request: AuthRequest, db: DbSession) -> AuthResponse:
    return await _authenticate(db, "apple", request)

