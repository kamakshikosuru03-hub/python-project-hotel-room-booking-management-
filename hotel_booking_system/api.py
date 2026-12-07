"""HTTP API routing and JSON serialization for the hotel backend."""

import json
from urllib.parse import parse_qs, urlsplit


def guest_to_dict(guest):
    """Serialize a Guest object."""
    return {
        "guest_id": guest.guest_id,
        "name": guest.name,
        "phone": guest.phone,
        "email": guest.email,
    }


def room_to_dict(room):
    """Serialize a Room object, including amenities and one-night rate."""
    return {
        "room_number": room.room_number,
        "room_type": room.room_type,
        "price_per_night": room.price_per_night,
        "status": room.status,
        "amenities": list(room.get_amenities()),
        "rate_per_night": room.calculate_rate(1),
    }


def booking_to_dict(booking, guest_name=None):
    """Serialize a Booking object with optional guest name."""
    data = {
        "booking_id": booking.booking_id,
        "guest_id": booking.guest_id,
        "room_number": booking.room_number,
        "check_in": booking.check_in.strftime("%Y-%m-%d"),
        "check_out": booking.check_out.strftime("%Y-%m-%d"),
        "status": booking.status,
        "nights": booking.nights(),
    }
    if guest_name is not None:
        data["guest_name"] = guest_name
    return data


