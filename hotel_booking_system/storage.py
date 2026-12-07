"""CSV persistence for hotel guests, rooms, and bookings."""

import csv
import os

from models.booking import Booking
from models.guest import Guest
from models.room import Room


class CSVStorage:
    """Read and write hotel records using three CSV files."""

    GUEST_FIELDS = ("guest_id", "name", "phone", "email")
    ROOM_FIELDS = ("room_number", "room_type", "price_per_night", "status")
    BOOKING_FIELDS = (
        "booking_id", "guest_id", "room_number", "check_in", "check_out", "status"
    )

    def __init__(self, data_directory):
        """Store the data directory and create it if necessary."""
        self._data_directory = os.path.abspath(data_directory)
        os.makedirs(self._data_directory, exist_ok=True)

    def _file_path(self, filename):
        """Build an absolute path for one CSV file."""
        return os.path.join(self._data_directory, filename)

    def _load_records(self, filename, fields, record_class):
        """Load valid rows and warn about rows that cannot be parsed."""
        path = self._file_path(filename)
        records = []
        if not os.path.exists(path):
            self._write_records(filename, fields, ())
            return records
        try:
            with open(path, "r", newline="", encoding="utf-8") as csv_file:
                reader = csv.DictReader(csv_file)
                if reader.fieldnames is None or not set(fields).issubset(reader.fieldnames):
                    print("WARNING: {} has missing or invalid headers; no rows loaded.".format(filename))
                    return records
                for line_number, row in enumerate(reader, start=2):
                    try:
                        records.append(record_class.from_row(row))
                    except (KeyError, TypeError, ValueError) as error:
                        print(
                            "WARNING: Skipping corrupt row {} in {}: {}".format(
                                line_number, filename, error
                            )
                        )
        except FileNotFoundError:
            self._write_records(filename, fields, ())
        except csv.Error as error:
            print("WARNING: Could not parse {}: {}".format(filename, error))
        return records

    def _write_records(self, filename, fields, records):
        """Write record rows and the required header to a CSV file."""
        path = self._file_path(filename)
        with open(path, "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fields)
            writer.writeheader()
            for record in records:
                writer.writerow(record.to_row())

    def load_guests(self):
        """Load guest records from guests.csv."""
        return self._load_records("guests.csv", self.GUEST_FIELDS, Guest)

    def load_rooms(self):
        """Load room records from rooms.csv."""
        return self._load_records("rooms.csv", self.ROOM_FIELDS, Room)

    def load_bookings(self):
        """Load booking records from bookings.csv."""
        return self._load_records("bookings.csv", self.BOOKING_FIELDS, Booking)

    def save_guests(self, guests):
        """Save guest records to guests.csv."""
        self._write_records("guests.csv", self.GUEST_FIELDS, guests)

    def save_rooms(self, rooms):
        """Save room records to rooms.csv."""
        self._write_records("rooms.csv", self.ROOM_FIELDS, rooms)

    def save_bookings(self, bookings):
        """Save booking records to bookings.csv."""
        self._write_records("bookings.csv", self.BOOKING_FIELDS, bookings)
