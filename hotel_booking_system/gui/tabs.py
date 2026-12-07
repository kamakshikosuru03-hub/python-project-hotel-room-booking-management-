"""Notebook tab frames for hotel operations and reports."""

import tkinter as tk
from tkinter import messagebox, ttk

from gui.widgets import (
    CURRENCY_SYMBOL,
    BillDialog,
    DateEntry,
    ScrollableTable,
    format_guest_label,
    format_room_label,
    show_error,
)


def _bind_enter(widget, command):
    """Bind Enter to a form's primary command."""
    def submit_on_enter(event):
        if event.keysym == "Return":
            command()
            return "break"
        return None

    widget.bind("<Return>", submit_on_enter)


def _money(amount):
    """Format a price with the shared currency symbol."""
    return "{}{:.2f}".format(CURRENCY_SYMBOL, amount)


def _date_text(value):
    """Format a date-like value as an ISO date."""
    return value.strftime("%Y-%m-%d")


class HotelTab(ttk.Frame):
    """Shared error handling and status callbacks for hotel tabs."""

    def __init__(self, master, hotel, on_change):
        """Store backend and application refresh callback."""
        super().__init__(master, padding=14)
        self.hotel = hotel
        self.on_change = on_change

    def success(self, message):
        """Refresh all tabs and publish an operation success."""
        self.on_change(message, False)

    def failure(self, error):
        """Show a readable error in a dialog and the application status bar."""
        if isinstance(error, KeyError) and error.args:
            message = str(error.args[0])
        else:
            message = str(error)
        self.on_change(message, True)
        show_error(self.winfo_toplevel(), message)

    def invalid(self, message):
        """Report a GUI validation error consistently."""
        self.on_change(message, True)
        show_error(self.winfo_toplevel(), message)

    @staticmethod
    def require_fields(*values):
        """Raise a clear validation error when any required value is blank."""
        if any(not str(value).strip() for value in values):
            raise ValueError("Please complete all required fields.")


class DashboardTab(HotelTab):
    """Show high-level hotel occupancy and booking counts."""

    def __init__(self, master, hotel, on_change):
        """Create summary cards and a manual refresh button."""
        super().__init__(master, hotel, on_change)
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="Hotel Overview", style="Section.TLabel").pack(side="left")
        ttk.Button(
            header,
            text="Refresh",
            command=lambda: self.on_change("SUCCESS: Dashboard refreshed.", False),
        ).pack(side="right")

        self.card_values = {}
        card_specs = (
            ("rooms", "Total Rooms"),
            ("occupied", "Occupied Rooms"),
            ("available", "Available Rooms"),
            ("guests", "Total Guests"),
            ("active", "Active Bookings"),
            ("arrivals", "Upcoming Arrivals"),
        )
        cards = ttk.Frame(self)
        cards.pack(fill="x", anchor="n")
        for index, (key, title) in enumerate(card_specs):
            card = ttk.Frame(cards, style="Card.TFrame", padding=(16, 14))
            card.grid(
                row=index // 3,
                column=index % 3,
                sticky="nsew",
                padx=6,
                pady=6,
            )
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
            value = tk.StringVar(value="0")
            ttk.Label(card, textvariable=value, style="CardValue.TLabel").pack(
                anchor="w", pady=(8, 0)
            )
            self.card_values[key] = value
            cards.columnconfigure(index % 3, weight=1)
        self.rowconfigure(0, weight=1)

    def refresh(self):
        """Recompute all dashboard totals from the Hotel API."""
        rooms = self.hotel.rooms
        occupied = self.hotel.occupied_rooms()
        guests = self.hotel.guests
        bookings = self.hotel.bookings
        arrivals = self.hotel.upcoming_arrivals()
        active_bookings = sum(1 for booking in bookings.values() if booking.is_active())
        self.card_values["rooms"].set(str(len(rooms)))
        self.card_values["occupied"].set(str(len(occupied)))
        self.card_values["available"].set(str(len(rooms) - len(occupied)))
        self.card_values["guests"].set(str(len(guests)))
        self.card_values["active"].set(str(active_bookings))
        self.card_values["arrivals"].set(str(len(arrivals)))


