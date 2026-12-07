"""Input parsing and validation helpers for the console application."""

import datetime


def validate_name(name):
    """Return a trimmed non-empty guest name."""
    cleaned_name = str(name).strip()
    if not cleaned_name:
        raise ValueError("Name cannot be empty.")
    return cleaned_name


def validate_phone(phone):
    """Return a phone number containing exactly ten digits."""
    cleaned_phone = str(phone).strip()
    if len(cleaned_phone) != 10 or not cleaned_phone.isdigit():
        raise ValueError("Phone number must contain exactly 10 digits.")
    return cleaned_phone


def validate_email(email):
    """Return a minimally validated email address."""
    cleaned_email = str(email).strip()
    if cleaned_email.count("@") != 1:
        raise ValueError("Enter a valid email address.")
    local_part, domain = cleaned_email.split("@")
    if (
        not local_part
        or not domain
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
        or " " in cleaned_email
    ):
        raise ValueError("Enter a valid email address.")
    return cleaned_email


def validate_positive_price(price):
    """Convert a positive numeric price to float."""
    try:
        converted_price = float(price)
    except (TypeError, ValueError):
        raise ValueError("Price must be a positive number.")
    if converted_price <= 0:
        raise ValueError("Price must be a positive number.")
    return converted_price


def parse_date(date_text):
    """Parse a date string using the required YYYY-MM-DD format."""
    try:
        cleaned_text = str(date_text).strip()
        parsed_date = datetime.datetime.strptime(cleaned_text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError("Date must use YYYY-MM-DD format.")
    if parsed_date.strftime("%Y-%m-%d") != cleaned_text:
        raise ValueError("Date must use YYYY-MM-DD format.")
    return parsed_date


def read_non_empty(prompt):
    """Prompt repeatedly until the user enters non-empty text."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("ERROR: This value cannot be empty.")


def _read_validated(prompt, validator, message):
    """Prompt repeatedly until the supplied validator accepts the input."""
    while True:
        try:
            return validator(input(prompt))
        except ValueError as error:
            print("ERROR: {} {}".format(message, error))


def read_phone(prompt):
    """Prompt repeatedly for a valid ten-digit phone number."""
    return _read_validated(prompt, validate_phone, "Please try again.")


def read_email(prompt):
    """Prompt repeatedly for a valid email address."""
    return _read_validated(prompt, validate_email, "Please try again.")


def read_positive_price(prompt):
    """Prompt repeatedly for a positive numeric room price."""
    return _read_validated(prompt, validate_positive_price, "Please try again.")


def read_date(prompt, not_before_today=False):
    """Prompt for a valid ISO date and optionally disallow past dates."""
    while True:
        try:
            value = parse_date(input(prompt))
            if not_before_today and value < datetime.date.today():
                raise ValueError("Date cannot be in the past.")
            return value
        except ValueError as error:
            print("ERROR: {}".format(error))
