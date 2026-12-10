from io import BytesIO
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from .config import UPLOAD_DIR, ALLOWED_IMAGE_FORMATS
import hashlib


def validate_image(contents: bytes, content_type: str) -> str:
    # check whether uploaded content type is validated
    allowed_content_types = ALLOWED_IMAGE_FORMATS.values()

    if content_type not in allowed_content_types:
        raise ValueError("unsupported image type")

    try:
        # open image from memory
        image = Image.open(BytesIO(contents))
        # verify image integrity
        image.verify()

        # reopen image to read its properities
        image = Image.open(BytesIO(contents))

        image_format = image.format
        width,height = image.size


        # check actual image format
        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError("Unsupported image format")

        # check whether MIME type matches actual format
        expected_content_type = ALLOWED_IMAGE_FORMATS[image_format]
        if content_type not in expected_content_type:
            raise ValueError("Image contetn type doesn't match its actual format")
        return {
            "format": image_format,
            "width": width,
            "height": height
        }
    except(UnidentifiedImageError,OSError)as error:
        raise ValueError("Invalid or corrupted Image") from error


def save_image(contents: bytes, image_format: str)-> str:

    # Map image format to file extension
    extensions= {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp"
    }
    if image_format not in extensions:
        raise ValueError("Unsupported image format")


    # generate a unique filename
    filename = f"{uuid4().hex}{extensions[image_format]}"
    # create complete file path
    file_path = UPLOAD_DIR / filename

    # save image 
    file_path.write_bytes(contents)

    return filename

def find_duplicate_image(contents: bytes) -> str | None:

    # content SHA0256 hash of uploaded image
    uploaded_hash = hashlib.sha256(contents).hexdigest()

    # supported image extensions
    allowed_extensions = {".jpg", ".jpeg", ".png", ".webp"}

    # check existing uploaded images
    for existing_file in UPLOAD_DIR.iterdir():

        if not existing_file.is_file():
            continue

        if existing_file.suffix.lower() not in allowed_extensions:
            continue

        # Calculate hash of existing image
        existing_hash = hashlib.sha256(
            existing_file.read_bytes()
        ).hexdigest()

        # compare hashes
        if uploaded_hash == existing_hash:
            return existing_file.name

    return None