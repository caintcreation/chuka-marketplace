
import re

from django.core.exceptions import ValidationError


KENYAN_MOBILE_PATTERN = re.compile(
    r"^(?:0[17]\d{8}|254[17]\d{8}|\+254[17]\d{8})$"
)


def normalize_kenyan_phone_number(phone_number):
    """
    Validate and normalize Kenyan mobile numbers to +254XXXXXXXXX.

    Accepted examples:
    0712345678
    0112345678
    254712345678
    +254712345678
    """

    if not phone_number:
        return ""

    phone_number = str(phone_number).strip()

    # Allow common visual separators.
    phone_number = re.sub(r"[\s\-()]", "", phone_number)

    if not KENYAN_MOBILE_PATTERN.fullmatch(phone_number):
        raise ValidationError(
            "Enter a valid phone number. Use a Kenyan mobile number "
            "such as 0712345678 or +254712345678."
        )

    if phone_number.startswith("0"):
        phone_number = "+254" + phone_number[1:]

    elif phone_number.startswith("254"):
        phone_number = "+" + phone_number

    return phone_number
