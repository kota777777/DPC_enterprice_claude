import os
from abc import ABC, abstractmethod
from pathlib import Path
from django.conf import settings
from apps.common.constants import YEAR_DIR_MAP


class ExcelStorageBackend(ABC):
    """Abstract base class for Excel file storage backends."""

    @abstractmethod
    def get_file_path(self, filename: str, year: int) -> str:
        """Return the full path/key for the given filename and year."""
        raise NotImplementedError

    @abstractmethod
    def file_exists(self, filename: str, year: int) -> bool:
        """Check if the file exists."""
        raise NotImplementedError

    @abstractmethod
    def open_file(self, filename: str, year: int):
        """Return a file-like object for openpyxl to read."""
        raise NotImplementedError


class LocalExcelStorage(ExcelStorageBackend):
    """Reads Excel files from local filesystem."""

    def __init__(self, base_dir: str = None):
        self.base_dir = base_dir or settings.EXCEL_BASE_DIR

    def get_file_path(self, filename: str, year: int) -> str:
        year_dir = YEAR_DIR_MAP.get(year, '')
        return os.path.join(self.base_dir, year_dir, filename)

    def file_exists(self, filename: str, year: int) -> bool:
        return os.path.exists(self.get_file_path(filename, year))

    def open_file(self, filename: str, year: int):
        path = self.get_file_path(filename, year)
        return open(path, 'rb')


class S3ExcelStorage(ExcelStorageBackend):
    """Reads Excel files from AWS S3."""

    def __init__(self, bucket_name: str = None, prefix: str = 'excel/'):
        import boto3
        self.s3 = boto3.client('s3')
        self.bucket = bucket_name or settings.AWS_STORAGE_BUCKET_NAME
        self.prefix = prefix

    def get_file_path(self, filename: str, year: int) -> str:
        year_dir = YEAR_DIR_MAP.get(year, '')
        return f"{self.prefix}{year_dir}/{filename}"

    def file_exists(self, filename: str, year: int) -> bool:
        try:
            self.s3.head_object(Bucket=self.bucket, Key=self.get_file_path(filename, year))
            return True
        except Exception:
            return False

    def open_file(self, filename: str, year: int):
        import io
        key = self.get_file_path(filename, year)
        response = self.s3.get_object(Bucket=self.bucket, Key=key)
        return io.BytesIO(response['Body'].read())


def get_storage_backend() -> ExcelStorageBackend:
    """Return the appropriate storage backend based on settings."""
    if getattr(settings, 'USE_S3', False):
        return S3ExcelStorage()
    return LocalExcelStorage()
