"""A person's email address and phone number, and a household's IBAN: checked as people type
them, and kept in the one form the app uses."""

import re
import unicodedata

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
#: Characters people write a phone number with, before it is normalised.
PHONE_TYPED = r"^[+\d\s().\-/]*$"


class InvalidContact(ValueError):
    """An address, number or name that cannot be one: ``code`` is "invalid_email",
    "invalid_phone", "invalid_iban" or "invalid_account_holder"."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def email(value: str) -> str:
    """An email address trimmed, or "" for none."""
    value = value.strip()
    if value and (len(value) > 254 or not EMAIL.match(value)):
        raise InvalidContact("invalid_email")
    return value


def phone(value: str, country_code: str) -> str:
    """A phone number in international form ("+351912345678"), or "" for none.

    Spaces, dots, dashes and brackets are dropped; "00" stands for "+"; a number without either
    is taken to be in ``country_code``'s country, as people write their own country's numbers.
    """
    digits = re.sub(r"[\s().\-/]", "", value)
    if not digits:
        return ""
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if not digits.startswith("+"):
        digits = f"+{country_code}{digits}"
    if not re.fullmatch(r"\+\d{8,15}", digits):
        raise InvalidContact("invalid_phone")
    return digits


def iban(value: str) -> str:
    """An IBAN in its electronic form ("PT50000201231234567890154"), or "" for none.

    Spaces are dropped and letters upper-cased. It must be a country's two letters, two check
    digits and up to 30 letters or digits, all ASCII, and pass the ISO 13616 check (mod 97),
    which catches any single mistyped character and any two swapped. Anything else, such as
    hyphens or another script's digits, is refused rather than stored.
    """
    compact = re.sub(r"\s", "", value).upper()
    if not compact:
        return ""
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}", compact):
        raise InvalidContact("invalid_iban")
    rearranged = compact[4:] + compact[:4]
    if int("".join(str(int(char, 36)) for char in rearranged)) % 97 != 1:
        raise InvalidContact("invalid_iban")
    return compact


def iban_grouped(value: str) -> str:
    """An IBAN in groups of four, as it is printed for people to read and type."""
    return " ".join(value[i : i + 4] for i in range(0, len(value), 4))


def account_holder(value: str) -> str:
    """The name an account is held in, trimmed.

    Control and formatting characters are refused: a line break or a right-to-left override in
    the name a payment goes to could make it read as something else where it is shown.
    """
    value = value.strip()
    if any(unicodedata.category(char) in ("Cc", "Cf") for char in value):
        raise InvalidContact("invalid_account_holder")
    return value
