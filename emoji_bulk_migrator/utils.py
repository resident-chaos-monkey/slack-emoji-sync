"""Utility functions shared across the emoji sync application."""


def detect_content_type(filename: str) -> str:
    """Detect content type from filename extension.

    Args:
        filename: The filename with extension.

    Returns:
        MIME type string for the image.
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    type_map = {
        "png": "image/png",
        "gif": "image/gif",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
    }
    return type_map.get(ext, "image/png")