class RoomsTab(HotelTab):
    """List rooms and provide the add-room form."""

    def __init__(self, master, hotel, on_change):
        """Build room table and room creation controls."""
        super().__init__(master, hotel, on_change)
        ttk.Label(self, text="Rooms", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self.table = ScrollableTable(
            self,
            ("number", "type", "price", "status", "amenities"),
            ("Room", "Type", "Price / Night", "Status", "Amenities"),
            widths={"number": 90, "type": 110, "price": 130, "status": 110, "amenities": 400},
            height=13,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 12))

        form = ttk.LabelFrame(self, text="Add Room", padding=10)
        form.pack(fill="x")
        self.number_entry = ttk.Entry(form, width=14)
        self.type_combo = ttk.Combobox(
            form,
            values=("Standard", "Deluxe", "Suite"),
            state="readonly",
            width=14,
        )
        self.price_entry = ttk.Entry(form, width=16)
        self.type_combo.set("Standard")
        self._add_labeled_field(form, "Room number", self.number_entry, 0)
        self._add_labeled_field(form, "Room type", self.type_combo, 1)
        self._add_labeled_field(form, "Price / night", self.price_entry, 2)
        add_button = ttk.Button(form, text="Add Room", command=self.add_room)
        add_button.grid(row=1, column=6, padx=(10, 0), sticky="e")
        _bind_enter(self.number_entry, self.add_room)
        _bind_enter(self.type_combo, self.add_room)
        _bind_enter(self.price_entry, self.add_room)

    @staticmethod
    def _add_labeled_field(parent, label, widget, position):
        """Place one label and input in the compact room form."""
        ttk.Label(parent, text=label).grid(
            row=0, column=position * 2, sticky="w", padx=(0, 6)
        )
        widget.grid(row=0, column=position * 2 + 1, sticky="w", padx=(0, 12))

    def add_room(self):
        """Validate room fields and call the backend add-room method."""
        try:
            number = self.number_entry.get().strip()
            room_type = self.type_combo.get().strip()
            price = self.price_entry.get().strip()
            self.require_fields(number, room_type, price)
            room = self.hotel.add_room(number, room_type, price)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.number_entry.delete(0, "end")
        self.price_entry.delete(0, "end")
        self.type_combo.set("Standard")
        self.success("SUCCESS: Room {} added.".format(room.room_number))

    def refresh(self):
        """Refresh the room table with type-specific amenities."""
        rows = []
        for room in self.hotel.list_rooms():
            rows.append(
                {
                    "iid": room.room_number,
                    "status": room.status,
                    "values": (
                        room.room_number,
                        room.room_type,
                        _money(room.price_per_night),
                        room.status,
                        ", ".join(room.get_amenities()),
                    ),
                }
            )
        self.table.set_rows(rows)


