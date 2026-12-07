"""Tests for pure GUI helpers that do not require a Tk window."""

import datetime
import unittest

from gui.widgets import (
    format_guest_label,
    format_room_label,
    parse_guest_label,
    parse_iso_date,
)


class GuiHelperTests(unittest.TestCase):
    """Verify GUI date and selector-label formatting helpers."""

    def test_parse_iso_date(self):
        """Parse a valid, zero-padded ISO date."""
        self.assertEqual(parse_iso_date("2027-02-08"), datetime.date(2027, 2, 8))

    def test_parse_iso_date_rejects_noncanonical_formats(self):
        """Reject alternate separators and unpadded date components."""
        for value in ("02/08/2027", "2027-2-08", "2027-02-30", ""):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_iso_date(value)

    def test_format_guest_label(self):
        """Format a guest selector value with ID and name."""
        self.assertEqual(format_guest_label("G001", "Avery Stone"), "G001 - Avery Stone")

    def test_format_room_label(self):
        """Format a room selector value with number and type."""
        self.assertEqual(format_room_label("101", "Standard"), "101 - Standard")

    def test_parse_guest_label(self):
        """Extract a guest ID while retaining names that contain separators."""
        self.assertEqual(parse_guest_label("G001 - Avery Stone"), "G001")
        self.assertEqual(parse_guest_label("G002 - Jordan - Lane"), "G002")

    def test_parse_guest_label_rejects_malformed_values(self):
        """Reject empty or malformed guest selector values."""
        for value in ("", "G001", " - Avery Stone", "G001 - "):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_guest_label(value)


if __name__ == "__main__":
    unittest.main()
