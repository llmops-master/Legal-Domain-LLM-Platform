"""MinIO object storage implementation"""

import logging
from minio import Minio
from minio.error import ResponseError
from .s3_interface import StorageInterface

logger = logging.getLogger(__name__)

class MinIOStorage(StorageInterface):
    """MinIO storage implementation (S3-compatible)"""
    
    def __init__(self, endpoint: str, access_key: str, secret_key: str, secure: bool = True):
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )
    
    def create_bucket(self, bucket: str) -> bool:
        try:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
                logger.info(f"Created bucket: {bucket}")
            return True
        except ResponseError as e:
            logger.error(f"Bucket creation failed: {e}")
            return False
    
    def upload_file(self, file_path: str, bucket: str, key: str) -> bool:
        try:
            self.create_bucket(bucket)
            self.client.fput_object(bucket, key, file_path)
            logger.info(f"Uploaded {file_path} to minio://{bucket}/{key}")
            return True
        except ResponseError as e:
            logger.error(f"Upload failed: {e}")
            return False
    
    def download_file(self, bucket: str, key: str, file_path: str) -> bool:
        try:
            self.client.fget_object(bucket, key, file_path)
            logger.info(f"Downloaded minio://{bucket}/{key} to {file_path}")
            return True
        except ResponseError as e:
            logger.error(f"Download failed: {e}")
            return False
    
    def delete_file(self, bucket: str, key: str) -> bool:
        try:
            self.client.remove_object(bucket, key)
            logger.info(f"Deleted minio://{bucket}/{key}")
            return True
        except ResponseError as e:
            logger.error(f"Delete failed: {e}")
            return False
    
    def list_files(self, bucket: str, prefix: str = "") -> list:
        try:
            objects = self.client.list_objects(bucket, prefix=prefix, recursive=True)
            return [obj.object_name for obj in objects]
        except ResponseError as e:
            logger.error(f"List failed: {e}")
            return []
