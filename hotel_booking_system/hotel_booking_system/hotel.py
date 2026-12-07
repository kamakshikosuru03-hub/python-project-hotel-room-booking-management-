"""Hotel domain logic for guests, rooms, reservations, billing, and reports."""

import datetime

from models.booking import Booking
from models.guest import Guest
from models.room import DeluxeRoom, Room, StandardRoom, SuiteRoom


class Hotel:
    """Own and manage all in-memory hotel records and their persistence."""

    def __init__(self, storage):
        """Load records through the supplied storage object."""
        self._storage = storage
        self._guests = {}
        self._rooms = {}
        self._bookings = {}
        self._load_records()

    @property
    def guests(self):
        """Return a copy of the guest lookup dictionary."""
        return dict(self._guests)

    @property
    def rooms(self):
        """Return a copy of the room lookup dictionary."""
        return dict(self._rooms)

    @property
    def bookings(self):
        """Return a copy of the booking lookup dictionary."""
        return dict(self._bookings)

    def _load_records(self):
        """Load valid CSV records into ID-keyed dictionaries."""
        for guest in self._storage.load_guests():
            if guest.guest_id in self._guests:
                print("WARNING: Skipping duplicate guest ID {}.".format(guest.guest_id))
                continue
            self._guests[guest.guest_id] = guest
        for room in self._storage.load_rooms():
            if room.room_number in self._rooms:
                print("WARNING: Skipping duplicate room number {}.".format(room.room_number))
                continue
            self._rooms[room.room_number] = room
        for booking in self._storage.load_bookings():
            if booking.booking_id in self._bookings:
                print("WARNING: Skipping duplicate booking ID {}.".format(booking.booking_id))
                continue
            if booking.guest_id not in self._guests or booking.room_number not in self._rooms:
                print(
                    "WARNING: Skipping booking {} with a missing guest or room.".format(
                        booking.booking_id
                    )
                )
                continue
            self._bookings[booking.booking_id] = booking

    def _save_records(self):
        """Persist the complete current state to CSV files."""
        self._storage.save_guests(self._guests.values())
        self._storage.save_rooms(self._rooms.values())
        self._storage.save_bookings(self._bookings.values())

    @staticmethod
    def _next_id(prefix, records):
        """Return the next sequential ID for a record dictionary."""
        highest_number = 0
        for record_id in records:
            suffix = record_id[1:]
            if record_id.startswith(prefix) and suffix.isdigit():
                highest_number = max(highest_number, int(suffix))
        return "{}{:03d}".format(prefix, highest_number + 1)

    @staticmethod
    def _as_date(value):
        """Convert a date or ISO-formatted date string into a date object."""
        if isinstance(value, datetime.datetime):
            return value.date()
        if isinstance(value, datetime.date):
            return value
        try:
            cleaned_value = str(value).strip()
            parsed_date = datetime.datetime.strptime(cleaned_value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            raise ValueError("Dates must use YYYY-MM-DD format.")
        if parsed_date.strftime("%Y-%m-%d") != cleaned_value:
            raise ValueError("Dates must use YYYY-MM-DD format.")
        return parsed_date

    def add_room(self, room_number, room_type, price_per_night):
        """Create and persist a uniquely numbered room."""
        room_number = str(room_number).strip()
        if not room_number:
            raise ValueError("Room number cannot be empty.")
        used_room_numbers = set(self._rooms)
        if room_number in used_room_numbers:
            raise ValueError("Room number {} already exists.".format(room_number))
        room_classes = {
            "standard": StandardRoom,
            "deluxe": DeluxeRoom,
            "suite": SuiteRoom,
        }
        room_class = room_classes.get(str(room_type).strip().lower())
        if room_class is None:
            raise ValueError("Room type must be Standard, Deluxe, or Suite.")
        room = room_class(room_number, price_per_night)
        self._rooms[room_number] = room
        try:
            self._save_records()
        except (OSError, ValueError):
            del self._rooms[room_number]
            raise
        return room

    def list_rooms(self):
        """Return rooms sorted by room number."""
        return [self._rooms[number] for number in sorted(self._rooms)]

    def register_guest(self, name, phone, email):
        """Create a guest with the next available guest ID."""
        guest_id = self._next_id("G", self._guests)
        guest = Guest(guest_id, name, phone, email)
        self._guests[guest_id] = guest
        try:
            self._save_records()
        except (OSError, ValueError):
            del self._guests[guest_id]
            raise
        return guest

    def search_guests(self, query):
        """Find guests by exact ID or partial name or phone."""
        search_text = str(query).strip().lower()
        return [
            guest for guest in self._guests.values()
            if search_text == guest.guest_id.lower()
            or search_text in guest.name.lower()
            or search_text in guest.phone
        ]

    def _validate_date_range(self, date_range):
        """Return normalized dates after checking their order."""
        if not isinstance(date_range, tuple) or len(date_range) != 2:
            raise ValueError("Provide a (check-in, check-out) date tuple.")
        start, end = self._as_date(date_range[0]), self._as_date(date_range[1])
        if end <= start:
            raise ValueError("Check-out date must be after check-in date.")
        return start, end

    def _room_has_active_overlap(self, room_number, start, end):
        """Check whether an active booking overlaps the date range."""
        return any(
            booking.room_number == room_number
            and booking.is_active()
            and booking.overlaps(start, end)
            for booking in self._bookings.values()
        )

    def available_rooms(self, date_range):
        """Return rooms not blocked by active bookings for a date range."""
        start, end = self._validate_date_range(date_range)
        return [
            room for room_number, room in self._rooms.items()
            if not self._room_has_active_overlap(room_number, start, end)
        ]

    def is_room_available(self, room_number, date_range):
        """Return whether one existing room is available for a date range."""
        if room_number not in self._rooms:
            raise KeyError("Room {} was not found.".format(room_number))
        start, end = self._validate_date_range(date_range)
        return not self._room_has_active_overlap(room_number, start, end)

    def create_booking(self, guest_id, room_number, check_in, check_out):
        """Create a booking after validating guest, room, and dates."""
        if guest_id not in self._guests:
            raise KeyError("Guest {} was not found.".format(guest_id))
        if room_number not in self._rooms:
            raise KeyError("Room {} was not found.".format(room_number))
        start, end = self._validate_date_range((check_in, check_out))
        if start < datetime.date.today():
            raise ValueError("New bookings cannot have a past check-in date.")
        if self._room_has_active_overlap(room_number, start, end):
            raise ValueError("Room {} already has an overlapping active booking.".format(room_number))
        booking_id = self._next_id("B", self._bookings)
        booking = Booking(booking_id, guest_id, room_number, start, end)
        self._bookings[booking_id] = booking
        try:
            self._save_records()
        except (OSError, ValueError):
            del self._bookings[booking_id]
            raise
        return booking

    def cancel_booking(self, booking_id):
        """Cancel a booking that has not been checked in or out."""
        booking = self._get_booking(booking_id)
        if booking.status != "Booked":
            raise ValueError("Only a Booked reservation can be cancelled.")
        previous_status = booking.status
        booking.status = "Cancelled"
        try:
            self._save_records()
        except (OSError, ValueError):
            booking.status = previous_status
            raise
        return booking

    def _get_booking(self, booking_id):
        """Return a booking or raise a clear missing-record error."""
        try:
            return self._bookings[booking_id]
        except KeyError:
            raise KeyError("Booking {} was not found.".format(booking_id))

    def list_bookings(self):
        """Return bookings sorted by booking ID."""
        return [self._bookings[key] for key in sorted(self._bookings)]

    def check_in(self, booking_id):
        """Check in a guest whose booking is currently Booked."""
        booking = self._get_booking(booking_id)
        if booking.status != "Booked":
            raise ValueError("Only a Booked reservation can be checked in.")
        room = self._rooms[booking.room_number]
        previous_status = booking.status
        previous_room_status = room.status
        booking.status = "Checked-In"
        room.status = "Occupied"
        try:
            self._save_records()
        except (OSError, ValueError):
            booking.status = previous_status
            room.status = previous_room_status
            raise
        return booking

    def check_out(self, booking_id):
        """Check out an in-house guest and return the final bill."""
        booking = self._get_booking(booking_id)
        if booking.status != "Checked-In":
            raise ValueError("Only a Checked-In reservation can be checked out.")
        bill = self.calculate_bill(booking_id)
        room = self._rooms[booking.room_number]
        previous_status = booking.status
        previous_room_status = room.status
        booking.status = "Checked-Out"
        room.status = "Available"
        try:
            self._save_records()
        except (OSError, ValueError):
            booking.status = previous_status
            room.status = previous_room_status
            raise
        return booking, bill

    def calculate_bill(self, booking_id):
        """Calculate nights, discount, tax, and total for a booking."""
        booking = self._get_booking(booking_id)
        room = self._rooms[booking.room_number]
        nights = max(1, booking.nights())
        subtotal = room.calculate_rate(nights)
        discount = subtotal * 0.05 if nights >= 7 else 0.0
        taxable_amount = subtotal - discount
        tax = taxable_amount * 0.10
        return {
            "nights": nights,
            "rate": room.calculate_rate(1),
            "subtotal": round(subtotal, 2),
            "discount": round(discount, 2),
            "tax": round(tax, 2),
            "total": round(taxable_amount + tax, 2),
        }

    def occupied_rooms(self):
        """Return rooms currently marked occupied."""
        return [room for room in self.list_rooms() if room.status == "Occupied"]

    def upcoming_arrivals(self):
        """Return future Booked reservations in check-in order."""
        today = datetime.date.today()
        upcoming = [
            booking for booking in self._bookings.values()
            if booking.status == "Booked" and booking.check_in >= today
        ]
        return sorted(upcoming, key=lambda booking: (booking.check_in, booking.booking_id))

    def booking_history(self, guest_id=None):
        """Return all booking history or the history for one guest."""
        if guest_id is not None and guest_id not in self._guests:
            raise KeyError("Guest {} was not found.".format(guest_id))
        bookings = [
            booking for booking in self._bookings.values()
            if guest_id is None or booking.guest_id == guest_id
        ]
        return sorted(bookings, key=lambda booking: (booking.check_in, booking.booking_id))
