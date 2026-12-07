# Hotel Room Booking Management System

## Overview

A beginner-to-intermediate application for managing hotel rooms, guests, reservations, check-in/check-out, billing, and reports. It provides both a console interface and an optional Tkinter GUI, uses only Python's standard library, and stores its data in CSV files.

## Features

- Add, list, and search rooms; register and search guests.
- Check room availability by date range and enforce non-overlapping active bookings.
- Create, cancel, check in, and check out bookings.
- Generate an itemized bill and show occupied-room, upcoming-arrival, and booking-history reports.
- Validate names, phone numbers, email addresses, prices, dates, and menu choices.
- Load data at startup and persist every successful change to CSV.
- Warn and skip corrupt CSV rows rather than stopping the application.
- Use the optional Tkinter desktop interface with sortable tables, summary cards, forms, and reports.

## How to Run

From this directory, run:

```text
python main.py
```

The application displays a numbered menu. Choose **13** to exit. If a data file is missing, the application creates it with its CSV header.

To launch the Tkinter desktop interface from this same project directory, run:

```text
python gui_main.py
```

The GUI shares the same `Hotel` backend and CSV files as the console application. Tkinter is included with most standard Python installations.

## Folder Structure

```text
hotel_booking_system/
  main.py
  gui_main.py
  hotel.py
  storage.py
  validators.py
  menu.py
  models/
    __init__.py
    guest.py
    room.py
    booking.py
  gui/
    __init__.py
    app.py
    tabs.py
    widgets.py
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

## GUI Frontend

Run the Tkinter desktop frontend from the project root:

```text
python gui_main.py
```

The GUI loads the existing `Hotel` backend and shares the same `data/` CSV files as `python main.py`. Its source files are:

```text
gui_main.py
gui/
  __init__.py
  app.py       # Main window, notebook, status bar, and coordinated refresh
  tabs.py      # Dashboard, rooms, guests, availability, bookings, billing, reports
  widgets.py   # Sortable tables, date parsing, dialogs, and label helpers
```

The tabs provide dashboard totals; room listing and creation; guest registration and search; date-based availability with a shortcut to booking; booking creation, cancellation, check-in and check-out; itemized billing; and occupied-room, arrival, and booking-history reports. Successful changes are immediately persisted by the shared backend.

Capture these GUI screenshots in `screenshots/` for the project demonstration:

- Dashboard summary
- Rooms table and Add Room form
- New booking form
- Availability results
- Check-out itemized bill dialog
- One generated report
- Restart persistence proof showing records after closing and reopening the GUI

## Web Frontend

Run the offline, single-page web frontend from the project root:

```text
python web_server.py
```

Then open `http://127.0.0.1:8000` in a browser. The server accepts an optional port argument:

```text
python web_server.py 8080
```

The web frontend shares the existing `Hotel` and `CSVStorage` backend and supports dashboard totals, rooms, guest search and registration, availability, booking lifecycle actions, itemized bills, and reports. The console version remains available:

```text
python main.py
```

The server binds only to `127.0.0.1`, serves the files in `frontend/`, and uses only built-in Python modules. No Flask, Django, FastAPI, package installation, CDN, or framework is required.

### Web API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard` | Dashboard summary |
| GET | `/api/rooms` | List rooms |
| POST | `/api/rooms` | Add a room |
| GET | `/api/guests?q=text` | List or search guests |
| POST | `/api/guests` | Register a guest |
| GET | `/api/availability?check_in=YYYY-MM-DD&check_out=YYYY-MM-DD` | Check available rooms |
| GET | `/api/bookings?status=&guest_id=` | List and filter bookings |
| POST | `/api/bookings` | Create a booking |
| POST | `/api/bookings/<id>/cancel` | Cancel a booking |
| POST | `/api/bookings/<id>/checkin` | Check in a guest |
| POST | `/api/bookings/<id>/checkout` | Check out a guest and return a bill |
| GET | `/api/bookings/<id>/bill` | Calculate a booking bill |
| GET | `/api/reports/occupied` | List occupied rooms |
| GET | `/api/reports/arrivals` | List upcoming arrivals |
| GET | `/api/reports/history?guest_id=` | List booking history, optionally for one guest |

### Web folder structure additions

```text
hotel_booking_system/
  web_server.py
  api.py
  frontend/
    index.html
    css/
      style.css
    js/
      api.js
      app.js
  tests/
    test_api.py
```

### Web screenshot checklist

Capture these demonstrations in `screenshots/`:

- Dashboard summary
- Rooms table and Add Room form
- Guests table and register/search form
- New booking form
- Availability results
- Check-out itemized bill modal
- Occupied, arrival, and booking-history reports
- Data still present after stopping and restarting `python web_server.py`
