"""Input validation, security guards, image verification, and execution timeouts."""

from __future__ import annotations

import concurrent.futures
import io
import re
from typing import Any, Callable, TypeVar

from PIL import Image, UnidentifiedImageError

T = TypeVar("T")

FORBIDDEN_PATTERNS = [
    r"__",
    r"\bimport\b",
    r"\beval\b",
    r"\bexec\b",
    r"\bopen\b",
    r"\bcompile\b",
    r"\bglobals\b",
    r"\blocals\b",
    r"\bgetattr\b",
    r"\bsetattr\b",
    r"\bdelattr\b",
    r"\bvars\b",
    r"\bdir\b",
    r"\blambda\b",
    r"\bos\b",
    r"\bsys\b",
    r"\bsubprocess\b",
    r"\bclass\b",
    r"\bdef\b",
    r";",
]

_FORBIDDEN_REGEX = re.compile("|".join(FORBIDDEN_PATTERNS), re.IGNORECASE)

ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}


class MathValidationError(ValueError):
    """Raised when a mathematical expression fails safety or syntax checks."""


class MathTimeoutError(TimeoutError):
    """Raised when a symbolic calculation exceeds the time budget."""


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails type, size, or integrity checks."""


def validate_math_text(expr: str, max_length: int = 800) -> str:
    """Validate raw math input string against length and code-injection patterns."""
    if not isinstance(expr, str):
        raise MathValidationError("Expression must be a text string.")
    cleaned = expr.strip()
    if not cleaned:
        raise MathValidationError("Expression cannot be empty.")
    if len(cleaned) > max_length:
        raise MathValidationError(f"Expression exceeds maximum allowed length of {max_length} characters.")
    if _FORBIDDEN_REGEX.search(cleaned):
        raise MathValidationError("Unable to interpret this mathematical expression. Please check your equation.")

    # Guard against extreme nested powers or huge factorials (e.g., 9^9^9 or 99999!)
    if re.search(r"(\^|\*\*)\s*\d{4,}", cleaned) or re.search(r"\d{4,}\s*!", cleaned):
        raise MathValidationError("This calculation is too complex to process within the current limit.")
    if cleaned.count("^") + cleaned.count("**") > 12:
        raise MathValidationError("This calculation is too complex to process within the current limit.")

    # Check balanced parentheses and brackets
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack: list[str] = []
    for ch in cleaned:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in pairs.values():
            if not stack or stack.pop() != ch:
                raise MathValidationError("Unbalanced brackets or parentheses in expression.")
    if stack:
        raise MathValidationError("Unbalanced brackets or parentheses in expression.")

    return cleaned


def validate_variable_name(var_name: str) -> str:
    """Ensure variable name is a simple mathematical identifier."""
    cleaned = var_name.strip()
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,11}", cleaned):
        raise MathValidationError("Invalid variable name.")
    if _FORBIDDEN_REGEX.search(cleaned):
        raise MathValidationError("Invalid variable name.")
    return cleaned


def run_with_timeout(fn: Callable[..., T], timeout_seconds: float, *args: Any, **kwargs: Any) -> T:
    """Execute a synchronous callable with a wall-clock timeout."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(fn, *args, **kwargs)
        try:
            return future.result(timeout=timeout_seconds)
        except concurrent.futures.TimeoutError as exc:
            raise MathTimeoutError("This calculation is too complex to process within the current limit.") from exc


def validate_image_upload(data: bytes, content_type: str | None, max_bytes: int) -> tuple[bytes, str]:
    """Validate uploaded image size, MIME type, and actual image payload via Pillow."""
    if not data:
        raise ImageValidationError("Uploaded image file is empty.")
    if len(data) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ImageValidationError(f"Image size exceeds the {max_mb} MB limit.")

    if content_type and content_type.lower() not in ALLOWED_IMAGE_MIME_TYPES:
        raise ImageValidationError("Unsupported image format. Please upload a JPEG, PNG, or WebP image.")

    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
        with Image.open(io.BytesIO(data)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_PIL_FORMATS:
                raise ImageValidationError("Unsupported image format. Please upload a JPEG, PNG, or WebP image.")
            width, height = img.size
            if width < 8 or height < 8 or width > 8192 or height > 8192:
                raise ImageValidationError("Image dimensions are invalid or too large.")
            normalized_mime = f"image/{fmt.lower()}"
            return data, normalized_mime
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("Unable to read the uploaded image file. Please upload a valid JPEG, PNG, or WebP image.") from exc
