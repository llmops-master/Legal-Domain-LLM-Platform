"""S3-compatible object storage interface"""

import logging
from typing import Optional
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class StorageInterface(ABC):
    """Abstract base for object storage"""
    
    @abstractmethod
    def upload_file(self, file_path: str, bucket: str, key: str) -> bool:
        pass
    
    @abstractmethod
    def download_file(self, bucket: str, key: str, file_path: str) -> bool:
        pass
    
    @abstractmethod
    def delete_file(self, bucket: str, key: str) -> bool:
        pass
    
    @abstractmethod
    def list_files(self, bucket: str, prefix: str = "") -> list:
        pass

class S3Storage(StorageInterface):
    """AWS S3 storage implementation"""
    
    def __init__(self, access_key: str, secret_key: str, endpoint_url: str = None, region: str = "us-east-1"):
        import boto3
        self.client = boto3.client(
            "s3",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            endpoint_url=endpoint_url,
            region_name=region,
        )
    
    def upload_file(self, file_path: str, bucket: str, key: str) -> bool:
        try:
            self.client.upload_file(file_path, bucket, key)
            logger.info(f"Uploaded {file_path} to s3://{bucket}/{key}")
            return True
        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return False
    
    def download_file(self, bucket: str, key: str, file_path: str) -> bool:
        try:
            self.client.download_file(bucket, key, file_path)
            logger.info(f"Downloaded s3://{bucket}/{key} to {file_path}")
            return True
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return False
    
    def delete_file(self, bucket: str, key: str) -> bool:
        try:
            self.client.delete_object(Bucket=bucket, Key=key)
            logger.info(f"Deleted s3://{bucket}/{key}")
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False
    
    def list_files(self, bucket: str, prefix: str = "") -> list:
        try:
            response = self.client.list_objects_v2(Bucket=bucket, Prefix=prefix)
            return [obj["Key"] for obj in response.get("Contents", [])]
        except Exception as e:
            logger.error(f"List failed: {e}")
            return []
