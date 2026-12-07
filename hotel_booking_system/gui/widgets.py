"""Reusable widgets and dialogs for the hotel management GUI."""

import datetime
import tkinter as tk
from tkinter import messagebox, ttk


CURRENCY_SYMBOL = "$"


def parse_iso_date(value):
    """Parse a strict YYYY-MM-DD string without requiring a Tk window."""
    cleaned_value = str(value).strip()
    try:
        parsed_date = datetime.datetime.strptime(cleaned_value, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Enter a date in YYYY-MM-DD format.")
    if parsed_date.strftime("%Y-%m-%d") != cleaned_value:
        raise ValueError("Enter a date in YYYY-MM-DD format.")
    return parsed_date


def format_guest_label(guest_id, guest_name):
    """Format a guest ID and name for a guest selector."""
    return "{} - {}".format(str(guest_id).strip(), str(guest_name).strip())


def format_room_label(room_number, room_type):
    """Format a room number and type for a room selector."""
    return "{} - {}".format(str(room_number).strip(), str(room_type).strip())


def parse_guest_label(label):
    """Extract the ID from a selector value formatted as 'ID - Name'."""
    guest_id, separator, guest_name = str(label).strip().partition(" - ")
    if not separator or not guest_id.strip() or not guest_name.strip():
        raise ValueError("Guest selection must use the format 'ID - Name'.")
    return guest_id.strip()


def show_error(parent, message):
    """Display an error message in a standard dialog."""
    messagebox.showerror("Hotel Booking System - Error", message, parent=parent)


def show_success(status_variable, message):
    """Write a successful action message to the application status bar."""
    status_variable.set(message)


class DateEntry(ttk.Entry):
    """A text entry that parses strict YYYY-MM-DD dates."""

    def get_date(self):
        """Return the entered date or raise a format-specific ValueError."""
        return parse_iso_date(self.get())


class ScrollableTable(ttk.Frame):
    """A sortable Treeview with vertical and horizontal scrollbars."""

    def __init__(self, master, columns, headings, widths=None, height=10):
        """Build a Treeview with the supplied column metadata."""
        super().__init__(master)
        self._columns = tuple(columns)
        self._sort_reverse = {}
        self.tree = ttk.Treeview(
            self,
            columns=self._columns,
            show="headings",
            height=height,
            selectmode="browse",
        )
        widths = widths or {}
        for column, heading in zip(self._columns, headings):
            self.tree.heading(
                column,
                text=heading,
                command=lambda selected=column: self.sort_by(selected),
            )
            self.tree.column(
                column,
                width=widths.get(column, 120),
                minwidth=60,
                anchor="w",
                stretch=True,
            )

        vertical_scrollbar = ttk.Scrollbar(
            self, orient="vertical", command=self.tree.yview
        )
        horizontal_scrollbar = ttk.Scrollbar(
            self, orient="horizontal", command=self.tree.xview
        )
        self.tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.tree.tag_configure("stripe_even", background="#f3f6fa")
        self.tree.tag_configure("stripe_odd", background="#ffffff")
        self.tree.tag_configure("Booked", foreground="#2457a6")
        self.tree.tag_configure("Checked-In", foreground="#187847")
        self.tree.tag_configure("Checked-Out", foreground="#6b7280")
        self.tree.tag_configure("Cancelled", foreground="#b42318")
        self.tree.tag_configure("Available", foreground="#187847")
        self.tree.tag_configure("Occupied", foreground="#b35c00")

    def set_rows(self, rows):
        """Replace all rows with tuples of values, optional iid, and status tags."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, row in enumerate(rows):
            values = row["values"]
            item_id = row.get("iid")
            status = row.get("status")
            tags = ["stripe_even" if index % 2 == 0 else "stripe_odd"]
            if status:
                tags.append(status)
            insert_options = {"values": values, "tags": tuple(tags)}
            if item_id is not None:
                insert_options["iid"] = str(item_id)
            self.tree.insert("", "end", **insert_options)

    def sort_by(self, column):
        """Sort visible rows by the selected column, toggling direction."""
        reverse = self._sort_reverse.get(column, False)
        items = [
            (self._sort_value(self.tree.set(item, column)), item)
            for item in self.tree.get_children("")
        ]
        items.sort(key=lambda pair: pair[0], reverse=reverse)
        for position, (_, item) in enumerate(items):
            self.tree.move(item, "", position)
        self._sort_reverse[column] = not reverse

    @staticmethod
    def _sort_value(value):
        """Convert dates and numeric display strings to sortable values."""
        cleaned_value = str(value).strip()
        try:
            return (0, float(cleaned_value.replace(CURRENCY_SYMBOL, "").replace(",", "")))
        except ValueError:
            pass
        try:
            return (1, datetime.datetime.strptime(cleaned_value, "%Y-%m-%d").date())
        except ValueError:
            return (2, cleaned_value.casefold())


class BillDialog(tk.Toplevel):
    """Show an itemized booking bill in a focused dialog."""

    def __init__(self, parent, bill, booking_id=None):
        """Create and populate the itemized bill window."""
        super().__init__(parent)
        self.title("Booking Bill")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        content = ttk.Frame(self, padding=22)
        content.grid(row=0, column=0, sticky="nsew")
        title = "Final Bill" if booking_id is None else "Bill for {}".format(booking_id)
        ttk.Label(content, text=title, style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 14)
        )

        items = (
            ("Nights", str(bill["nights"])),
            ("Rate per night", self._money(bill["rate"])),
            ("Subtotal", self._money(bill["subtotal"])),
            ("Discount", "-{}".format(self._money(bill["discount"]))),
            ("Tax", self._money(bill["tax"])),
            ("Total", self._money(bill["total"])),
        )
        for index, (label, value) in enumerate(items, start=1):
            ttk.Label(content, text=label).grid(
                row=index, column=0, sticky="w", padx=(0, 28), pady=4
            )
            ttk.Label(
                content,
                text=value,
                style="BillTotal.TLabel" if label == "Total" else "Body.TLabel",
            ).grid(row=index, column=1, sticky="e", pady=4)
        ttk.Button(content, text="Close", command=self.destroy).grid(
            row=len(items) + 1, column=0, columnspan=2, sticky="e", pady=(16, 0)
        )
        self.bind("<Return>", self._close_on_key)
        self.bind("<Escape>", self._close_on_key)
        self.update_idletasks()
        self._center_over_parent(parent)

    def _close_on_key(self, event):
        """Close the bill dialog when Enter or Escape is pressed."""
        if event.keysym in ("Return", "Escape"):
            self.destroy()
            return "break"
        return None

    @staticmethod
    def _money(amount):
        """Format one value with the shared currency symbol."""
        return "{}{:.2f}".format(CURRENCY_SYMBOL, amount)

    def _center_over_parent(self, parent):
        """Position the dialog near the center of its parent window."""
        parent.update_idletasks()
        x = parent.winfo_rootx() + max(
            0, (parent.winfo_width() - self.winfo_width()) // 2
        )
        y = parent.winfo_rooty() + max(
            0, (parent.winfo_height() - self.winfo_height()) // 2
        )
        self.geometry("+{}+{}".format(x, y))
