"""Room base class and specialized room types."""


class Room:
    """Represent a room and its base nightly rate."""

    room_type_name = "Standard"
    rate_multiplier = 1.0

    def __init__(self, room_number, price_per_night, status="Available"):
        """Initialize a room with a positive rate and valid status."""
        self.room_number = room_number
        self.room_type = self.room_type_name
        self.price_per_night = price_per_night
        self.status = status

    @property
    def room_number(self):
        """Return the room number."""
        return self._room_number

    @room_number.setter
    def room_number(self, value):
        """Set a non-empty room number."""
        cleaned_value = str(value).strip()
        if not cleaned_value:
            raise ValueError("Room number cannot be empty.")
        self._room_number = cleaned_value

    @property
    def room_type(self):
        """Return the room type."""
        return self._room_type

    @room_type.setter
    def room_type(self, value):
        """Set a supported room type label."""
        allowed_types = ("Standard", "Deluxe", "Suite")
        cleaned_value = str(value).strip().title()
        if cleaned_value not in allowed_types:
            raise ValueError("Room type must be Standard, Deluxe, or Suite.")
        self._room_type = cleaned_value

    @property
    def price_per_night(self):
        """Return the base nightly price."""
        return self._price_per_night

    @price_per_night.setter
    def price_per_night(self, value):
        """Set a positive numeric nightly price."""
        try:
            converted_value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Price per night must be a positive number.")
        if converted_value <= 0:
            raise ValueError("Price per night must be a positive number.")
        self._price_per_night = converted_value

    @property
    def status(self):
        """Return the room's current occupancy status."""
        return self._status

    @status.setter
    def status(self, value):
        """Set the room status to Available or Occupied."""
        cleaned_value = str(value).strip().title()
        if cleaned_value not in ("Available", "Occupied"):
            raise ValueError("Room status must be Available or Occupied.")
        self._status = cleaned_value

    def calculate_rate(self, nights):
        """Calculate the total room rate for at least one night."""
        return self.price_per_night * self.rate_multiplier * max(1, int(nights))

    def get_amenities(self):
        """Return amenities supplied with a standard room."""
        return ("Wi-Fi", "Private bathroom")

    def to_row(self):
        """Return this room as a CSV-compatible dictionary."""
        return {
            "room_number": self.room_number,
            "room_type": self.room_type,
            "price_per_night": "{:.2f}".format(self.price_per_night),
            "status": self.status,
        }

    @classmethod
    def from_row(cls, row):
        """Build the appropriate room subclass from a CSV row."""
        room_types = {
            "standard": StandardRoom,
            "deluxe": DeluxeRoom,
            "suite": SuiteRoom,
        }
        room_class = room_types.get(str(row["room_type"]).strip().lower())
        if room_class is None:
            raise ValueError("Unknown room type.")
        return room_class(row["room_number"], row["price_per_night"], row["status"])

    def __str__(self):
        """Return a readable room summary."""
        return "{} | {} | ${:.2f}/night | {}".format(
            self.room_number, self.room_type, self.price_per_night, self.status
        )


class StandardRoom(Room):
    """Represent a standard room."""

    room_type_name = "Standard"
    rate_multiplier = 1.0

    def calculate_rate(self, nights):
        """Calculate standard-room charges using the base nightly rate."""
        return self.price_per_night * max(1, int(nights))

    def get_amenities(self):
        """Return standard-room amenities."""
        return ("Wi-Fi", "Private bathroom")


class DeluxeRoom(Room):
    """Represent a deluxe room with a premium rate and amenities."""

    room_type_name = "Deluxe"
    rate_multiplier = 1.10

    def calculate_rate(self, nights):
        """Apply the deluxe premium while preserving the shared billing API."""
        return self.price_per_night * self.rate_multiplier * max(1, int(nights))

    def get_amenities(self):
        """Return deluxe-room amenities."""
        return ("Wi-Fi", "Private bathroom", "Mini-bar", "Lounge access")


class SuiteRoom(Room):
    """Represent a suite with the highest premium rate and amenities."""

    room_type_name = "Suite"
    rate_multiplier = 1.25

    def calculate_rate(self, nights):
        """Apply the suite premium through polymorphic rate calculation."""
        return self.price_per_night * self.rate_multiplier * max(1, int(nights))

    def get_amenities(self):
        """Return suite amenities."""
        return ("Wi-Fi", "Private bathroom", "Mini-bar", "Lounge access", "Living area")
