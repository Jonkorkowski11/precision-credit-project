"""
=============================================================================
Experian API Integration Service — Enterprise Credit Access
=============================================================================
Service for communicating with Experian's B2B Credit APIs.
Handles OAuth2 authentication and data retrieval for the 3 bureaus.
=============================================================================
"""

import logging
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime, timezone

import httpx
from app.config import settings

logger = logging.getLogger("PercisionCore.Experian")

class ExperianEnvironment(str, Enum):
    SANDBOX = "sandbox"
    PRODUCTION = "production"

class ExperianAPIError(Exception):
    """Custom exception for Experian API failures."""
    def __init__(self, status_code: int, message: str, details: dict = None):
        self.status_code = status_code
        self.message = message
        self.details = details or {}
        super().__init__(f"Experian API Error [{status_code}]: {message}")

class ExperianService:
    """
    Client for Experian's API.
    Handles OAuth2 token management and endpoint calls.
    """
    
    _BASE_URLS = {
        ExperianEnvironment.SANDBOX: "https://sandbox-api.experian.com",
        ExperianEnvironment.PRODUCTION: "https://api.experian.com",
    }
    
    _token_cache: Dict[str, Any] = {}

    @classmethod
    def _get_base_url(cls) -> str:
        env = ExperianEnvironment(settings.EXPERIAN_ENVIRONMENT)
        return cls._BASE_URLS[env]

    @classmethod
    async def _get_access_token(cls) -> str:
        """Retrieve or refresh OAuth2 access token."""
        now = datetime.now(timezone.utc).timestamp()
        
        # Check cache (with 1-minute buffer)
        if cls._token_cache.get("token") and cls._token_cache.get("expires_at", 0) > now + 60:
            return cls._token_cache["token"]

        logger.info("🔐 Refreshing Experian OAuth2 token...")
        
        async with httpx.AsyncClient() as client:
            url = f"{cls._get_base_url()}/oauth2/v1/token"
            data = {
                "grant_type": "client_credentials",
                "client_id": settings.EXPERIAN_CLIENT_ID,
                "client_secret": settings.EXPERIAN_CLIENT_SECRET,
            }
            
            response = await client.post(url, data=data, timeout=10.0)
            
            if response.status_code != 200:
                logger.error(f"❌ Failed to get Experian token: {response.text}")
                raise ExperianAPIError(response.status_code, "Authentication failed")

            token_data = response.json()
            cls._token_cache = {
                "token": token_data["access_token"],
                "expires_at": now + int(token_data.get("expires_in", 3600))
            }
            
            return cls._token_cache["token"]

    @classmethod
    async def get_credit_report(cls, pii_data: dict) -> dict:
        """
        Pull a full credit report (soft pull).
        pii_data should include: ssn, dob, firstName, lastName, address, etc.
        """
        token = await cls._get_access_token()
        url = f"{cls._get_base_url()}/riskmanagement/v1/reports/credit"
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Add-On-Token": settings.EXPERIAN_API_KEY # Some Experian APIs use an extra key
        }
        
        # This is a simplified request structure; actual Experian API varies by product
        payload = {
            "consumerPii": {
                "primaryApplicant": {
                    "names": [{"firstName": pii_data["firstName"], "lastName": pii_data["lastName"]}],
                    "addresses": [{"line1": pii_data["address"], "city": pii_data.get("city"), "state": pii_data.get("state"), "zipCode": pii_data.get("zip")}],
                    "ssn": {"ssn": pii_data["ssn"]},
                    "dob": {"dob": pii_data["dob"]}
                }
            },
            "requestOptions": {
                "reportFormat": "JSON",
                "serviceType": "SOFT_PULL"
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers, timeout=30.0)
            
            if response.status_code != 200:
                raise ExperianAPIError(response.status_code, response.text)
                
            return response.json()

    @classmethod
    async def get_scores(cls, pii_data: dict) -> dict:
        """Fetch VantageScore or FICO scores."""
        # Implementation similar to get_credit_report but for score endpoint
        pass
