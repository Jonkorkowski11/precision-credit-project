"""
=============================================================================
PERCISION CREDIT REPAIR — File Storage Service
=============================================================================
Handles file uploads with local storage for development and S3 for production.
=============================================================================
"""

import os
import uuid
import logging
from pathlib import Path

from app.config import settings

logger = logging.getLogger("PercisionCore.Storage")


class StorageService:
    """
    File storage abstraction.
    - Dev: saves to local `uploads/` directory
    - Prod: uploads to AWS S3 / Cloudflare R2
    """

    @staticmethod
    def _ensure_dir(directory: str):
        Path(directory).mkdir(parents=True, exist_ok=True)

    @classmethod
    def save_upload(cls, content: bytes, filename: str, subfolder: str = "reports") -> str:
        """
        Save an uploaded file. Returns the file path/URL.

        Args:
            content: Raw file bytes
            filename: Original filename
            subfolder: Subdirectory (e.g., 'reports', 'pdfs')

        Returns:
            File path (local) or URL (S3)
        """
        # Generate unique filename to prevent collisions
        ext = Path(filename).suffix or ".pdf"
        unique_name = f"{uuid.uuid4().hex[:12]}_{filename}"

        if settings.AWS_ACCESS_KEY_ID and settings.S3_BUCKET_NAME != "percision-documents":
            # Production: Upload to S3
            return cls._upload_to_s3(content, unique_name, subfolder)
        else:
            # Development: Save locally
            return cls._save_local(content, unique_name, subfolder)

    @classmethod
    def _save_local(cls, content: bytes, filename: str, subfolder: str) -> str:
        """Save file to local uploads directory."""
        upload_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            settings.UPLOAD_DIR,
            subfolder,
        )
        cls._ensure_dir(upload_dir)

        filepath = os.path.join(upload_dir, filename)
        with open(filepath, "wb") as f:
            f.write(content)

        logger.info(f"📁 File saved locally: {filepath}")
        return filepath

    @classmethod
    def _upload_to_s3(cls, content: bytes, filename: str, subfolder: str) -> str:
        """Upload file to AWS S3 / Cloudflare R2."""
        try:
            import boto3

            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.S3_REGION,
            )

            key = f"{subfolder}/{filename}"
            s3.put_object(
                Bucket=settings.S3_BUCKET_NAME,
                Key=key,
                Body=content,
                ContentType="application/pdf",
                ServerSideEncryption="AES256",
            )

            url = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/{key}"
            logger.info(f"☁️  File uploaded to S3: {url}")
            return url

        except Exception as e:
            logger.error(f"❌ S3 upload failed: {e}. Falling back to local storage.")
            return cls._save_local(content, filename, subfolder)

    @classmethod
    def save_generated_pdf(cls, content: bytes, filename: str) -> str:
        """Save a generated dispute letter PDF."""
        return cls.save_upload(content, filename, subfolder="generated_pdfs")