class GuestsTab(HotelTab):
    """List, register, and search guest records."""

    def __init__(self, master, hotel, on_change):
        """Build the guest table, search controls, and registration form."""
        super().__init__(master, hotel, on_change)
        ttk.Label(self, text="Guests", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self.table = ScrollableTable(
            self,
            ("id", "name", "phone", "email"),
            ("Guest ID", "Name", "Phone", "Email"),
            widths={"id": 100, "name": 200, "phone": 150, "email": 280},
            height=12,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 12))

        search_frame = ttk.LabelFrame(self, text="Search Guest", padding=10)
        search_frame.pack(fill="x", pady=(0, 10))
        self.search_entry = ttk.Entry(search_frame, width=36)
        self.search_entry.grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Button(search_frame, text="Search", command=self.search).grid(
            row=0, column=1, padx=4
        )
        ttk.Button(search_frame, text="Show All", command=self.show_all).grid(
            row=0, column=2, padx=4
        )
        _bind_enter(self.search_entry, self.search)

        form = ttk.LabelFrame(self, text="Register Guest", padding=10)
        form.pack(fill="x")
        self.name_entry = ttk.Entry(form, width=24)
        self.phone_entry = ttk.Entry(form, width=18)
        self.email_entry = ttk.Entry(form, width=30)
        for index, (label, widget) in enumerate(
            (
                ("Name", self.name_entry),
                ("Phone", self.phone_entry),
                ("Email", self.email_entry),
            )
        ):
            ttk.Label(form, text=label).grid(
                row=0, column=index * 2, sticky="w", padx=(0, 6)
            )
            widget.grid(row=0, column=index * 2 + 1, sticky="w", padx=(0, 14))
            _bind_enter(widget, self.register_guest)
        ttk.Button(form, text="Register Guest", command=self.register_guest).grid(
            row=1, column=0, columnspan=6, sticky="e", pady=(8, 0)
        )
        self._visible_guests = None

    def register_guest(self):
        """Validate guest details and create a guest record."""
        try:
            name = self.name_entry.get().strip()
            phone = self.phone_entry.get().strip()
            email = self.email_entry.get().strip()
            self.require_fields(name, phone, email)
            guest = self.hotel.register_guest(name, phone, email)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.email_entry.delete(0, "end")
        self._visible_guests = None
        self.success("SUCCESS: Guest {} registered.".format(guest.guest_id))

    def search(self):
        """Search guest IDs, names, or phone numbers."""
        query = self.search_entry.get().strip()
        if not query:
            self.invalid("Enter a guest ID, name, or phone number to search.")
            return
        try:
            self._visible_guests = self.hotel.search_guests(query)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        if not self._visible_guests:
            self.table.set_rows([])
            self.invalid("No matching guest was found.")
            return
        self.refresh()
        self.on_change("SUCCESS: Guest search complete.", False)

    def show_all(self):
        """Clear guest filtering and show all records."""
        self.search_entry.delete(0, "end")
        self._visible_guests = None
        self.refresh()
        self.on_change("SUCCESS: Showing all guests.", False)

    def refresh(self):
        """Refresh the guest table, respecting any active search."""
        guests = self.hotel.guests.values()
        if self._visible_guests is not None:
            guests = self._visible_guests
        rows = [
            {
                "iid": guest.guest_id,
                "values": (guest.guest_id, guest.name, guest.phone, guest.email),
            }
            for guest in sorted(guests, key=lambda item: item.guest_id)
        ]
        self.table.set_rows(rows)


