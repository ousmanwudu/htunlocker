import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from backend.app.config import settings


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        use_ssl=settings.S3_USE_SSL,
        config=Config(signature_version="s3v4"),
    )


s3_client = get_s3_client()


def ensure_bucket_exists(bucket_name: str = settings.S3_BUCKET_NAME) -> None:
    client = get_s3_client()
    try:
        client.head_bucket(Bucket=bucket_name)
    except ClientError:
        client.create_bucket(Bucket=bucket_name)


def generate_presigned_url(
    object_key: str,
    bucket_name: str = settings.S3_BUCKET_NAME,
    expires_in: int = 3600,
) -> str:
    client = get_s3_client()
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket_name, "Key": object_key},
        ExpiresIn=expires_in,
    )

# import boto3
# from botocore.config import Config

# s3_client = boto3.client(
#     "s3",
#     endpoint_url="http://localhost:9000",      # MinIO
#     aws_access_key_id="minioadmin",
#     aws_secret_access_key="minioadmin",
#     config=Config(signature_version="s3v4", region_name="us-east-1"),
# )


# def presigned_get(bucket: str, key: str, ttl: int = 3600) -> str:
#     return s3_client.generate_presigned_url(
#         "get_object",
#         Params={"Bucket": bucket, "Key": key},
#         ExpiresIn=ttl,
#     )


# def presigned_put(bucket: str, key: str, ttl: int = 3600) -> str:
#     return s3_client.generate_presigned_url(
#         "put_object",
#         Params={"Bucket": bucket, "Key": key},
#         ExpiresIn=ttl,
#     )