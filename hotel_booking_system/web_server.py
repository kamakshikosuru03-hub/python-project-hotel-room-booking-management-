"""Serve the Hotel Room Booking static frontend and JSON API."""

import json
import mimetypes
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from api import HotelAPI
from hotel import Hotel
from storage import CSVStorage


class HotelRequestHandler(BaseHTTPRequestHandler):
    """Handle API and static-file requests for the hotel application."""

    hotel_api = None
    frontend_directory = None

    def _send_json(self, status, payload):
        """Send a UTF-8 JSON response."""
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _read_json_body(self):
        """Read and parse a JSON request body."""
        length_header = self.headers.get("Content-Length")
        if not length_header:
            raise json.JSONDecodeError("Empty request body", "", 0)
        try:
            length = int(length_header)
        except ValueError:
            raise json.JSONDecodeError("Invalid content length", "", 0)
        if length <= 0 or length > 1_048_576:
            raise json.JSONDecodeError("Invalid request body length", "", 0)
        raw_body = self.rfile.read(length)
        if not raw_body:
            raise json.JSONDecodeError("Empty request body", "", 0)
        return json.loads(raw_body.decode("utf-8"))

    def do_GET(self):
        """Serve API responses or static frontend files."""
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        if path.startswith("/api/"):
            status, payload = self.hotel_api.handle("GET", self.path)
            self._send_json(status, payload)
            return
        self._serve_static(path)

    def do_POST(self):
        """Serve JSON POST API requests."""
        parsed = urlsplit(self.path)
        if not parsed.path.startswith("/api/"):
            self._send_json(405, {"ok": False, "error": "Method not allowed."})
            return
        try:
            body = self._read_json_body()
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            self._send_json(400, {"ok": False, "error": "Invalid JSON body."})
            return
        status, payload = self.hotel_api.handle("POST", self.path, body)
        self._send_json(status, payload)

    def do_PUT(self):
        """Report unsupported write methods consistently."""
        self._send_json(405, {"ok": False, "error": "Method not allowed."})

    def do_DELETE(self):
        """Report unsupported write methods consistently."""
        self._send_json(405, {"ok": False, "error": "Method not allowed."})

    def do_PATCH(self):
        """Report unsupported write methods consistently."""
        self._send_json(405, {"ok": False, "error": "Method not allowed."})

    def _serve_static(self, path):
        """Resolve and serve a frontend file while blocking traversal."""
        if ".." in path.split("/"):
            self._send_json(404, {"ok": False, "error": "Invalid path."})
            return
        relative_path = path.lstrip("/")
        if relative_path == "":
            relative_path = "index.html"
        frontend_root = os.path.abspath(self.frontend_directory)
        file_path = os.path.abspath(os.path.join(frontend_root, relative_path))
        if os.path.commonpath((frontend_root, file_path)) != frontend_root:
            self._send_json(404, {"ok": False, "error": "Invalid path."})
            return
        if not os.path.isfile(file_path):
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        with open(file_path, "rb") as static_file:
            content = static_file.read()
        self.send_response(200)
        self.send_header("Content-Type", "{}{}".format(content_type, "; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format_string, *args):
        """Keep request logging concise."""
        print("{} - {}".format(self.address_string(), format_string % args))


def create_handler(hotel, lock, frontend_directory):
    """Create a request-handler class bound to the shared hotel and frontend."""
    bound_frontend_directory = frontend_directory
    bound_hotel_api = HotelAPI(hotel, lock)

    class BoundHotelRequestHandler(HotelRequestHandler):
        hotel_api = bound_hotel_api
        frontend_directory = bound_frontend_directory
    return BoundHotelRequestHandler


def main():
    """Start the hotel web server on loopback."""
    project_directory = os.path.dirname(os.path.abspath(__file__))
    frontend_directory = os.path.join(project_directory, "frontend")
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("ERROR: Port must be an integer.")
            return
    if port < 1 or port > 65535:
        print("ERROR: Port must be between 1 and 65535.")
        return

    hotel = Hotel(CSVStorage(os.path.join(project_directory, "data")))
    lock = threading.Lock()
    handler = create_handler(hotel, lock, frontend_directory)
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    print("Open http://127.0.0.1:{}".format(port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