class AvailabilityTab(HotelTab):
    """Search room availability and forward a room selection to booking."""

    def __init__(self, master, hotel, on_change, on_booking_request):
        """Build date fields and an available-room table."""
        super().__init__(master, hotel, on_change)
        self.on_booking_request = on_booking_request
        ttk.Label(self, text="Room Availability", style="Section.TLabel").pack(
            anchor="w", pady=(0, 8)
        )
        form = ttk.Frame(self)
        form.pack(fill="x", pady=(0, 10))
        self.check_in_entry = DateEntry(form, width=14)
        self.check_out_entry = DateEntry(form, width=14)
        for index, (label, widget) in enumerate(
            (("Check-in (YYYY-MM-DD)", self.check_in_entry),
             ("Check-out (YYYY-MM-DD)", self.check_out_entry))
        ):
            ttk.Label(form, text=label).grid(
                row=0, column=index * 2, sticky="w", padx=(0, 6)
            )
            widget.grid(row=0, column=index * 2 + 1, sticky="w", padx=(0, 14))
            _bind_enter(widget, self.check_availability)
        ttk.Button(form, text="Check Availability", command=self.check_availability).grid(
            row=0, column=4, padx=6
        )
        self.table = ScrollableTable(
            self,
            ("number", "type", "price", "status", "amenities"),
            ("Room", "Type", "Price / Night", "Status", "Amenities"),
            widths={"number": 90, "type": 110, "price": 130, "status": 110, "amenities": 400},
            height=16,
        )
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<Double-1>", self._open_selected_booking)
        self._last_range = None

    def check_availability(self):
        """Validate dates and load rooms available in that range."""
        try:
            start = self.check_in_entry.get_date()
            end = self.check_out_entry.get_date()
            if end <= start:
                raise ValueError("Check-out date must be after check-in date.")
            date_range = (start, end)
            rooms = self.hotel.available_rooms(date_range)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self._last_range = date_range
        self._show_rooms(rooms)
        self.on_change("SUCCESS: Availability check complete.", False)

    def _show_rooms(self, rooms):
        """Populate the available-room table."""
        self.table.set_rows(
            [
                {
                    "iid": room.room_number,
                    "status": room.status,
                    "values": (
                        room.room_number,
                        room.room_type,
                        _money(room.price_per_night),
                        room.status,
                        ", ".join(room.get_amenities()),
                    ),
                }
                for room in rooms
            ]
        )

    def _open_selected_booking(self, event):
        """Open booking creation with the double-clicked room and dates."""
        if self._last_range is None:
            self.invalid("Check availability before selecting a room to book.")
            return
        item = self.table.tree.identify_row(event.y)
        if not item:
            return
        start, end = self._last_range
        self.on_booking_request(item, start, end)

    def refresh(self):
        """Clear stale room results after records change."""
        if self._last_range is not None:
            try:
                rooms = self.hotel.available_rooms(self._last_range)
            except (ValueError, KeyError, OSError) as error:
                self.failure(error)
                return
            self._show_rooms(rooms)


