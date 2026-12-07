"""Launch the Tkinter frontend for the hotel booking system."""

import os
import tkinter as tk

from gui.app import HotelApp
from hotel import Hotel
from storage import CSVStorage


def main():
    """Create the backend and start the desktop application."""
    data_directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    hotel = Hotel(CSVStorage(data_directory))
    root = tk.Tk()
    HotelApp(root, hotel)
    root.mainloop()


if __name__ == "__main__":
    main()
