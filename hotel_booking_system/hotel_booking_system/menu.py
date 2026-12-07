"""Display the main menu and safely parse numeric selections."""


def display_main_menu():
    """Print the numbered hotel management menu."""
    print("\n========== HOTEL ROOM BOOKING SYSTEM ==========")
    print("1. Add room")
    print("2. List rooms")
    print("3. Register guest")
    print("4. Search guest")
    print("5. Check room availability")
    print("6. Create booking")
    print("7. Cancel booking")
    print("8. View bookings")
    print("9. Check-in guest")
    print("10. Check-out guest")
    print("11. Calculate bill")
    print("12. Reports")
    print("13. Exit")


def read_menu_choice(prompt, valid_choices):
    """Return a menu choice from the allowed values or reprompt."""
    while True:
        raw_choice = input(prompt).strip()
        try:
            choice = int(raw_choice)
        except ValueError:
            print("ERROR: Enter a valid menu number.")
            continue
        if choice not in valid_choices:
            print("ERROR: Choose one of the displayed menu numbers.")
            continue
        return choice