class BookingsTab(HotelTab):
    """Create bookings and manage cancellation and stay status."""

    def __init__(self, master, hotel, on_change):
        """Build booking selectors, date fields, table, and action buttons."""
        super().__init__(master, hotel, on_change)
        ttk.Label(self, text="Bookings", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        form = ttk.LabelFrame(self, text="Create Booking", padding=10)
        form.pack(fill="x", pady=(0, 10))
        self.guest_combo = ttk.Combobox(form, state="readonly", width=25)
        self.room_combo = ttk.Combobox(form, state="readonly", width=20)
        self.check_in_entry = DateEntry(form, width=14)
        self.check_out_entry = DateEntry(form, width=14)
        fields = (
            ("Guest", self.guest_combo),
            ("Room", self.room_combo),
            ("Check-in", self.check_in_entry),
            ("Check-out", self.check_out_entry),
        )
        for index, (label, widget) in enumerate(fields):
            ttk.Label(form, text=label).grid(
                row=0, column=index * 2, sticky="w", padx=(0, 6)
            )
            widget.grid(row=0, column=index * 2 + 1, sticky="w", padx=(0, 12))
            _bind_enter(widget, self.create_booking)
        ttk.Button(form, text="Create Booking", command=self.create_booking).grid(
            row=1, column=0, columnspan=8, sticky="e", pady=(9, 0)
        )

        self.table = ScrollableTable(
            self,
            ("id", "guest", "room", "check_in", "check_out", "nights", "status"),
            ("Booking ID", "Guest", "Room", "Check-in", "Check-out", "Nights", "Status"),
            widths={
                "id": 100, "guest": 180, "room": 80, "check_in": 110,
                "check_out": 110, "nights": 70, "status": 110,
            },
            height=12,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 10))
        actions = ttk.Frame(self)
        actions.pack(fill="x")
        ttk.Button(actions, text="Cancel Booking", command=self.cancel_booking).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="Check-In", command=self.check_in).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="Check-Out", command=self.check_out).pack(side="left")
        self._guest_ids = {}
        self._room_numbers = {}

    def create_booking(self):
        """Validate selected guest, room, and dates before booking."""
        try:
            guest_label = self.guest_combo.get().strip()
            room_label = self.room_combo.get().strip()
            self.require_fields(guest_label, room_label)
            if guest_label not in self._guest_ids:
                raise ValueError("Select a guest from the guest list.")
            if room_label not in self._room_numbers:
                raise ValueError("Select a room from the room list.")
            start = self.check_in_entry.get_date()
            end = self.check_out_entry.get_date()
            if end <= start:
                raise ValueError("Check-out date must be after check-in date.")
            booking = self.hotel.create_booking(
                self._guest_ids[guest_label],
                self._room_numbers[room_label],
                start,
                end,
            )
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.check_in_entry.delete(0, "end")
        self.check_out_entry.delete(0, "end")
        self.success("SUCCESS: Booking {} created.".format(booking.booking_id))
        self.guest_combo.set("")
        self.room_combo.set("")

    def _selected_booking_id(self):
        """Return the selected booking ID or raise a validation error."""
        selection = self.table.tree.selection()
        if not selection:
            raise ValueError("Please select a booking first.")
        return selection[0]

    def cancel_booking(self):
        """Confirm and cancel the selected reservation."""
        try:
            booking_id = self._selected_booking_id()
        except ValueError as error:
            self.invalid(str(error))
            return
        if not messagebox.askyesno(
            "Cancel Booking",
            "Cancel booking {}?".format(booking_id),
            parent=self.winfo_toplevel(),
        ):
            return
        try:
            booking = self.hotel.cancel_booking(booking_id)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.success("SUCCESS: Booking {} cancelled.".format(booking.booking_id))

    def check_in(self):
        """Check in the selected booked guest."""
        try:
            booking_id = self._selected_booking_id()
            booking = self.hotel.check_in(booking_id)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.success("SUCCESS: Booking {} checked in.".format(booking.booking_id))

    def check_out(self):
        """Confirm check-out, update the booking, and show its bill."""
        try:
            booking_id = self._selected_booking_id()
        except ValueError as error:
            self.invalid(str(error))
            return
        if not messagebox.askyesno(
            "Check-Out",
            "Check out booking {}?".format(booking_id),
            parent=self.winfo_toplevel(),
        ):
            return
        try:
            booking, bill = self.hotel.check_out(booking_id)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.success("SUCCESS: Booking {} checked out.".format(booking.booking_id))
        BillDialog(self.winfo_toplevel(), bill, booking.booking_id)

    def prefill(self, room_number, check_in, check_out):
        """Select a room and populate the requested availability dates."""
        for label, selected_number in self._room_numbers.items():
            if selected_number == room_number:
                self.room_combo.set(label)
                break
        self.check_in_entry.delete(0, "end")
        self.check_in_entry.insert(0, _date_text(check_in))
        self.check_out_entry.delete(0, "end")
        self.check_out_entry.insert(0, _date_text(check_out))
        self.guest_combo.focus_set()

    def refresh(self):
        """Refresh booking rows and the guest/room dropdown values."""
        guests = self.hotel.guests
        rooms = self.hotel.rooms
        previous_guest = self.guest_combo.get()
        previous_room = self.room_combo.get()
        self._guest_ids = {
            format_guest_label(guest.guest_id, guest.name): guest.guest_id
            for guest in sorted(guests.values(), key=lambda item: item.guest_id)
        }
        self._room_numbers = {
            format_room_label(room.room_number, room.room_type): room.room_number
            for room in sorted(rooms.values(), key=lambda item: item.room_number)
        }
        self.guest_combo["values"] = tuple(self._guest_ids)
        self.room_combo["values"] = tuple(self._room_numbers)
        if previous_guest in self._guest_ids:
            self.guest_combo.set(previous_guest)
        elif self._guest_ids:
            self.guest_combo.current(0)
        else:
            self.guest_combo.set("")
        if previous_room in self._room_numbers:
            self.room_combo.set(previous_room)
        elif self._room_numbers:
            self.room_combo.current(0)
        else:
            self.room_combo.set("")

        rows = []
        for booking in self.hotel.list_bookings():
            guest = guests.get(booking.guest_id)
            rows.append(
                {
                    "iid": booking.booking_id,
                    "status": booking.status,
                    "values": (
                        booking.booking_id,
                        guest.name if guest else booking.guest_id,
                        booking.room_number,
                        _date_text(booking.check_in),
                        _date_text(booking.check_out),
                        booking.nights(),
                        booking.status,
                    ),
                }
            )
        self.table.set_rows(rows)


