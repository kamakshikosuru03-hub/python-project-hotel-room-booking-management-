"""Guest model and CSV conversion helpers."""

from validators import validate_email, validate_name, validate_phone


class Guest:
    """Represent a hotel guest with validated contact details."""

    def __init__(self, guest_id, name, phone, email):
        """Initialize a guest record."""
        self.guest_id = guest_id
        self.name = name
        self.phone = phone
        self.email = email

    @property
    def guest_id(self):
        """Return the guest ID."""
        return self._guest_id

    @guest_id.setter
    def guest_id(self, value):
        """Set a non-empty guest ID."""
        cleaned_value = str(value).strip()
        if not cleaned_value:
            raise ValueError("Guest ID cannot be empty.")
        self._guest_id = cleaned_value

    @property
    def name(self):
        """Return the guest name."""
        return self._name

    @name.setter
    def name(self, value):
        """Set a non-empty guest name."""
        self._name = validate_name(value)

    @property
    def phone(self):
        """Return the guest phone number."""
        return self._phone

    @phone.setter
    def phone(self, value):
        """Set a valid ten-digit phone number."""
        self._phone = validate_phone(value)

    @property
    def email(self):
        """Return the guest email address."""
        return self._email

    @email.setter
    def email(self, value):
        """Set a valid email address."""
        self._email = validate_email(value)

    def to_row(self):
        """Return this guest as a CSV-compatible dictionary."""
        return {
            "guest_id": self.guest_id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
        }

    @classmethod
    def from_row(cls, row):
        """Build a guest from a CSV dictionary row."""
        return cls(row["guest_id"], row["name"], row["phone"], row["email"])

    def __str__(self):
        """Return a readable guest summary."""
        return "{} | {} | {} | {}".format(
            self.guest_id, self.name, self.phone, self.email
        )
