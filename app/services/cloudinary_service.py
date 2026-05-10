import logging

import cloudinary.uploader

logger = logging.getLogger(__name__)


def upload_image(file) -> str:
    """Upload a file object to Cloudinary and return the secure URL.

    Args:
        file: A file-like object (e.g. from request.files).

    Returns:
        The secure URL string of the uploaded image.

    Raises:
        RuntimeError: If the upload fails.
    """
    try:
        result = cloudinary.uploader.upload(file, folder="cemetery")
        return result["secure_url"]
    except Exception as e:
        logger.error("Cloudinary upload failed: %s", e, exc_info=True)
        raise RuntimeError("Image upload failed") from e
