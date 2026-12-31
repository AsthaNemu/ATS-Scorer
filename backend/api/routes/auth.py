
import logging
import httpx

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from backend.core.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

from backend.core.security import get_current_user


logger = logging.getLogger("ats_resume_scorer")

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class AuthRequest(BaseModel):
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)


# --------------------------------------------------
# SUPABASE AUTH HEADERS
# --------------------------------------------------

def get_auth_headers():

    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise HTTPException(
            status_code=500,
            detail="Supabase configuration is missing."
        )

    return {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Content-Type": "application/json"
    }


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@router.post("/signup")
async def signup(request: AuthRequest):

    headers = get_auth_headers()

    url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/signup"

    payload = {
        "email": request.email,
        "password": request.password
    }

    try:

        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                json=payload
            )

            if response.status_code >= 400:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.json().get(
                        "msg",
                        response.json().get(
                            "message",
                            "Registration failed."
                        )
                    )
                )

            data = response.json()

            return {
                "success": True,
                "message": (
                    "Registration successful. "
                    "Please verify your email if confirmation is required."
                ),
                "user": data.get("user"),
                "session": data.get("session")
            }

    except HTTPException:
        raise

    except httpx.RequestError as exc:

        logger.error(f"Signup connection error: {exc}")

        raise HTTPException(
            status_code=503,
            detail="Authentication service is unavailable."
        )


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@router.post("/login")
async def login(request: AuthRequest):

    headers = get_auth_headers()

    url = (
        f"{SUPABASE_URL.rstrip('/')}"
        "/auth/v1/token?grant_type=password"
    )

    payload = {
        "email": request.email,
        "password": request.password
    }

    try:

        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                json=payload
            )

            if response.status_code >= 400:
                raise HTTPException(
                    status_code=401,
                    detail="Invalid email or password."
                )

            data = response.json()

            return {
                "success": True,
                "message": "Login successful.",
                "access_token": data.get("access_token"),
                "refresh_token": data.get("refresh_token"),
                "token_type": data.get("token_type"),
                "expires_in": data.get("expires_in"),
                "user": data.get("user")
            }

    except HTTPException:
        raise

    except httpx.RequestError as exc:

        logger.error(f"Login connection error: {exc}")

        raise HTTPException(
            status_code=503,
            detail="Authentication service is unavailable."
        )


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user)
):

    headers = get_auth_headers()

    headers["Authorization"] = (
        f"Bearer {current_user['access_token']}"
    )

    url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/logout"

    try:

        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers
            )

            response.raise_for_status()

            return {
                "success": True,
                "message": "Logout successful."
            }

    except httpx.HTTPStatusError as exc:

        logger.error(
            f"Logout HTTP error: {exc.response.text}"
        )

        raise HTTPException(
            status_code=401,
            detail="Unable to complete logout."
        )

    except httpx.RequestError as exc:

        logger.error(f"Logout connection error: {exc}")

        raise HTTPException(
            status_code=503,
            detail="Authentication service is unavailable."
        )