class BillingTab(HotelTab):
    """Select a reservation and display its itemized bill."""

    def __init__(self, master, hotel, on_change):
        """Build a booking selector and itemized bill grid."""
        super().__init__(master, hotel, on_change)
        ttk.Label(self, text="Billing", style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 16))
        ttk.Label(controls, text="Booking").pack(side="left", padx=(0, 8))
        self.booking_combo = ttk.Combobox(controls, state="readonly", width=42)
        self.booking_combo.pack(side="left", padx=(0, 8))
        self.booking_combo.bind("<<ComboboxSelected>>", self._booking_selected)
        ttk.Button(controls, text="Calculate Bill", command=self.calculate_bill).pack(
            side="left"
        )
        _bind_enter(self.booking_combo, self.calculate_bill)

        self._booking_ids = {}
        panel = ttk.LabelFrame(self, text="Itemized Bill", padding=18)
        panel.pack(anchor="nw", fill="x")
        self.bill_values = {}
        labels = ("Nights", "Rate per night", "Subtotal", "Discount", "Tax", "Total")
        for row, label in enumerate(labels):
            ttk.Label(panel, text=label, style="Body.TLabel").grid(
                row=row, column=0, sticky="w", padx=(0, 55), pady=5
            )
            value = tk.StringVar(value="—")
            ttk.Label(
                panel,
                textvariable=value,
                style="BillTotal.TLabel" if label == "Total" else "Body.TLabel",
            ).grid(row=row, column=1, sticky="e", pady=5)
            self.bill_values[label] = value

    def _booking_selected(self, event):
        """Calculate a bill when a booking is selected from the list."""
        if event.widget is self.booking_combo:
            self.calculate_bill()

    def calculate_bill(self):
        """Calculate the selected booking's itemized bill."""
        label = self.booking_combo.get().strip()
        if label not in self._booking_ids:
            self.invalid("Please select a booking first.")
            return
        booking_id = self._booking_ids[label]
        try:
            bill = self.hotel.calculate_bill(booking_id)
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.bill_values["Nights"].set(str(bill["nights"]))
        self.bill_values["Rate per night"].set(_money(bill["rate"]))
        self.bill_values["Subtotal"].set(_money(bill["subtotal"]))
        self.bill_values["Discount"].set("-{}".format(_money(bill["discount"])))
        self.bill_values["Tax"].set(_money(bill["tax"]))
        self.bill_values["Total"].set(_money(bill["total"]))
        self.on_change("SUCCESS: Bill calculated for {}.".format(booking_id), False)

    def refresh(self):
        """Refresh the booking selector and retain its selection if possible."""
        previous = self.booking_combo.get()
        guests = self.hotel.guests
        self._booking_ids = {}
        for booking in self.hotel.list_bookings():
            guest = guests.get(booking.guest_id)
            guest_name = guest.name if guest else booking.guest_id
            label = "{} - {} - Room {}".format(
                booking.booking_id, guest_name, booking.room_number
            )
            self._booking_ids[label] = booking.booking_id
        self.booking_combo["values"] = tuple(self._booking_ids)
        if previous in self._booking_ids:
            self.booking_combo.set(previous)
        elif self._booking_ids:
            self.booking_combo.current(0)
        else:
            self.booking_combo.set("")
            for value in self.bill_values.values():
                value.set("—")


