"""Integration tests for the local hotel JSON web API."""

import datetime
import json
import os
import shutil
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from hotel import Hotel
from storage import CSVStorage
from web_server import create_handler
from http.server import ThreadingHTTPServer


class HotelAPITests(unittest.TestCase):
    """Start an isolated API server using temporary CSV data."""

    @classmethod
    def setUpClass(cls):
        cls.temp_directory = tempfile.mkdtemp(prefix="hotel_api_test_")
        cls.project_directory = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.sample_directory = os.path.join(cls.project_directory, "data")
        for filename in ("guests.csv", "rooms.csv", "bookings.csv"):
            shutil.copy2(
                os.path.join(cls.sample_directory, filename),
                os.path.join(cls.temp_directory, filename),
            )
        cls.hotel = Hotel(CSVStorage(cls.temp_directory))
        cls.lock = threading.Lock()
        cls.frontend_directory = os.path.join(cls.project_directory, "frontend")
        handler = create_handler(cls.hotel, cls.lock, cls.frontend_directory)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            cls.port = probe.getsockname()[1]
        cls.server = ThreadingHTTPServer(("127.0.0.1", cls.port), handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:{}".format(cls.port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        shutil.rmtree(cls.temp_directory)

    def request_json(self, path, method="GET", body=None):
        """Send a request and return status plus decoded JSON."""
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.base_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read().decode("utf-8"))

    def test_rooms_and_guest_validation(self):
        status, payload = self.request_json("/api/rooms")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertGreater(len(payload["data"]), 0)

        status, payload = self.request_json(
            "/api/guests", "POST",
            {"name": "API Guest", "phone": "12345", "email": "api@example.com"},
        )
        self.assertEqual(status, 400)
        self.assertFalse(payload["ok"])

        status, payload = self.request_json(
            "/api/guests", "POST",
            {"name": "API Guest", "phone": "5550001234", "email": "api@example.com"},
        )
        self.assertEqual(status, 201)
        self.assertEqual(payload["data"]["name"], "API Guest")

    def test_booking_overlap_adjacent_cancel_rebook_and_checkin_rules(self):
        status, guest_payload = self.request_json(
            "/api/guests", "POST",
            {"name": "Booking Guest", "phone": "5550009876", "email": "booking@example.com"},
        )
        self.assertEqual(status, 201)
        guest_id = guest_payload["data"]["guest_id"]
        start = datetime.date.today() + datetime.timedelta(days=60)
        end = start + datetime.timedelta(days=3)

        status, created = self.request_json(
            "/api/bookings", "POST",
            {
                "guest_id": guest_id,
                "room_number": "101",
                "check_in": start.strftime("%Y-%m-%d"),
                "check_out": end.strftime("%Y-%m-%d"),
            },
        )
        self.assertEqual(status, 201)
        booking_id = created["data"]["booking_id"]

        status, overlapping = self.request_json(
            "/api/bookings", "POST",
            {
                "guest_id": guest_id,
                "room_number": "101",
                "check_in": (start + datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
                "check_out": (end + datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("overlapping", overlapping["error"])

        status, adjacent = self.request_json(
            "/api/bookings", "POST",
            {
                "guest_id": guest_id,
                "room_number": "101",
                "check_in": end.strftime("%Y-%m-%d"),
                "check_out": (end + datetime.timedelta(days=2)).strftime("%Y-%m-%d"),
            },
        )
        self.assertEqual(status, 201)

        status, cancelled = self.request_json(
            "/api/bookings/{}/cancel".format(booking_id), "POST", {}
        )
        self.assertEqual(status, 200)
        self.assertEqual(cancelled["data"]["status"], "Cancelled")

        status, rebooked = self.request_json(
            "/api/bookings", "POST",
            {
                "guest_id": guest_id,
                "room_number": "101",
                "check_in": start.strftime("%Y-%m-%d"),
                "check_out": end.strftime("%Y-%m-%d"),
            },
        )
        self.assertEqual(status, 201)
        replacement_id = rebooked["data"]["booking_id"]

        status, rejected = self.request_json(
            "/api/bookings/{}/checkin".format(booking_id), "POST", {}
        )
        self.assertEqual(status, 400)
        self.assertIn("Only a Booked", rejected["error"])

    def test_checkout_bill_unknown_and_persistence(self):
        status, guest_payload = self.request_json(
            "/api/guests", "POST",
            {"name": "Bill Guest", "phone": "5550004321", "email": "bill@example.com"},
        )
        guest_id = guest_payload["data"]["guest_id"]
        start = datetime.date.today() + datetime.timedelta(days=90)
        end = start + datetime.timedelta(days=7)
        status, created = self.request_json(
            "/api/bookings", "POST",
            {
                "guest_id": guest_id,
                "room_number": "202",
                "check_in": start.strftime("%Y-%m-%d"),
                "check_out": end.strftime("%Y-%m-%d"),
            },
        )
        self.assertEqual(status, 201)
        booking_id = created["data"]["booking_id"]
        status, checked_in = self.request_json(
            "/api/bookings/{}/checkin".format(booking_id), "POST", {}
        )
        self.assertEqual(status, 200)
        status, checked_out = self.request_json(
            "/api/bookings/{}/checkout".format(booking_id), "POST", {}
        )
        self.assertEqual(status, 200)
        bill = checked_out["data"]["bill"]
        self.assertEqual(bill["nights"], 7)
        self.assertEqual(bill["discount"], round(bill["subtotal"] * 0.05, 2))
        self.assertEqual(
            bill["total"],
            round((bill["subtotal"] - bill["subtotal"] * 0.05) * 1.10, 2),
        )

        status, unknown = self.request_json("/api/bookings/B999/bill")
        self.assertEqual(status, 404)
        self.assertFalse(unknown["ok"])

        status, response = self.request_json("/..%2Fapi%2Frooms")
        self.assertIn(status, (404, 400))

        guests_path = os.path.join(self.temp_directory, "guests.csv")
        bookings_path = os.path.join(self.temp_directory, "bookings.csv")
        with open(guests_path, "r", encoding="utf-8") as guest_file:
            self.assertIn("Bill Guest", guest_file.read())
        with open(bookings_path, "r", encoding="utf-8") as booking_file:
            self.assertIn(booking_id, booking_file.read())


if __name__ == "__main__":
    unittest.main()
