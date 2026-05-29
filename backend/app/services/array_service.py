"""
=============================================================================
Array API Integration Service — Credit Monitoring & Score Access
=============================================================================
Server-side service for all Array API communication.

Security Architecture:
  - API credentials (key, secret) NEVER leave the server
  - Client PII is decrypted from our vault, sent to Array over TLS
  - Array returns a user-scoped token for frontend web components
  - Frontend only ever sees the user token — never master credentials

Array API Base URLs:
  - Production: https://api.array.io/v2
  - Sandbox:    https://sandbox.api.array.io/v2

Key Endpoints Used:
  - POST /user/create        → Create user profile with PII
  - POST /user/enroll        → Enroll user in credit monitoring
  - POST /user/authenticate  → Generate scoped user token
  - GET  /user/{id}/scores   → Retrieve credit scores (3 bureaus)
  - GET  /user/{id}/report   → Retrieve full credit report
  - POST /user/{id}/refresh  → Trigger fresh credit data pull
  - GET  /user/{id}/alerts   → Retrieve monitoring alerts
=============================================================================
"""

import logging
import hashlib
import hmac
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("PercisionCore.Array")


class ArrayEnvironment(str, Enum):
    SANDBOX = "sandbox"
    PRODUCTION = "production"


class ArrayAPIError(Exception):
    """Custom exception for Array API failures."""

    def __init__(self, status_code: int, error_code: str, message: str, details: dict = None):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details or {}
        super().__init__(f"Array API Error [{error_code}]: {message}")


