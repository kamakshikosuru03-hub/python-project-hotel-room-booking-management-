"""Booking model, date behavior, and CSV conversion helpers."""

import datetime


class Booking:
    """Represent one room reservation and its lifecycle status."""

    VALID_STATUSES = ("Booked", "Checked-In", "Checked-Out", "Cancelled")

    def __init__(self, booking_id, guest_id, room_number, check_in, check_out, status="Booked"):
        """Initialize a booking and verify its dates and status."""
        self.booking_id = booking_id
        self.guest_id = guest_id
        self.room_number = room_number
        start = self._parse_date(check_in)
        end = self._parse_date(check_out)
        if end <= start:
            raise ValueError("Check-out date must be after check-in date.")
        self._check_in = start
        self._check_out = end
        self.status = status

    @staticmethod
    def _parse_date(value):
        """Convert an ISO date string or date object into a date."""
        if isinstance(value, datetime.datetime):
            return value.date()
        if isinstance(value, datetime.date):
            return value
        try:
            cleaned_value = str(value).strip()
            parsed_date = datetime.datetime.strptime(cleaned_value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            raise ValueError("Booking dates must use YYYY-MM-DD format.")
        if parsed_date.strftime("%Y-%m-%d") != cleaned_value:
            raise ValueError("Booking dates must use YYYY-MM-DD format.")
        return parsed_date

    @property
    def booking_id(self):
        """Return the booking ID."""
        return self._booking_id

    @booking_id.setter
    def booking_id(self, value):
        """Set a non-empty booking ID."""
        cleaned_value = str(value).strip()
        if not cleaned_value:
            raise ValueError("Booking ID cannot be empty.")
        self._booking_id = cleaned_value

    @property
    def guest_id(self):
        """Return the linked guest ID."""
        return self._guest_id

    @guest_id.setter
    def guest_id(self, value):
        """Set a non-empty guest ID."""
        cleaned_value = str(value).strip()
        if not cleaned_value:
            raise ValueError("Guest ID cannot be empty.")
        self._guest_id = cleaned_value

    @property
    def room_number(self):
        """Return the linked room number."""
        return self._room_number

    @room_number.setter
    def room_number(self, value):
        """Set a non-empty room number."""
        cleaned_value = str(value).strip()
        if not cleaned_value:
            raise ValueError("Room number cannot be empty.")
        self._room_number = cleaned_value

    @property
    def check_in(self):
        """Return the check-in date."""
        return self._check_in

    @check_in.setter
    def check_in(self, value):
        """Set check-in without making the date range invalid."""
        parsed_date = self._parse_date(value)
        if hasattr(self, "_check_out") and parsed_date >= self._check_out:
            raise ValueError("Check-in date must be before check-out date.")
        self._check_in = parsed_date

    @property
    def check_out(self):
        """Return the check-out date."""
        return self._check_out

    @check_out.setter
    def check_out(self, value):
        """Set check-out without making the date range invalid."""
        parsed_date = self._parse_date(value)
        if hasattr(self, "_check_in") and parsed_date <= self._check_in:
            raise ValueError("Check-out date must be after check-in date.")
        self._check_out = parsed_date

    @property
    def status(self):
        """Return the booking lifecycle status."""
        return self._status

    @status.setter
    def status(self, value):
        """Set a supported booking lifecycle status."""
        cleaned_value = str(value).strip()
        if cleaned_value not in self.VALID_STATUSES:
            raise ValueError("Booking status is not supported.")
        self._status = cleaned_value

    def nights(self):
        """Return the number of nights between check-in and check-out."""
        return (self.check_out - self.check_in).days

    def overlaps(self, start, end):
        """Return whether this booking overlaps a half-open date range."""
        range_start = self._parse_date(start)
        range_end = self._parse_date(end)
        if range_end <= range_start:
            raise ValueError("Range end must be after range start.")
        return range_start < self.check_out and range_end > self.check_in

    def is_active(self):
        """Return whether this booking blocks room availability."""
        return self.status in ("Booked", "Checked-In")

    def to_row(self):
        """Return this booking as a CSV-compatible dictionary."""
        return {
            "booking_id": self.booking_id,
            "guest_id": self.guest_id,
            "room_number": self.room_number,
            "check_in": self.check_in.strftime("%Y-%m-%d"),
            "check_out": self.check_out.strftime("%Y-%m-%d"),
            "status": self.status,
        }

    @classmethod
    def from_row(cls, row):
        """Build a booking from a CSV dictionary row."""
        return cls(
            row["booking_id"],
            row["guest_id"],
            row["room_number"],
            row["check_in"],
            row["check_out"],
            row["status"],
        )

    def __str__(self):
        """Return a readable booking summary."""
        return "{} | Guest {} | Room {} | {} to {} | {}".format(
            self.booking_id,
            self.guest_id,
            self.room_number,
            self.check_in.strftime("%Y-%m-%d"),
            self.check_out.strftime("%Y-%m-%d"),
            self.status,
        )
