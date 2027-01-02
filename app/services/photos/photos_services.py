"""
Photos, kept in a private Cloudflare R2 bucket and shown through the app.

Needs R2_ENDPOINT_URL, R2_BUCKET, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY. Without
them, pages don't offer photos. Every photo is saved again as a JPEG of up to 1200
pixels, which also drops hidden details such as where it was taken.
"""
from __future__ import annotations

import io
import logging
import os
import re
import uuid
from functools import lru_cache
from typing import Any, Optional
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

SETTINGS = ("R2_ENDPOINT_URL", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
ADDRESS = "/recipes/photos/"
NAME = re.compile(r"[0-9a-f]{32}\.jpg")
MAX_BYTES, MAX_PIXELS, LONGEST_SIDE = 12 * 1024 * 1024, 25_000_000, 1200


class PhotoStorageError(Exception):
    """Photo storage isn't set up, or can't be reached."""

    def __init__(self):
        super().__init__("Photos aren't available right now. Try again later.")


def ready() -> bool:
    return all(os.environ.get(name, "").strip() for name in SETTINGS)


@lru_cache(maxsize=1)
def _client() -> Any:
    endpoint, _, key, secret = (os.environ[name].strip() for name in SETTINGS)
    address = urlsplit(endpoint)  # Cloudflare also shows it with the bucket's name on the end
    return boto3.client(
        "s3", endpoint_url=f"{address.scheme}://{address.netloc}", region_name="auto",
        aws_access_key_id=key, aws_secret_access_key=secret,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}, connect_timeout=5, read_timeout=15,
                      retries={"max_attempts": 2}))


def _request(action: str, name: str, **details: Any) -> Any:
    if not ready():
        raise PhotoStorageError()
    try:
        return getattr(_client(), action)(
            Bucket=os.environ["R2_BUCKET"].strip(), Key=f"recipes/{name}", **details)
    except ClientError as e:
        if e.response.get("Error", {}).get("Code") == "NoSuchKey":
            return None
        logger.error("Photo storage refused %s: %s", action, e)
        raise PhotoStorageError() from e
    except (BotoCoreError, ValueError) as e:
        logger.error("Couldn't reach photo storage for %s: %s", action, e)
        raise PhotoStorageError() from e


def open_picture(data: bytes) -> Image.Image:
    """An uploaded picture, the right way up. Raises ValueError if it isn't one we can use."""
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as opened:
            opened.draft("RGB", (LONGEST_SIDE, LONGEST_SIDE))  # opens big JPEGs at a smaller size, to save memory
            too_big = opened.width * opened.height > MAX_PIXELS
            picture = None if too_big else ImageOps.exif_transpose(opened).convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as e:
        raise ValueError("Choose a JPEG, PNG or WebP photo") from e
    if not picture:
        raise ValueError("This photo is too big. Choose a smaller one.")
    return picture


def _to_jpeg(data: bytes) -> bytes:
    picture = open_picture(data)
    picture.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
    page = Image.new("RGB", picture.size, "white")
    page.paste(picture, mask=picture)
    out = io.BytesIO()
    page.save(out, "JPEG", quality=82, optimize=True, progressive=True)
    return out.getvalue()


def save(data: bytes) -> str:
    """Keep a photo and return its address in the app."""
    name = f"{uuid.uuid4().hex}.jpg"
    _request("put_object", name, Body=_to_jpeg(data), ContentType="image/jpeg")
    return ADDRESS + name


def load(name: str) -> Optional[bytes]:
    found = _request("get_object", name) if NAME.fullmatch(name) else None
    if not found:
        return None
    try:
        return found["Body"].read()
    except BotoCoreError as e:
        raise PhotoStorageError() from e


def remove(address: Optional[str]) -> None:
    """Delete a photo. Pictures from other sites are left alone."""
    name = (address or "").removeprefix(ADDRESS)
    if (address or "").startswith(ADDRESS) and NAME.fullmatch(name):
        _request("delete_object", name)


def remove_quietly(address: Optional[str]) -> None:
    """For tidying up: a photo left behind does no harm, and the failure is in the log."""
    try:
        remove(address)
    except PhotoStorageError:
        pass
