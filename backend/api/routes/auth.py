
import logging
from typing import Optional

import httpx

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from backend.core.config import (
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

from backend.core.http import SSL_CONTEXT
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


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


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
# SUPABASE AUTH ERRORS
# --------------------------------------------------

def auth_error(
    response: httpx.Response,
    default_detail: str,
    default_status: Optional[int] = None
) -> HTTPException:
    """
    Turn a failed Supabase Auth response into a clear error.
    With default_status, unrecognised errors hide Supabase's own message.
    """

    try:
        body = response.json()
    except ValueError:
        body = {}

    code = body.get("error_code")

    if response.status_code >= 500:
        logger.error(f"Supabase Auth error: {response.text}")
        return HTTPException(503, "Authentication service is unavailable.")

    if response.status_code == 429:
        return HTTPException(
            429, "Too many attempts. Wait a few minutes and try again."
        )

    if code == "email_not_confirmed":
        return HTTPException(
            403,
            "Your email isn't confirmed yet. Open the confirmation link "
            "we emailed you, then sign in."
        )

    message = body.get("msg") or body.get("message") or ""

    if code == "user_already_exists" or "already registered" in message:
        return HTTPException(
            409, "An account with this email already exists. Sign in instead."
        )

    if default_status:
        return HTTPException(default_status, default_detail)

    return HTTPException(response.status_code, message or default_detail)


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

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                json=payload
            )

            if response.status_code >= 400:
                raise auth_error(response, "Registration failed.")

            data = response.json()

            return {
                "success": True,
                "message": (
                    "Registration successful. "
                    "Please verify your email if confirmation is required."
                ),
                # Without email confirmation Supabase signs the user in and
                # nests the user; otherwise the response is the user itself.
                "user": data.get("user") or data,
                "access_token": data.get("access_token"),
                "refresh_token": data.get("refresh_token"),
                "expires_in": data.get("expires_in")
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

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                json=payload
            )

            if response.status_code >= 400:
                raise auth_error(response, "Invalid email or password.", 401)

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
# RENEW AN EXPIRED SESSION
# --------------------------------------------------

@router.post("/refresh")
async def refresh(request: RefreshRequest):

    headers = get_auth_headers()

    url = (
        f"{SUPABASE_URL.rstrip('/')}"
        "/auth/v1/token?grant_type=refresh_token"
    )

    try:

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

            response = await client.post(
                url=url,
                headers=headers,
                json={"refresh_token": request.refresh_token}
            )

    except httpx.RequestError as exc:

        logger.error(f"Session refresh connection error: {exc}")

        raise HTTPException(
            status_code=503,
            detail="Authentication service is unavailable."
        )

    if response.status_code >= 400:
        raise auth_error(response, "Your session has ended. Sign in again.", 401)

    data = response.json()

    return {
        "success": True,
        "access_token": data.get("access_token"),
        "refresh_token": data.get("refresh_token"),
        "expires_in": data.get("expires_in")
    }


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

    url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/logout?scope=local"

    try:

        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=30.0) as client:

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
