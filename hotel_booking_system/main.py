"""Run the Hotel Room Booking Management System console application."""

import os
import sys

from hotel import Hotel
from menu import display_main_menu, read_menu_choice
from storage import CSVStorage
from validators import read_date, read_email, read_non_empty, read_phone, read_positive_price


def display_rooms(hotel):
    """Print all rooms managed by the hotel."""
    rooms = hotel.list_rooms()
    if not rooms:
        print("No rooms have been added.")
    else:
        for room in rooms:
            print(room)
    print("SUCCESS: Room listing complete.")


def add_room(hotel):
    """Collect room details and add a room."""
    room_number = read_non_empty("Room number: ")
    room_type = read_menu_choice(
        "Room type (1 Standard, 2 Deluxe, 3 Suite): ",
        (1, 2, 3),
    )
    room_types = {1: "Standard", 2: "Deluxe", 3: "Suite"}
    price = read_positive_price("Base price per night: ")
    room = hotel.add_room(room_number, room_types[room_type], price)
    print("SUCCESS: Room added.")
    print(room)


def register_guest(hotel):
    """Collect guest details and register a guest."""
    name = read_non_empty("Guest name: ")
    phone = read_phone("10-digit phone number: ")
    email = read_email("Email address: ")
    guest = hotel.register_guest(name, phone, email)
    print("SUCCESS: Guest registered.")
    print(guest)


def search_guest(hotel):
    """Search guest records by ID, name, or phone."""
    query = read_non_empty("Enter guest ID, name, or phone: ")
    guests = hotel.search_guests(query)
    if not guests:
        raise KeyError("No matching guest was found.")
    for guest in guests:
        print(guest)
    print("SUCCESS: Guest search complete.")


def check_availability(hotel):
    """Show rooms available for a requested date range."""
    start = read_date("Check-in date (YYYY-MM-DD): ")
    end = read_date("Check-out date (YYYY-MM-DD): ")
    rooms = hotel.available_rooms((start, end))
    if not rooms:
        print("No rooms are available for that date range.")
    else:
        for room in rooms:
            print(room)
    print("SUCCESS: Availability check complete.")


def create_booking(hotel):
    """Collect details and create a room booking."""
    guest_id = read_non_empty("Guest ID: ")
    room_number = read_non_empty("Room number: ")
    check_in = read_date("Check-in date (YYYY-MM-DD): ", not_before_today=True)
    check_out = read_date("Check-out date (YYYY-MM-DD): ")
    booking = hotel.create_booking(guest_id, room_number, check_in, check_out)
    print("SUCCESS: Booking created.")
    print(booking)


def cancel_booking(hotel):
    """Cancel a booking by its ID."""
    booking_id = read_non_empty("Booking ID: ")
    booking = hotel.cancel_booking(booking_id)
    print("SUCCESS: Booking cancelled.")
    print(booking)


def view_bookings(hotel):
    """Print all booking records."""
    bookings = hotel.list_bookings()
    if not bookings:
        print("No bookings have been recorded.")
    else:
        for booking in bookings:
            print(booking)
    print("SUCCESS: Booking listing complete.")


def check_in_guest(hotel):
    """Check a guest into their booked room."""
    booking_id = read_non_empty("Booking ID: ")
    booking = hotel.check_in(booking_id)
    print("SUCCESS: Guest checked in.")
    print(booking)


def check_out_guest(hotel):
    """Check out a guest and print the final itemized bill."""
    booking_id = read_non_empty("Booking ID: ")
    booking, bill = hotel.check_out(booking_id)
    print("SUCCESS: Guest checked out.")
    print(booking)
    display_bill(bill)


def display_bill(bill):
    """Print the itemized bill returned by the hotel."""
    print("\n--- FINAL BILL ---")
    print("Nights: {}".format(bill["nights"]))
    print("Rate per night: ${:.2f}".format(bill["rate"]))
    print("Subtotal: ${:.2f}".format(bill["subtotal"]))
    print("Discount: -${:.2f}".format(bill["discount"]))
    print("Tax (10%): ${:.2f}".format(bill["tax"]))
    print("Total: ${:.2f}".format(bill["total"]))


def calculate_booking_bill(hotel):
    """Calculate and display a booking's itemized bill."""
    booking_id = read_non_empty("Booking ID: ")
    display_bill(hotel.calculate_bill(booking_id))
    print("SUCCESS: Bill calculated.")


def show_reports(hotel):
    """Display occupied rooms, arrivals, or booking history."""
    report_choice = read_menu_choice(
        "Report (1 Occupied rooms, 2 Upcoming arrivals, 3 Booking history): ",
        (1, 2, 3),
    )
    if report_choice == 1:
        rooms = hotel.occupied_rooms()
        print("Occupied rooms:")
        for room in rooms:
            print(room)
        if not rooms:
            print("None.")
    elif report_choice == 2:
        arrivals = hotel.upcoming_arrivals()
        print("Upcoming arrivals:")
        for booking in arrivals:
            print(booking)
        if not arrivals:
            print("None.")
    else:
        guest_id = input("Guest ID for history, or press Enter for all: ").strip()
        for booking in hotel.booking_history(guest_id or None):
            print(booking)
    print("SUCCESS: Report generated.")


def run_operation(operation, hotel):
    """Run one menu operation and report expected errors safely."""
    try:
        operation(hotel)
    except (ValueError, FileNotFoundError, KeyError, OSError) as error:
        print("ERROR: {}".format(error))


def main():
    """Load hotel records and run the numbered console menu."""
    data_directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    hotel = Hotel(CSVStorage(data_directory))
    print("Welcome to the Hotel Room Booking Management System")

    operations = {
        1: add_room,
        2: display_rooms,
        3: register_guest,
        4: search_guest,
        5: check_availability,
        6: create_booking,
        7: cancel_booking,
        8: view_bookings,
        9: check_in_guest,
        10: check_out_guest,
        11: calculate_booking_bill,
        12: show_reports,
    }

    while True:
        display_main_menu()
        try:
            choice = read_menu_choice("Choose an option: ", tuple(range(1, 14)))
            if choice == 13:
                print("Goodbye.")
                break
            run_operation(operations[choice], hotel)
            input("\nPress Enter to return to the main menu...")
        except EOFError:
            print("\nGoodbye.")
            break


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "gui":
        os.chdir(r"C:\Users\ASUS\Downloads\python-project\hotel_booking_system")
        import gui_main

        gui_main.run_gui()
    else:
        main()
