import asyncio
from typing import Any

import httpx
import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.config import get_settings

settings = get_settings()


async def verify_google_token(token: str) -> dict[str, str]:
    def verify() -> dict[str, Any]:
        return google_id_token.verify_oauth2_token(token, google_requests.Request())

    claims = await asyncio.to_thread(verify)
    if settings.google_client_ids and claims.get("aud") not in settings.google_client_ids:
        raise ValueError("unexpected Google token audience")
    if not claims.get("email") or not claims.get("sub"):
        raise ValueError("Google token is missing required claims")
    return {"provider_id": claims["sub"], "email": claims["email"]}


async def verify_apple_token(token: str) -> dict[str, str]:
    unverified = jwt.decode(token, options={"verify_signature": False})
    audience = unverified.get("aud")
    if settings.apple_client_ids and audience not in settings.apple_client_ids:
        raise ValueError("unexpected Apple token audience")

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get("https://appleid.apple.com/auth/keys")
        response.raise_for_status()
        jwk_set = jwt.PyJWKSet.from_dict(response.json())

    header = jwt.get_unverified_header(token)
    signing_key = next((key for key in jwk_set.keys if key.key_id == header.get("kid")), None)
    if signing_key is None:
        raise ValueError("Apple signing key not found")
    claims = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        audience=audience,
        issuer="https://appleid.apple.com",
    )
    email = claims.get("email")
    if not email or not claims.get("sub"):
        raise ValueError("Apple token is missing required claims")
    return {"provider_id": claims["sub"], "email": email}

