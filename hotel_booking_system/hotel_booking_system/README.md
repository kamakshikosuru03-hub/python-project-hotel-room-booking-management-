# Hotel Room Booking Management System

## Overview

A beginner-to-intermediate console application for managing hotel rooms, guests, reservations, check-in/check-out, billing, and reports. It uses only Python and the standard library, stores its data in CSV files, and runs without a graphical interface or external packages.

## Features

- Add, list, and search rooms; register and search guests.
- Check room availability by date range and enforce non-overlapping active bookings.
- Create, cancel, check in, and check out bookings.
- Generate an itemized bill and show occupied-room, upcoming-arrival, and booking-history reports.
- Validate names, phone numbers, email addresses, prices, dates, and menu choices.
- Load data at startup and persist every successful change to CSV.
- Warn and skip corrupt CSV rows rather than stopping the application.

## How to Run

From this directory, run:

```text
python main.py
```

The application displays a numbered menu. Choose **13** to exit. If a data file is missing, the application creates it with its CSV header.

## Folder Structure

```text
hotel_booking_system/
  main.py
  hotel.py
  storage.py
  validators.py
  menu.py
  models/
    __init__.py
    guest.py
    room.py
    booking.py
  data/
    guests.csv
    rooms.csv
    bookings.csv
  tests/
    __init__.py
    test_cases.md
    test_hotel.py
  screenshots/
    .gitkeep
  README.md
```

## CSV Formats

All files are stored under `data/`. Dates use the `YYYY-MM-DD` format.

- `guests.csv`: `guest_id,name,phone,email`
- `rooms.csv`: `room_number,room_type,price_per_night,status`
- `bookings.csv`: `booking_id,guest_id,room_number,check_in,check_out,status`

Guest and booking IDs are generated sequentially (`G001`, `G002`, and `B001`, `B002`). Room numbers and record IDs must be unique.

## Billing Rule

The bill charges at least one night, even if a booking's date calculation would otherwise produce zero nights. The room's `calculate_rate()` supplies the subtotal, including the room-type rate multiplier. Bookings of seven or more nights receive a 5% discount on the subtotal. A 10% tax is then applied to the discounted amount:

```text
subtotal = nights x room rate
discount = 5% of subtotal when nights >= 7, otherwise 0
tax = 10% of (subtotal - discount)
total = subtotal - discount + tax
```

Deluxe rooms use a 1.10 rate multiplier, and suites use a 1.25 multiplier. Standard rooms use the base nightly rate.

## Inheritance and Polymorphism

`StandardRoom`, `DeluxeRoom`, and `SuiteRoom` inherit from `Room` and override `calculate_rate()` and `get_amenities()`. The hotel can call the same methods on any room instance; the room's concrete class supplies its own rate and amenities. This demonstrates inheritance and polymorphism without adding separate billing branches to the hotel logic.

## Sample Starting Data

The CSV files include fictional sample records: six rooms across three room types, four guests, and four bookings with `Booked`, `Checked-In`, `Checked-Out`, and `Cancelled` statuses. The contacts use reserved example.com email addresses and fictional 555 phone numbers.

## Run Tests

From this directory, run:

```text
python -m unittest
```

The tests use separate temporary CSV directories and do not modify the sample records in `data/`. See [tests/test_cases.md](tests/test_cases.md) for the test-case table.

## Restart Persistence Demo

1. Run `python main.py`.
2. Register a guest, add a room, and create a booking using future dates.
3. Exit using menu option **13**.
4. Run `python main.py` again.
5. List rooms, search for the guest, and view bookings. The records and booking dates/status should still be present.

Changes are written to CSV immediately after each successful operation.

## Screenshots

Capture and place submission screenshots in `screenshots/`:

- Main menu
- Three major operations (for example, guest registration, booking creation, and check-out bill)
- One report
- Restart proof showing records after reopening the application