class HotelAPI:
    """Route API requests to a shared Hotel instance under a lock."""

    def __init__(self, hotel, lock):
        """Store the hotel and the lock used for every backend call."""
        self.hotel = hotel
        self.lock = lock

    def handle(self, method, target, body=None):
        """Dispatch one API request and return status, payload, and status text."""
        try:
            parsed = urlsplit(target)
            path = parsed.path
            query = parse_qs(parsed.query, keep_blank_values=True)

            known_get_routes = (
                "/api/dashboard", "/api/rooms", "/api/guests",
                "/api/availability", "/api/bookings",
                "/api/reports/occupied", "/api/reports/arrivals",
                "/api/reports/history",
            )
            known_post_routes = (
                "/api/rooms", "/api/guests", "/api/bookings",
            )
            known_pattern = (
                path.startswith("/api/bookings/") and path.endswith("/bill"),
                path.startswith("/api/bookings/") and path.endswith("/cancel"),
                path.startswith("/api/bookings/") and path.endswith("/checkin"),
                path.startswith("/api/bookings/") and path.endswith("/checkout"),
            )
            if path.startswith("/api/"):
                if method == "GET" and path not in known_get_routes and not known_pattern[0]:
                    if not (path.startswith("/api/") and (known_pattern[1] or known_pattern[2] or known_pattern[3])):
                        return 404, self._success_or_error(False, error="Unknown route.")
                if method == "POST" and path not in known_post_routes and not any(known_pattern[1:]):
                    return 404, self._success_or_error(False, error="Unknown route.")
                if method != "GET" and method != "POST":
                    return 405, self._success_or_error(False, error="Method not allowed.")
                if method == "GET" and path not in known_get_routes and not known_pattern[0]:
                    return 405, self._success_or_error(False, error="Method not allowed.")
                if method == "POST" and path not in known_post_routes and not any(known_pattern[1:]):
                    return 405, self._success_or_error(False, error="Method not allowed.")

            if method == "GET" and path == "/api/dashboard":
                return self._dashboard()
            if method == "GET" and path == "/api/rooms":
                return self._rooms()
            if method == "POST" and path == "/api/rooms":
                return self._add_room(body)
            if method == "GET" and path == "/api/guests":
                return self._guests(query)
            if method == "POST" and path == "/api/guests":
                return self._register_guest(body)
            if method == "GET" and path == "/api/availability":
                return self._availability(query)
            if method == "GET" and path == "/api/bookings":
                return self._bookings(query)
            if method == "POST" and path == "/api/bookings":
                return self._create_booking(body)
            if method == "GET" and path.startswith("/api/bookings/") and path.endswith("/bill"):
                booking_id = path[len("/api/bookings/"):-len("/bill")]
                if booking_id:
                    return self._booking_bill(booking_id)
            if method == "POST" and path.startswith("/api/bookings/"):
                action_prefix = "/api/bookings/"
                remainder = path[len(action_prefix):]
                if "/" in remainder:
                    booking_id, action = remainder.split("/", 1)
                    if action == "cancel":
                        return self._cancel_booking(booking_id)
                    if action == "checkin":
                        return self._check_in_booking(booking_id)
                    if action == "checkout":
                        return self._check_out_booking(booking_id)
            if method == "GET" and path == "/api/reports/occupied":
                return self._occupied_report()
            if method == "GET" and path == "/api/reports/arrivals":
                return self._arrivals_report()
            if method == "GET" and path == "/api/reports/history":
                return self._history_report(query)

            if path.startswith("/api/"):
                return 404, self._success_or_error(False, error="Unknown route.")
            return 404, self._success_or_error(False, error="Unknown route.")
        except json.JSONDecodeError:
            return 400, self._success_or_error(False, error="Invalid JSON body.")
        except (ValueError, TypeError) as error:
            return 400, self._success_or_error(False, error=str(error))
        except KeyError as error:
            message = error.args[0] if error.args else "Record was not found."
            return 404, self._success_or_error(False, error=str(message))
        except Exception as error:
            print("Unexpected API error: {}".format(error))
            return 500, self._success_or_error(False, error="An unexpected server error occurred.")

    @staticmethod
    def _required(body, fields):
        """Require fields and raise a 400-style ValueError for missing values."""
        if not isinstance(body, dict):
            raise ValueError("Request body must be a JSON object.")
        missing = [field for field in fields if field not in body or body[field] is None or str(body[field]).strip() == ""]
        if missing:
            raise ValueError("Missing required fields: {}".format(", ".join(missing)))

    @staticmethod
    def _success_or_error(success, message="", data=None, error=""):
        """Build the common success or error response."""
        if success:
            payload = {"ok": True, "message": message}
            payload["data"] = data
            return payload
        return {"ok": False, "error": error}

    def _dashboard(self):
        with self.lock:
            rooms = self.hotel.list_rooms()
            guests = self.hotel.guests
            bookings = self.hotel.list_bookings()
            arrivals = self.hotel.upcoming_arrivals()
            active_statuses = ("Booked", "Checked-In")
            data = {
                "total_rooms": len(rooms),
                "available_rooms": sum(room.status == "Available" for room in rooms),
                "occupied_rooms": sum(room.status == "Occupied" for room in rooms),
                "total_guests": len(guests),
                "active_bookings": sum(booking.status in active_statuses for booking in bookings),
                "upcoming_arrivals_count": len(arrivals),
            }
            return 200, self._success_or_error(True, "Dashboard loaded.", data)

    def _rooms(self):
        with self.lock:
            data = [room_to_dict(room) for room in self.hotel.list_rooms()]
            return 200, self._success_or_error(True, "Rooms loaded.", data)

    def _add_room(self, body):
        self._required(body, ("room_number", "room_type", "price_per_night"))
        with self.lock:
            room = self.hotel.add_room(body["room_number"], body["room_type"], body["price_per_night"])
            data = room_to_dict(room)
            return 201, self._success_or_error(True, "Room added.", data)

    def _guests(self, query):
        search = query.get("q", [""])[0].strip()
        with self.lock:
            guests = self.hotel.search_guests(search) if search else list(self.hotel.guests.values())
            guests.sort(key=lambda guest: guest.guest_id)
            data = [guest_to_dict(guest) for guest in guests]
            return 200, self._success_or_error(True, "Guests loaded.", data)

    def _register_guest(self, body):
        self._required(body, ("name", "phone", "email"))
        with self.lock:
            guest = self.hotel.register_guest(body["name"], body["phone"], body["email"])
            data = guest_to_dict(guest)
            return 201, self._success_or_error(True, "Guest registered.", data)

    def _availability(self, query):
        check_in = query.get("check_in", [""])[0].strip()
        check_out = query.get("check_out", [""])[0].strip()
        if not check_in or not check_out:
            raise ValueError("Missing required fields: check_in, check_out")
        with self.lock:
            rooms = self.hotel.available_rooms((check_in, check_out))
            data = [room_to_dict(room) for room in rooms]
            return 200, self._success_or_error(True, "Availability checked.", data)

    def _bookings(self, query):
        status = query.get("status", [""])[0].strip()
        guest_id = query.get("guest_id", [""])[0].strip()
        with self.lock:
            bookings = self.hotel.list_bookings()
            guests = self.hotel.guests
            data = []
            for booking in bookings:
                if status and booking.status != status:
                    continue
                if guest_id and booking.guest_id != guest_id:
                    continue
                guest_name = guests[booking.guest_id].name if booking.guest_id in guests else ""
                data.append(booking_to_dict(booking, guest_name))
            return 200, self._success_or_error(True, "Bookings loaded.", data)

    def _create_booking(self, body):
        self._required(body, ("guest_id", "room_number", "check_in", "check_out"))
        with self.lock:
            booking = self.hotel.create_booking(
                body["guest_id"], body["room_number"], body["check_in"], body["check_out"]
            )
            guest_name = self.hotel.guests[booking.guest_id].name
            data = booking_to_dict(booking, guest_name)
            return 201, self._success_or_error(True, "Booking created.", data)

    def _cancel_booking(self, booking_id):
        with self.lock:
            booking = self.hotel.cancel_booking(booking_id)
            guest_name = self.hotel.guests[booking.guest_id].name
            data = booking_to_dict(booking, guest_name)
            return 200, self._success_or_error(True, "Booking cancelled.", data)

    def _check_in_booking(self, booking_id):
        with self.lock:
            booking = self.hotel.check_in(booking_id)
            guest_name = self.hotel.guests[booking.guest_id].name
            data = booking_to_dict(booking, guest_name)
            return 200, self._success_or_error(True, "Guest checked in.", data)

    def _check_out_booking(self, booking_id):
        with self.lock:
            booking, bill = self.hotel.check_out(booking_id)
            guest_name = self.hotel.guests[booking.guest_id].name
            data = {
                "booking": booking_to_dict(booking, guest_name),
                "bill": bill,
            }
            return 200, self._success_or_error(True, "Guest checked out.", data)

    def _booking_bill(self, booking_id):
        with self.lock:
            bill = self.hotel.calculate_bill(booking_id)
            booking = self.hotel.bookings[booking_id]
            guest_name = self.hotel.guests[booking.guest_id].name
            data = {
                "booking": booking_to_dict(booking, guest_name),
                "bill": bill,
            }
            return 200, self._success_or_error(True, "Bill calculated.", data)

    def _occupied_report(self):
        with self.lock:
            data = [room_to_dict(room) for room in self.hotel.occupied_rooms()]
            return 200, self._success_or_error(True, "Occupied rooms loaded.", data)

    def _arrivals_report(self):
        with self.lock:
            guests = self.hotel.guests
            data = []
            for booking in self.hotel.upcoming_arrivals():
                guest_name = guests[booking.guest_id].name if booking.guest_id in guests else ""
                data.append(booking_to_dict(booking, guest_name))
            return 200, self._success_or_error(True, "Upcoming arrivals loaded.", data)

    def _history_report(self, query):
        guest_id = query.get("guest_id", [""])[0].strip() or None
        with self.lock:
            bookings = self.hotel.booking_history(guest_id)
            guests = self.hotel.guests
            data = []
            for booking in bookings:
                guest_name = guests[booking.guest_id].name if booking.guest_id in guests else ""
                data.append(booking_to_dict(booking, guest_name))
            return 200, self._success_or_error(True, "Booking history loaded.", data)