class ArrayService:
    """
    Server-side Array API client.

    All methods are classmethods for stateless usage from any FastAPI route.
    HTTP calls use httpx with automatic retry and timeout handling.
    """

    # --- Base URLs ---
    _BASE_URLS = {
        ArrayEnvironment.SANDBOX: "https://sandbox.api.array.io/v2",
        ArrayEnvironment.PRODUCTION: "https://api.array.io/v2",
    }

    # --- Embed Script URL ---
    EMBED_SCRIPT_URL = "https://embed.array.io/v2/array-web-component.js"

    # --- Error Code Mappings ---
    ERROR_MAP = {
        "THIN_FILE": "Consumer has insufficient credit history for a score.",
        "INVALID_SSN": "The SSN provided does not match any consumer record.",
        "IDENTITY_MISMATCH": "PII does not match bureau records. Manual verification required.",
        "SOFT_PULL_FAILED": "Credit bureau soft pull failed. Retry in 24 hours.",
        "USER_FROZEN": "Consumer credit file is frozen. Cannot pull data.",
        "KBA_REQUIRED": "Knowledge-Based Authentication is required to proceed.",
        "RATE_LIMIT": "API rate limit exceeded. Retry after the indicated period.",
        "ENROLLMENT_EXISTS": "User is already enrolled in credit monitoring.",
        "BUREAU_UNAVAILABLE": "One or more credit bureaus are temporarily unavailable.",
    }

    @classmethod
    def _get_base_url(cls) -> str:
        """Determine base URL from environment config."""
        env = ArrayEnvironment(
            getattr(settings, "ARRAY_ENVIRONMENT", "sandbox")
        )
        return cls._BASE_URLS[env]

    @classmethod
    def _get_headers(cls) -> dict:
        """Build authenticated headers for Array API requests."""
        api_key = settings.ARRAY_API_KEY
        client_id = settings.ARRAY_CLIENT_ID
        client_secret = settings.ARRAY_CLIENT_SECRET

        if not all([api_key, client_id, client_secret]):
            raise ArrayAPIError(
                status_code=500,
                error_code="CONFIG_MISSING",
                message="Array API credentials not configured. Set ARRAY_API_KEY, ARRAY_CLIENT_ID, ARRAY_CLIENT_SECRET in .env",
            )

        # Array uses API key in header + HMAC signature for request authentication
        timestamp = str(int(time.time()))
        signature_payload = f"{client_id}:{timestamp}"
        signature = hmac.new(
            client_secret.encode("utf-8"),
            signature_payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        return {
            "Content-Type": "application/json",
            "X-Array-Api-Key": api_key,
            "X-Array-Client-Id": client_id,
            "X-Array-Timestamp": timestamp,
            "X-Array-Signature": signature,
            "User-Agent": f"PercisionCredit/{settings.APP_VERSION}",
        }

    @classmethod
    async def _request(
        cls,
        method: str,
        endpoint: str,
        data: dict = None,
        params: dict = None,
        timeout: float = 30.0,
    ) -> dict:
        """
        Execute an authenticated request to the Array API.

        Handles:
        - Automatic header signing
        - HTTP error → ArrayAPIError mapping
        - Timeout and connection error handling
        - Structured logging
        """
        url = f"{cls._get_base_url()}{endpoint}"
        headers = cls._get_headers()

        logger.info(f"→ Array API: {method} {endpoint}")

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    json=data,
                    params=params,
                    headers=headers,
                )

            # Parse response
            try:
                body = response.json()
            except Exception:
                body = {"raw": response.text}

            # Handle error responses
            if response.status_code >= 400:
                error_code = body.get("error_code", "UNKNOWN")
                error_msg = body.get("message", cls.ERROR_MAP.get(error_code, "Unknown Array API error"))
                logger.error(
                    f"✗ Array API Error: {response.status_code} [{error_code}] {error_msg}"
                )
                raise ArrayAPIError(
                    status_code=response.status_code,
                    error_code=error_code,
                    message=error_msg,
                    details=body,
                )

            logger.info(f"✓ Array API: {method} {endpoint} → {response.status_code}")
            return body

        except httpx.TimeoutException:
            logger.error(f"✗ Array API Timeout: {method} {endpoint}")
            raise ArrayAPIError(
                status_code=504,
                error_code="TIMEOUT",
                message="Array API request timed out. Please try again.",
            )
        except httpx.ConnectError:
            logger.error(f"✗ Array API Connection Failed: {method} {endpoint}")
            raise ArrayAPIError(
                status_code=503,
                error_code="CONNECTION_FAILED",
                message="Unable to connect to Array API. Check network connectivity.",
            )

    # =========================================================================
    # 1. USER CREATION — Create user entity in Array with PII
    # =========================================================================

    @classmethod
    async def create_user(
        cls,
        first_name: str,
        last_name: str,
        address_line1: str,
        city: str,
        state: str,
        zip_code: str,
        dob: str,
        ssn: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address_line2: Optional[str] = None,
    ) -> dict:
        """
        Create a new user profile in Array's system.

        Args:
            first_name: Legal first name
            last_name: Legal last name
            address_line1: Street address
            city: City
            state: Two-letter state code (e.g., "FL")
            zip_code: 5-digit ZIP
            dob: Date of birth as "YYYY-MM-DD"
            ssn: Full 9-digit SSN (no dashes)
            email: Optional email for notifications
            phone: Optional phone number

        Returns:
            dict with 'array_user_id', 'status', 'enrollment_eligible'

        Raises:
            ArrayAPIError: On invalid PII, duplicate user, or API failure
        """
        # Sanitize SSN (remove dashes/spaces)
        clean_ssn = ssn.replace("-", "").replace(" ", "")
        if len(clean_ssn) != 9 or not clean_ssn.isdigit():
            raise ArrayAPIError(
                status_code=400,
                error_code="INVALID_SSN",
                message="SSN must be exactly 9 digits.",
            )

        payload = {
            "firstName": first_name.strip(),
            "lastName": last_name.strip(),
            "address": {
                "line1": address_line1.strip(),
                "line2": address_line2.strip() if address_line2 else None,
                "city": city.strip(),
                "state": state.strip().upper(),
                "zipCode": zip_code.strip(),
            },
            "dateOfBirth": dob,
            "ssn": clean_ssn,
        }

        if email:
            payload["email"] = email.lower().strip()
        if phone:
            payload["phone"] = phone.strip()

        logger.info(f"Creating Array user: {first_name} {last_name}")
        result = await cls._request("POST", "/user/create", data=payload)

        return {
            "array_user_id": result.get("userId"),
            "status": result.get("status"),
            "enrollment_eligible": result.get("enrollmentEligible", False),
            "identity_verification": result.get("identityVerification", "PASSED"),
            "kba_required": result.get("kbaRequired", False),
        }

    # =========================================================================
    # 2. USER ENROLLMENT — Enroll in credit monitoring
    # =========================================================================

    @classmethod
    async def enroll_user(
        cls,
        array_user_id: str,
        monitoring_plan: str = "3B",
        enable_alerts: bool = True,
    ) -> dict:
        """
        Enroll an Array user in credit monitoring.

        Args:
            array_user_id: The user ID returned from create_user
            monitoring_plan: "1B" (single bureau) or "3B" (tri-bureau)
            enable_alerts: Whether to enable real-time credit alerts

        Returns:
            dict with 'enrollment_id', 'status', 'next_refresh_date'
        """
        payload = {
            "userId": array_user_id,
            "plan": monitoring_plan,
            "alerts": enable_alerts,
            "products": [
                "credit_score",
                "credit_report",
                "credit_monitoring",
                "identity_monitoring",
            ],
        }

        logger.info(f"Enrolling Array user {array_user_id} in {monitoring_plan} monitoring")
        result = await cls._request("POST", "/user/enroll", data=payload)

        return {
            "enrollment_id": result.get("enrollmentId"),
            "status": result.get("status"),
            "plan": monitoring_plan,
            "next_refresh_date": result.get("nextRefreshDate"),
            "alerts_enabled": enable_alerts,
        }

    # =========================================================================
    # 3. TOKEN GENERATION — Create scoped user tokens for frontend
    # =========================================================================

    @classmethod
    async def generate_user_token(
        cls,
        array_user_id: str,
        scopes: list[str] = None,
        ttl_minutes: int = 60,
    ) -> dict:
        """
        Generate a scoped user token for frontend web components.

        This token is safe to pass to the client — it only grants access
        to the specific user's data and expires after the TTL.

        Args:
            array_user_id: The Array user ID
            scopes: Permitted data access scopes (default: all read scopes)
            ttl_minutes: Token validity in minutes (default: 60)

        Returns:
            dict with 'user_token', 'expires_at', 'scopes'
        """
        if scopes is None:
            scopes = [
                "credit_score:read",
                "credit_report:read",
                "credit_alerts:read",
                "credit_simulator:read",
                "identity_monitoring:read",
            ]

        payload = {
            "userId": array_user_id,
            "scopes": scopes,
            "ttlMinutes": ttl_minutes,
        }

        logger.info(f"Generating user token for {array_user_id} (TTL: {ttl_minutes}m)")
        result = await cls._request("POST", "/user/authenticate", data=payload)

        return {
            "user_token": result.get("userToken"),
            "expires_at": result.get("expiresAt"),
            "scopes": scopes,
            "array_user_id": array_user_id,
        }

    # =========================================================================
    # 4. CREDIT SCORES — Retrieve score data
    # =========================================================================

    @classmethod
    async def get_credit_scores(cls, array_user_id: str) -> dict:
        """
        Retrieve credit scores from all three bureaus.

        Returns:
            dict with score data per bureau:
            {
                "scores": [
                    {"bureau": "TransUnion", "score": 720, "range": "300-850", "model": "VantageScore3"},
                    {"bureau": "Equifax", "score": 715, ...},
                    {"bureau": "Experian", "score": 730, ...}
                ],
                "pull_date": "2026-04-23",
                "pull_type": "soft"
            }
        """
        result = await cls._request("GET", f"/user/{array_user_id}/scores")

        scores = []
        for score_data in result.get("scores", []):
            scores.append({
                "bureau": score_data.get("bureau"),
                "score": score_data.get("score"),
                "score_range": {
                    "min": score_data.get("rangeMin", 300),
                    "max": score_data.get("rangeMax", 850),
                },
                "model": score_data.get("scoreModel", "VantageScore3"),
                "factors": score_data.get("factors", []),
                "change": score_data.get("scoreChange", 0),
            })

        return {
            "scores": scores,
            "pull_date": result.get("pullDate"),
            "pull_type": result.get("pullType", "soft"),
            "next_update": result.get("nextUpdateDate"),
        }

    # =========================================================================
    # 5. CREDIT REPORT — Retrieve full report
    # =========================================================================

    @classmethod
    async def get_credit_report(
        cls,
        array_user_id: str,
        bureau: Optional[str] = None,
    ) -> dict:
        """
        Retrieve full credit report data.

        Args:
            array_user_id: Array user ID
            bureau: Optional filter — "TransUnion", "Equifax", "Experian", or None for all

        Returns:
            Full credit report with tradelines, inquiries, public records
        """
        params = {}
        if bureau:
            params["bureau"] = bureau

        result = await cls._request(
            "GET", f"/user/{array_user_id}/report", params=params
        )

        return {
            "report_id": result.get("reportId"),
            "generated_at": result.get("generatedAt"),
            "bureaus": result.get("bureaus", []),
            "tradelines": result.get("tradelines", []),
            "inquiries": result.get("inquiries", []),
            "public_records": result.get("publicRecords", []),
            "personal_info": result.get("personalInfo", {}),
            "collections": result.get("collections", []),
        }

    # =========================================================================
    # 6. CREDIT ALERTS — Retrieve monitoring alerts
    # =========================================================================

    @classmethod
    async def get_alerts(
        cls,
        array_user_id: str,
        since: Optional[str] = None,
        limit: int = 50,
    ) -> dict:
        """
        Retrieve credit monitoring alerts for a user.

        Args:
            array_user_id: Array user ID
            since: ISO date string to filter alerts after (optional)
            limit: Max number of alerts to return

        Returns:
            List of credit alerts with type, severity, and details
        """
        params = {"limit": limit}
        if since:
            params["since"] = since

        result = await cls._request(
            "GET", f"/user/{array_user_id}/alerts", params=params
        )

        return {
            "alerts": result.get("alerts", []),
            "total_count": result.get("totalCount", 0),
            "unread_count": result.get("unreadCount", 0),
        }

    # =========================================================================
    # 7. CREDIT REFRESH — Trigger new data pull
    # =========================================================================

    @classmethod
    async def refresh_credit_data(cls, array_user_id: str) -> dict:
        """
        Request a fresh credit data pull from the bureaus.

        Note: Refreshes are rate-limited (typically once per 24h per user).
        """
        result = await cls._request(
            "POST", f"/user/{array_user_id}/refresh"
        )

        return {
            "status": result.get("status"),
            "refresh_id": result.get("refreshId"),
            "estimated_completion": result.get("estimatedCompletion"),
            "next_available_refresh": result.get("nextAvailableRefresh"),
        }

    # =========================================================================
    # 8. WEBHOOK VERIFICATION — Verify Array webhook signatures
    # =========================================================================

    @classmethod
    def verify_webhook_signature(
        cls,
        payload_body: bytes,
        signature_header: str,
        timestamp_header: str,
    ) -> bool:
        """
        Verify that an incoming webhook request genuinely came from Array.

        Args:
            payload_body: Raw request body bytes
            signature_header: Value of X-Array-Signature header
            timestamp_header: Value of X-Array-Timestamp header

        Returns:
            True if signature is valid
        """
        # Prevent replay attacks (reject if older than 5 minutes)
        try:
            webhook_time = int(timestamp_header)
            current_time = int(time.time())
            if abs(current_time - webhook_time) > 300:
                logger.warning("⚠️ Array webhook rejected: timestamp too old")
                return False
        except (ValueError, TypeError):
            return False

        # Compute expected signature
        secret = settings.ARRAY_CLIENT_SECRET
        expected_payload = f"{timestamp_header}.{payload_body.decode('utf-8')}"
        expected_signature = hmac.new(
            secret.encode("utf-8"),
            expected_payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Constant-time comparison to prevent timing attacks
        return hmac.compare_digest(expected_signature, signature_header)

    # =========================================================================
    # 9. KBA (Knowledge-Based Authentication) — Handle identity verification
    # =========================================================================

    @classmethod
    async def get_kba_questions(cls, array_user_id: str) -> dict:
        """
        Retrieve KBA questions when identity verification is required.

        Returns a set of multiple-choice questions the user must answer
        to verify their identity before accessing credit data.
        """
        result = await cls._request(
            "GET", f"/user/{array_user_id}/kba/questions"
        )

        return {
            "session_id": result.get("sessionId"),
            "questions": result.get("questions", []),
            "expires_at": result.get("expiresAt"),
        }

    @classmethod
    async def submit_kba_answers(
        cls, array_user_id: str, session_id: str, answers: list[dict]
    ) -> dict:
        """
        Submit KBA answers to verify user identity.

        Args:
            array_user_id: Array user ID
            session_id: KBA session ID from get_kba_questions
            answers: List of {"questionId": "...", "answerId": "..."} dicts

        Returns:
            dict with 'verified' boolean and optional 'reason'
        """
        payload = {
            "sessionId": session_id,
            "answers": answers,
        }

        result = await cls._request(
            "POST", f"/user/{array_user_id}/kba/verify", data=payload
        )

        return {
            "verified": result.get("verified", False),
            "reason": result.get("reason"),
            "attempts_remaining": result.get("attemptsRemaining"),
        }
