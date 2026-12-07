# Manual and Automated Test Cases

| ID | Description | Input | Expected Result |
|---|---|---|---|
| TC01 | Create a valid booking | Existing guest and room; future check-in and later check-out | Booking is created with the next `B###` ID and saved |
| TC02 | Reject overlapping active booking | Same room and overlapping dates as a Booked or Checked-In reservation | Booking is rejected and existing reservation remains unchanged |
| TC03 | Allow adjacent date booking | First booking checks out on the second booking's check-in date | Both bookings are accepted |
| TC04 | Reject equal check-in and check-out | `2027-05-10` to `2027-05-10` | Clear validation error; no booking saved |
| TC05 | Reject invalid date format | `05/10/2027` | Prompt repeats until `YYYY-MM-DD` input is given |
| TC06 | Reject past check-in | Check-in earlier than today's date | Booking is rejected |
| TC07 | Cancel and release a reservation | Cancel a `Booked` booking and query its room for the same dates | Status becomes `Cancelled`; room is available |
| TC08 | Cancel and rebook | Cancel a booking and create another booking for the same room and dates | Replacement booking succeeds |
| TC09 | Check in without an existing booking | Unknown booking ID | Clear missing-booking error; no state changes |
| TC10 | Check out before check-in | Call check-out while booking status is `Booked` | Clear status error; booking remains `Booked` |
| TC11 | Verify check-out final bill | Standard room at $100/night, seven nights | Subtotal $700.00, discount $35.00, tax $66.50, total $731.50 |
| TC12 | Reject duplicate room number | Add a room number already in use | Clear duplicate-number error; original room remains |
| TC13 | Handle missing guest or booking ID | Unknown guest ID when booking or unknown booking ID when checking in | Clear error; no booking or status change |
| TC14 | Reject invalid phone and email | Phone `12345`; email `not-an-email` | Validation rejects each value and prompts again |
| TC15 | Reject negative room price | Add a room with price `-25` | Validation rejects the price |
| TC16 | Preserve records after restart | Save guest, room, and booking; construct a new `Hotel` using the same CSV directory | New instance loads all saved records and booking dates/status |
| TC17 | Skip a corrupt CSV row | Add a malformed row to a data file and start the application | Warning is printed; other valid rows load normally |
| TC18 | Cancelled and checked-out records do not block | Query dates matching a Cancelled or Checked-Out reservation | Room is returned as available |
