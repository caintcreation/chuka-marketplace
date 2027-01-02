
from django import forms
from PIL import Image, UnidentifiedImageError


ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_image_upload(
    image,
    *,
    max_size,
    max_pixels=20_000_000,
):
    if image.size > max_size:
        raise forms.ValidationError(
            "Image size must not exceed 5 MB."
        )

    try:
        with Image.open(image) as uploaded_image:
            image_format = uploaded_image.format
            width, height = uploaded_image.size

            if image_format not in ALLOWED_IMAGE_FORMATS:
                raise forms.ValidationError(
                    "Only JPEG, PNG and WEBP images are allowed."
                )

            if width * height > max_pixels:
                raise forms.ValidationError(
                    "Image dimensions are too large."
                )

            uploaded_image.verify()

    except forms.ValidationError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        SyntaxError,
    ) as exc:
        raise forms.ValidationError(
            "Upload a valid image file."
        ) from exc

    finally:
        image.seek(0)

    return image
