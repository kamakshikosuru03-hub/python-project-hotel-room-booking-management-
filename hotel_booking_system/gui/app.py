"""Main Tkinter application window and shared refresh coordination."""

import tkinter as tk
from tkinter import ttk

from gui.tabs import (
    AvailabilityTab,
    BillingTab,
    BookingsTab,
    DashboardTab,
    GuestsTab,
    ReportsTab,
    RoomsTab,
)
from gui.widgets import show_error, show_success


class HotelApp:
    """Build the hotel window, notebook tabs, and shared status bar."""

    def __init__(self, root, hotel):
        """Initialize the root window and all tab frames."""
        self.root = root
        self.hotel = hotel
        self._refreshing = False

        root.title("Hotel Room Booking Management System")
        root.geometry("1100x700")
        root.minsize(900, 600)
        self._configure_style()

        outer = ttk.Frame(root, padding=(18, 14, 18, 10))
        outer.pack(fill="both", expand=True)
        ttk.Label(
            outer,
            text="Hotel Room Booking Management System",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)

        self.tabs = []
        self.dashboard_tab = DashboardTab(self.notebook, hotel, self.on_change)
        self.rooms_tab = RoomsTab(self.notebook, hotel, self.on_change)
        self.guests_tab = GuestsTab(self.notebook, hotel, self.on_change)
        self.availability_tab = AvailabilityTab(
            self.notebook, hotel, self.on_change, self.open_booking
        )
        self.bookings_tab = BookingsTab(self.notebook, hotel, self.on_change)
        self.billing_tab = BillingTab(self.notebook, hotel, self.on_change)
        self.reports_tab = ReportsTab(self.notebook, hotel, self.on_change)

        tab_definitions = (
            ("Dashboard", self.dashboard_tab),
            ("Rooms", self.rooms_tab),
            ("Guests", self.guests_tab),
            ("Availability", self.availability_tab),
            ("Bookings", self.bookings_tab),
            ("Billing", self.billing_tab),
            ("Reports", self.reports_tab),
        )
        for label, tab in tab_definitions:
            self.notebook.add(tab, text=label)
            self.tabs.append(tab)

        self.status_variable = tk.StringVar(value="Ready.")
        self.status_label = ttk.Label(
            outer,
            textvariable=self.status_variable,
            style="StatusSuccess.TLabel",
            anchor="w",
            padding=(8, 6),
        )
        self.status_label.pack(fill="x", pady=(10, 0))
        self.refresh_all()

    def _configure_style(self):
        """Apply consistent fonts, spacing, and colors to ttk widgets."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f7f9fc")
        style.configure("TLabel", background="#f7f9fc", foreground="#243247")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#17365d")
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Body.TLabel", font=("Segoe UI", 10))
        style.configure("BillTotal.TLabel", font=("Segoe UI", 11, "bold"), foreground="#17365d")
        style.configure("TButton", padding=(9, 5))
        style.configure("Treeview", rowheight=27, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TNotebook.Tab", padding=(12, 7), font=("Segoe UI", 9, "bold"))
        style.configure("StatusSuccess.TLabel", foreground="#187847")
        style.configure("StatusError.TLabel", foreground="#b42318")
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#617087")
        style.configure(
            "CardValue.TLabel",
            background="#ffffff",
            foreground="#17365d",
            font=("Segoe UI", 21, "bold"),
        )

    def refresh_all(self):
        """Refresh all tabs so records and selectors remain synchronized."""
        if self._refreshing:
            return
        self._refreshing = True
        try:
            for tab in self.tabs:
                try:
                    tab.refresh()
                except (ValueError, KeyError, OSError) as error:
                    message = self._error_message(error)
                    self._set_status(message, True)
                    show_error(self.root, message)
        finally:
            self._refreshing = False

    def on_change(self, message=None, is_error=False):
        """Update status and refresh all views after an operation."""
        if message:
            self._set_status(message, is_error)
        self.refresh_all()

    def _set_status(self, message, is_error):
        """Set status text and its semantic color."""
        self.status_variable.set(message)
        self.status_label.configure(
            style="StatusError.TLabel" if is_error else "StatusSuccess.TLabel"
        )

    @staticmethod
    def _error_message(error):
        """Return an exception message without KeyError quote formatting."""
        if isinstance(error, KeyError) and error.args:
            return str(error.args[0])
        return str(error)

    def show_success(self, message):
        """Display successful completion in the status bar and refresh views."""
        show_success(self.status_variable, message)
        self._set_status(message, False)
        self.refresh_all()

    def open_booking(self, room_number, check_in, check_out):
        """Switch to the booking tab with availability details prefilled."""
        self.notebook.select(self.bookings_tab)
        self.bookings_tab.prefill(room_number, check_in, check_out)
