"""Unit tests for booking rules, billing, validation, and CSV persistence."""

import datetime
import os
import unittest

from hotel import Hotel
from storage import CSVStorage


class HotelSystemTests(unittest.TestCase):
    """Exercise hotel operations using isolated CSV files."""

    def setUp(self):
        """Create a fresh storage directory and hotel for this test."""
        folder_name = "hotel_test_{}_{}".format(os.getpid(), self._testMethodName)
        self.data_directory = os.path.join(os.path.dirname(__file__), folder_name)
        os.makedirs(self.data_directory, exist_ok=True)
        self.hotel = Hotel(CSVStorage(self.data_directory))
        self.guest = self.hotel.register_guest(
            "Taylor Sample", "5550198765", "taylor.sample@example.com"
        )
        self.room = self.hotel.add_room("T01", "Standard", 100)
        self.start = datetime.date.today() + datetime.timedelta(days=30)
        self.end = self.start + datetime.timedelta(days=3)

    def tearDown(self):
        """Remove only this test's known CSV files and directory."""
        for filename in ("guests.csv", "rooms.csv", "bookings.csv"):
            path = os.path.join(self.data_directory, filename)
            if os.path.exists(path):
                os.remove(path)
        if os.path.isdir(self.data_directory):
            os.rmdir(self.data_directory)

    def test_valid_booking_is_created(self):
        """Create and retrieve a valid future booking."""
        booking = self.hotel.create_booking(
            self.guest.guest_id, self.room.room_number, self.start, self.end
        )
        self.assertEqual(booking.booking_id, "B001")
        self.assertEqual(booking.status, "Booked")

    def test_overlapping_active_booking_is_rejected(self):
        """Reject a second booking whose dates intersect an active booking."""
        self.hotel.create_booking(self.guest.guest_id, "T01", self.start, self.end)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", self.start + datetime.timedelta(days=1), self.end
            )

    def test_adjacent_date_booking_is_allowed(self):
        """Allow checkout and a following check-in on the same date."""
        self.hotel.create_booking(self.guest.guest_id, "T01", self.start, self.end)
        next_end = self.end + datetime.timedelta(days=2)
        second = self.hotel.create_booking(self.guest.guest_id, "T01", self.end, next_end)
        self.assertEqual(second.check_in, self.end)

    def test_equal_check_in_and_check_out_is_rejected(self):
        """Reject an empty date range."""
        with self.assertRaisesRegex(ValueError, "after check-in"):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", self.start, self.start
            )

    def test_invalid_date_format_is_rejected(self):
        """Reject a date string that does not use ISO format."""
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", "05/10/2027", self.end
            )
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", "2027-5-10", self.end
            )

    def test_past_check_in_is_rejected(self):
        """Prevent creation of bookings that start in the past."""
        yesterday = datetime.date.today() - datetime.timedelta(days=1)
        with self.assertRaisesRegex(ValueError, "past"):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", yesterday, datetime.date.today()
            )

    def test_cancellation_releases_room_and_allows_rebooking(self):
        """Confirm cancellation stops blocking and permits a replacement booking."""
        booking = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        self.hotel.cancel_booking(booking.booking_id)
        self.assertTrue(self.hotel.is_room_available("T01", (self.start, self.end)))
        replacement = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        self.assertEqual(replacement.booking_id, "B002")

    def test_check_in_without_booking_is_rejected(self):
        """Report a missing booking ID without changing records."""
        with self.assertRaisesRegex(KeyError, "not found"):
            self.hotel.check_in("B999")

    def test_check_out_before_check_in_is_rejected(self):
        """Require a booking to be Checked-In before check-out."""
        booking = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        with self.assertRaisesRegex(ValueError, "Checked-In"):
            self.hotel.check_out(booking.booking_id)
        self.assertEqual(booking.status, "Booked")

    def test_check_out_returns_correct_seven_night_bill(self):
        """Apply the weekly discount before the tax calculation."""
        seven_night_end = self.start + datetime.timedelta(days=7)
        booking = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, seven_night_end
        )
        self.hotel.check_in(booking.booking_id)
        checked_out, bill = self.hotel.check_out(booking.booking_id)
        self.assertEqual(checked_out.status, "Checked-Out")
        self.assertEqual(bill["nights"], 7)
        self.assertEqual(bill["subtotal"], 700.0)
        self.assertEqual(bill["discount"], 35.0)
        self.assertEqual(bill["tax"], 66.5)
        self.assertEqual(bill["total"], 731.5)

    def test_duplicate_room_number_is_rejected(self):
        """Prevent room-number collisions."""
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.hotel.add_room("T01", "Suite", 250)

    def test_missing_guest_is_rejected(self):
        """Prevent bookings linked to unknown guests."""
        with self.assertRaisesRegex(KeyError, "Guest"):
            self.hotel.create_booking("G999", "T01", self.start, self.end)

    def test_invalid_phone_and_email_are_rejected(self):
        """Validate phone and email before creating a guest."""
        from validators import validate_email, validate_phone

        with self.assertRaises(ValueError):
            validate_phone("12345")
        with self.assertRaises(ValueError):
            validate_email("not-an-email")

    def test_negative_price_is_rejected(self):
        """Reject non-positive room rates."""
        with self.assertRaisesRegex(ValueError, "positive"):
            self.hotel.add_room("T02", "Standard", -25)

    def test_records_persist_after_restart(self):
        """Reload persisted guest, room, booking, and date data."""
        booking = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        restarted_hotel = Hotel(CSVStorage(self.data_directory))
        self.assertIn(self.guest.guest_id, restarted_hotel.guests)
        self.assertIn("T01", restarted_hotel.rooms)
        self.assertEqual(
            restarted_hotel.bookings[booking.booking_id].check_in, self.start
        )
        self.assertEqual(
            restarted_hotel.bookings[booking.booking_id].status, "Booked"
        )

    def test_full_booking_lifecycle_and_restart(self):
        """Exercise overlap, cancel, rebook, checkout billing, and reload."""
        first_booking = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        with self.assertRaises(ValueError):
            self.hotel.create_booking(
                self.guest.guest_id, "T01", self.start, self.end
            )
        self.hotel.cancel_booking(first_booking.booking_id)

        replacement = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        self.hotel.check_in(replacement.booking_id)
        checked_out, bill = self.hotel.check_out(replacement.booking_id)
        self.assertEqual(checked_out.status, "Checked-Out")
        self.assertEqual(bill["total"], 330.0)

        restarted_hotel = Hotel(CSVStorage(self.data_directory))
        self.assertEqual(
            restarted_hotel.bookings[replacement.booking_id].status, "Checked-Out"
        )
        self.assertEqual(restarted_hotel.rooms["T01"].status, "Available")

    def test_cancelled_and_checked_out_bookings_do_not_block(self):
        """Verify terminal reservations do not affect availability."""
        cancelled = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        self.hotel.cancel_booking(cancelled.booking_id)
        self.assertTrue(self.hotel.is_room_available("T01", (self.start, self.end)))
        checked_out = self.hotel.create_booking(
            self.guest.guest_id, "T01", self.start, self.end
        )
        self.hotel.check_in(checked_out.booking_id)
        self.hotel.check_out(checked_out.booking_id)
        self.assertTrue(self.hotel.is_room_available("T01", (self.start, self.end)))


if __name__ == "__main__":
    unittest.main()