class ReportsTab(HotelTab):
    """Generate occupied-room, arrival, and booking-history reports."""

    REPORTS = ("Occupied Rooms", "Upcoming Arrivals", "Booking History")

    def __init__(self, master, hotel, on_change):
        """Build report selectors, guest filter, and a sortable result table."""
        super().__init__(master, hotel, on_change)
        ttk.Label(self, text="Reports", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 10))
        self.report_combo = ttk.Combobox(
            controls, values=self.REPORTS, state="readonly", width=24
        )
        self.report_combo.current(0)
        self.report_combo.pack(side="left", padx=(0, 8))
        self.guest_combo = ttk.Combobox(controls, state="readonly", width=30)
        self.guest_combo.pack(side="left", padx=(0, 8))
        ttk.Button(controls, text="Generate Report", command=self.generate_report).pack(
            side="left"
        )
        self.table = ScrollableTable(
            self,
            ("id", "guest_room", "room_type", "check_in_price", "check_out", "status"),
            ("ID", "Guest / Room", "Room / Type", "Check-in / Price", "Check-out", "Status"),
            widths={
                "id": 110, "guest_room": 200, "room_type": 150,
                "check_in_price": 150, "check_out": 110, "status": 110,
            },
            height=17,
        )
        self.table.pack(fill="both", expand=True)
        self._guest_ids = {}
        self.report_combo.bind("<<ComboboxSelected>>", self._report_changed)
        _bind_enter(self.report_combo, self.generate_report)
        _bind_enter(self.guest_combo, self.generate_report)

    def _report_changed(self, event=None):
        """Enable the guest filter only for booking-history reports."""
        if event is not None and event.widget is self.report_combo:
            self._update_guest_filter()

    def _update_guest_filter(self):
        """Update guest choices and control state for the selected report."""
        selected_report = self.report_combo.get()
        is_history = selected_report == "Booking History"
        self.guest_combo.configure(state="readonly" if is_history else "disabled")
        previous = self.guest_combo.get()
        guests = self.hotel.guests
        self._guest_ids = {"All guests": None}
        self._guest_ids.update(
            {
                "{} - {}".format(guest.guest_id, guest.name): guest.guest_id
                for guest in sorted(guests.values(), key=lambda item: item.guest_id)
            }
        )
        self.guest_combo["values"] = tuple(self._guest_ids)
        if previous in self._guest_ids:
            self.guest_combo.set(previous)
        else:
            self.guest_combo.set("All guests")

    def generate_report(self):
        """Fetch the selected report through the Hotel API."""
        report_name = self.report_combo.get()
        try:
            if report_name == "Occupied Rooms":
                rows = self._occupied_rows(self.hotel.occupied_rooms())
            elif report_name == "Upcoming Arrivals":
                rows = self._booking_rows(self.hotel.upcoming_arrivals())
            elif report_name == "Booking History":
                selected_guest = self.guest_combo.get()
                if selected_guest not in self._guest_ids:
                    raise ValueError("Select a guest or All guests.")
                rows = self._booking_rows(
                    self.hotel.booking_history(self._guest_ids[selected_guest])
                )
            else:
                raise ValueError("Select a report type.")
        except (ValueError, KeyError, OSError) as error:
            self.failure(error)
            return
        self.table.set_rows(rows)
        self.on_change("SUCCESS: {} report generated.".format(report_name), False)

    def _occupied_rows(self, rooms):
        """Format occupied room records for the shared report table."""
        return [
            {
                "iid": room.room_number,
                "status": room.status,
                "values": (
                    room.room_number,
                    "Occupied",
                    room.room_type,
                    _money(room.price_per_night),
                    "—",
                    room.status,
                ),
            }
            for room in rooms
        ]

    def _booking_rows(self, bookings):
        """Format booking records with guest names for the report table."""
        guests = self.hotel.guests
        rows = []
        for booking in bookings:
            guest = guests.get(booking.guest_id)
            rows.append(
                {
                    "iid": booking.booking_id,
                    "status": booking.status,
                    "values": (
                        booking.booking_id,
                        guest.name if guest else booking.guest_id,
                        booking.room_number,
                        _date_text(booking.check_in),
                        _date_text(booking.check_out),
                        booking.status,
                    ),
                }
            )
        return rows

    def refresh(self):
        """Refresh guest choices when records change."""
        self._update_guest_filter()
