🏨 Hotel Room Booking Management System

A menu-driven **console application** for a small hotel, written in **core Python 3** (no external packages). It manages rooms, guests, reservations, check-in / check-out and billing. All data is saved in **CSV files**, so nothing is lost when the program closes.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue) ![Tests](https://img.shields.io/badge/tests-15%20passing-brightgreen) ![Storage](https://img.shields.io/badge/storage-CSV-orange)

**Domain:** Hospitality | **Language:** Python 3 | **Interface:** Console | **Storage:** CSV
## 📑 Table of Contents
1. [Features](#-features)
2. [Quick Start](#-quick-start)
3. [Menu Overview](#-menu-overview)
4. [Sample Run](#-sample-run)
5. [Architecture](#-architecture)
6. [Project Structure](#-project-structure)
7. [How It Works](#-how-it-works)
8. [Business Rules](#-business-rules)
9. [Billing Rule](#-billing-rule)
10. [CSV File Formats](#-csv-file-formats)
11. [OOP Concepts Used](#-oop-concepts-used)
12. [Test Cases](#-test-cases)
13. [Persistence Demo](#-demonstrating-persistence)
14. [Limitations & Future Work](#-limitations--future-work)
15. [Author](#-author)

---

## ✨ Features

| Area | What you can do |
|------|-----------------|
| **Rooms** | Add rooms (Standard / Deluxe / Suite), list rooms with status |
| **Guests** | Register guests, search by ID / name / phone / email, list all guests |
| **Reservations** | Check availability for dates, create booking, cancel booking, view booking with bill estimate, list all bookings |
| **Check-in / Check-out** | Check in a guest, check out and get an itemised final bill |
| **Reports** | Occupied rooms, upcoming arrivals, booking history (per guest or all) |
| **Billing** | Room-type based long-stay discounts + 12% GST |
| **Persistence** | Every change is saved immediately to CSV using safe (atomic) writes |
| **Validation** | Dates, phone, email, name, price, room number, room type |

---

## 🚀 Quick Start

**Requirements:** Python 3.8 or newer. No `pip install` needed.

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/hotel-booking-system.git
cd hotel-booking-system

# 2. (Optional, run once) create sample data in ./data/
python seed_data.py

# 3. Start the application
python main.py

# 4. Run the automated tests
python -m unittest -v test_hotel
```

> **Windows tip:** if `python` is not recognised, use `py main.py`.
> **Important:** run all commands from the folder that contains `main.py`.
> Type menu numbers **inside the running program** at the `Choose:` prompt, not in the terminal.

**Sample data created by `seed_data.py`:**
rooms 101-103 (Standard), 201-202 (Deluxe), 301-302 (Suite); guests G001-G004; bookings B001-B005 (one checked-in, one cancelled). All data is fictional.

---

## 🧭 Menu Overview

```
MAIN MENU
  1. Rooms                 -> Add room, List rooms
  2. Guests                -> Register guest, Search guest, List all guests
  3. Reservations          -> Check availability, Create booking, Cancel booking,
                              View booking + bill estimate, List all bookings
  4. Check-In / Check-Out  -> Check in guest, Check out guest + final bill
  5. Reports               -> Occupied rooms, Upcoming arrivals, Booking history
  0. Exit
```

After each operation the program returns to the main menu.

---

## 🖥️ Sample Run

```
==============================================================
   WELCOME TO SUNRISE HOTEL - BOOKING MANAGEMENT SYSTEM
==============================================================

MAIN MENU
  1. Rooms
  2. Guests
  3. Reservations
  4. Check-In / Check-Out
  5. Reports
  0. Exit
Choose: 3

--- RESERVATIONS ---
  1. Check room availability
  2. Create booking
  ...
Choose: 2
Guest ID (e.g. G001): G001
Guest: Ravi Kumar
Check-in  (YYYY-MM-DD): 2026-12-10
Check-out (YYYY-MM-DD): 2026-12-13
Room number to book: 102
SUCCESS: Booking B006 created. Estimated bill: Rs.6720.00
```

> 💡 Add your own screenshots here: create a `screenshots/` folder and use `![Menu](screenshots/menu.png)`.

---

## 🏗️ Architecture

The project follows **separation of concerns**. Each file has one job:

```
          ┌──────────────┐
          │   main.py    │   User interface (menus, input, print)
          └──────┬───────┘
                 │ calls
          ┌──────▼───────┐
          │   hotel.py   │   The "brain": all business rules
          └──────┬───────┘
     ┌───────────┼────────────┐
┌────▼─────┐ ┌───▼──────┐ ┌───▼───────┐
│models.py │ │validators│ │ storage.py│
│ objects  │ │ .py      │ │ CSV files │
└──────────┘ └──────────┘ └───────────┘
```

`main.py` never decides rules and `hotel.py` never prints menus. Because of this, the console could be replaced by a GUI or web app without rewriting the logic, and the rules can be tested without the UI.

---

## 📁 Project Structure

```
hotel-booking-system/
├── main.py          # Menu / user interface only
├── hotel.py         # Hotel class: all business rules
├── models.py        # Guest, Room (+ subclasses), Booking
├── validators.py    # Input validation + HotelError exception
├── storage.py       # CsvStorage: read/write CSV files
├── seed_data.py     # Generates sample data
├── test_hotel.py    # 15 automated test cases
├── README.md
├── .gitignore
└── data/            # guests.csv, rooms.csv, bookings.csv (auto-created)
```

| File | Responsibility |
|------|----------------|
| `main.py` | Menu structure (`SUBMENUS` dictionary), asks for input, calls `Hotel`, prints results. Catches `HotelError` and shows `ERROR: ...` instead of crashing. |
| `hotel.py` | Holds three dictionaries (`_guests`, `_rooms`, `_bookings`). Loads from CSV at startup and saves after every change. Contains availability, cancellation, check-in/out, billing and reports. |
| `models.py` | `Guest`, `Room`, `StandardRoom`, `DeluxeRoom`, `SuiteRoom`, `Booking`, plus the `create_room()` factory. Each class converts to/from a CSV row. |
| `validators.py` | Pure functions that return a cleaned value or raise `HotelError` with a friendly message. |
| `storage.py` | `CsvStorage.load()` and `.save()`. Saving writes a `.tmp` file first, then replaces the real file, so a crash cannot leave a half-written file. |
| `seed_data.py` | Deletes old CSVs and creates sample rooms, guests and bookings. |
| `test_hotel.py` | 15 unit tests, each using a temporary folder so real data is never touched. |

---

## ⚙️ How It Works

### Booking status flow

```
Booked ──► Checked-In ──► Checked-Out
   │
   └────► Cancelled
```

Only `Booked` and `Checked-In` are **active** and block a room. `Cancelled` and `Checked-Out` never block availability.

### Overlap check (prevents double booking)

Stays are treated as `[check_in, check_out)`. Two stays clash if:

```
new_check_in < old_check_out   AND   new_check_out > old_check_in
```

Example: existing booking is Dec 10 → Dec 13
- New Dec 12 → Dec 15 → **clash** (rejected)
- New Dec 13 → Dec 15 → **allowed** (same-day turnover)

### ID generation

`_next_id("B", ids)` finds the highest existing number and adds 1, giving `B001`, `B002`, ... and `G001`, `G002`, ...

### Room status is derived

Room status is not trusted from the CSV. At startup `_refresh_room_status()` marks a room `Occupied` only if a booking for it is `Checked-In`.

### What happens when you create a booking

1. Reservations → Create booking.
2. `main.py` asks for the guest ID; `hotel.get_guest()` confirms the guest exists.
3. You enter dates; `parse_date()` converts text to date objects.
4. `hotel.available_rooms()` validates the range and checks every room for overlaps; free rooms are listed.
5. You choose a room; `hotel.create_booking()` re-checks guest, room, dates and overlap, creates a `Booking` with a new ID, stores it and calls `_save_all()`.
6. `main.py` prints the estimated bill.

If anything fails, a `HotelError` is raised and the menu prints `ERROR: ...` without crashing.

---

## 📏 Business Rules

1. Room numbers, guest IDs and booking IDs are unique. IDs are auto-generated. Phone numbers are unique per guest.
2. Check-out must be after check-in; check-in cannot be in the past; dates must be valid `YYYY-MM-DD`.
3. A room cannot have overlapping **active** bookings. Same-day turnover is allowed.
4. `Cancelled` and `Checked-Out` bookings never block availability.
5. Only `Booked` can be cancelled; only `Booked` can be checked in; only `Checked-In` can be checked out.
6. A room that is still occupied cannot be checked into by another booking.

**Validation rules**

| Field | Rule |
|-------|------|
| Name | At least 2 characters; letters, space, `.` `'` `-` only |
| Phone | Exactly 10 digits |
| Email | Standard `name@domain.ext` format |
| Price | Number greater than zero |
| Room number | 1 to 4 digits |
| Room type | `Standard`, `Deluxe` or `Suite` |

---

## 💰 Billing Rule

```
subtotal = nights × price_per_night          (nights = check_out − check_in)
discount = subtotal × long-stay discount     (depends on room type)
GST      = (subtotal − discount) × 12%
TOTAL    = subtotal − discount + GST
```

| Room type | Long-stay discount |
|-----------|--------------------|
| Standard  | None |
| Deluxe    | 5% for 5+ nights |
| Suite     | 5% for 3-6 nights, 10% for 7+ nights |

**Example 1:** Standard, Rs.2000, 3 nights → 6000 + 720 GST = **Rs.6720**

**Example 2:** Suite, Rs.6000, 7 nights

```
subtotal = 7 × 6000        = 42000
discount = 10% of 42000    =  4200
taxable  = 42000 − 4200    = 37800
GST 12%  = 37800 × 0.12    =  4536
TOTAL                      = 42336
```

---

## 🗂️ CSV File Formats

The first line of each file is a header. Dates use `YYYY-MM-DD`.

| File | Columns |
|------|---------|
| `guests.csv` | `guest_id,name,phone,email` |
| `rooms.csv` | `room_number,room_type,price_per_night,status` |
| `bookings.csv` | `booking_id,guest_id,room_number,check_in,check_out,status` |

Booking status values: `Booked`, `Checked-In`, `Checked-Out`, `Cancelled`.

---

## 🧱 OOP Concepts Used

| Concept | Where it is used |
|---------|------------------|
| **Encapsulation** | Private attributes (`_name`) exposed through `@property`; status setters validate values |
| **Inheritance** | `StandardRoom`, `DeluxeRoom`, `SuiteRoom` extend `Room` |
| **Polymorphism** | Each subclass overrides `discount_rate()`, so `room.calculate_bill()` differs per type with no `if/else` on room type |
| **Composition** | `Hotel` holds dictionaries of `Guest`, `Room` and `Booking` objects |
| **Factory function** | `create_room()` returns the correct `Room` subclass |
| **Custom exception** | `HotelError` for expected validation / business-rule failures |
| **Separation of concerns** | UI, logic, validation, storage and models in separate files |

**Collections used:** `dict` (guests, rooms, bookings), `list` (reports, rows), `tuple` (status constants), `set` (occupied room numbers).

---

## 🧪 Test Cases

Run with `python -m unittest -v test_hotel` (expected: `Ran 15 tests ... OK`).

| # | Test | Type | Expected |
|---|------|------|----------|
| 1 | Book room for valid dates | Valid | B001 created, 3 nights |
| 2 | Book same room, overlapping dates | Invalid | Rejected |
| 3 | Book room starting on previous guest's check-out day | Boundary | Accepted |
| 4 | Cancel booking, then rebook same dates | Valid | Room free, rebook works |
| 5 | Check-out equal to / before check-in | Boundary / Invalid | Rejected |
| 6 | Bad dates: `10-12-2026`, `2026-13-01`, `2026-02-30`, `abc`, empty | Invalid | Rejected |
| 7 | Check-in in the past | Boundary | Rejected |
| 8 | Unknown guest / room / booking ID | Missing records | Clear error |
| 9 | Duplicate room number / duplicate phone | Invalid | Rejected |
| 10 | Bad phone, email, room type, negative / text price | Invalid | Rejected |
| 11 | Check-in then check-out; final bill | Valid | Rs.6720, room Available |
| 12 | Suite 7 nights bill (10% discount) | Valid | Rs.42336 |
| 13 | Cancel after check-in, check-out before check-in, double check-in | Invalid | Rejected |
| 14 | Close and reopen program | Persistence | All data and availability intact |
| 15 | Search guests + reports (arrivals, occupied, history) | Valid | Correct results |

---

## 💾 Demonstrating Persistence

1. Run `python main.py`, create a booking, choose `0` to exit.
2. Run `python main.py` again → Reservations → List all bookings. The booking is still there.
3. Open `data/bookings.csv` to see the saved record.

---

## ⚠️ Limitations & Future Work

**Current limitations**
- Single user; no login and no concurrent access
- CSV storage is not suited to large data
- A manually corrupted CSV file can stop the program at startup
- Check-in on a date other than the booked date only shows a warning in the menu
- `seed_data.py` uses fixed December 2026 dates

**Possible improvements**
- Cancellation fee policy
- Revenue and occupancy reports
- Edit guest details / room price, delete room
- Extra services (meals, laundry) added to the bill
- Admin login with hashed passwords (`hashlib`)
- Tkinter GUI, or SQLite database (only `storage.py` and the load/save methods would change)
- Web version using Flask or FastAPI

---

## 👤 Author

K.KAMAKSHI
GitHub: [kamakshikosuru03-hub]()

## 📄 License

Created for educational purposes. Add an open-source license (for example MIT) if you want others to reuse it.
