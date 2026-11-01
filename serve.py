"""
Laboratory Activity 44 - Deploy the Salon Management System

Runs El Kalbo on a real (production) web server - Waitress - so every
computer and phone on the same network (salon Wi-Fi, school lab LAN) can use it.

    python serve.py              (port 8000)
    python serve.py 8080         (another port)

`python app.py` is Flask's development server: fine while programming, but
single-user and not meant for a deployed system. Waitress handles many users
at once and works on Windows, macOS and Linux.
"""
import os
import socket
import sys

try:
    from waitress import serve
except ImportError:
    sys.exit("Waitress is not installed. Run:  pip install waitress")

from app import create_app


def lan_addresses():
    """IP addresses other devices can use to reach this computer."""
    found = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))                 # no data is sent; this only picks the network card
        found.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in found if not ip.startswith("127."))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8000))
    app = create_app()
    print("=" * 64)
    print(" El Kalbo Salon Management System - deployed server")
    print("=" * 64)
    print(f" On this computer:        http://127.0.0.1:{port}")
    for ip in lan_addresses():
        print(f" On other devices (Wi-Fi): http://{ip}:{port}")
    print(" Stop the server:         Ctrl+C")
    print("=" * 64)
    serve(app, host="0.0.0.0", port=port, threads=8)
