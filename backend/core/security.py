
import logging
import httpx

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from backend.core.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

from backend.core.http import SSL_CONTEXT


logger = logging.getLogger("ats_resume_scorer")

# Extracts the Bearer token from the Authorization header
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Verify the Supabase access token and return the authenticated user.
    """

    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase configuration is missing."
        )

    access_token = credentials.credentials

    headers = {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Authorization": f"Bearer {access_token}"
    }

    url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/user"

    try:

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=15.0) as client:

            response = await client.get(
                url=url,
                headers=headers
            )

            # Supabase answers 403 when the token is malformed or expired.
            if response.status_code in (401, 403):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired access token.",
                    headers={"WWW-Authenticate": "Bearer"}
                )

            response.raise_for_status()

            user = response.json()

            if not user or not user.get("id"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Unable to identify authenticated user."
                )

            return {
                "user_id": user["id"],
                "email": user.get("email"),
                "access_token": access_token
            }

    except HTTPException:
        raise

    except httpx.HTTPStatusError as exc:

        logger.error(
            f"Supabase authentication error: {exc.response.text}"
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable."
        )

    except httpx.RequestError as exc:

        logger.error(
            f"Supabase authentication connection error: {exc}"
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable."
        )
