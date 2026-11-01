"""
Laboratory Activity 44 - Deploy the Salon Management System
Verify the deployed system from the outside, like a real user would.

    python verify_deployment.py                       (checks http://127.0.0.1:8000)
    python verify_deployment.py http://192.168.1.5:8000

Start the server first (python serve.py), then run this in a second terminal.
It checks that the system is reachable, then logs in as each role you type a
password for and confirms the role can open its own pages and is BLOCKED from
the others. Passwords are typed hidden and never saved.
Result: deployment_test_results.txt
"""
import getpass
import http.cookiejar
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")

PAGES = {
    "Customers": "/customers/", "Appointments": "/appointments/", "Services": "/services/",
    "Staff": "/staff/", "Reports": "/reports/daily", "Billing": "/billing/", "Payments": "/payments/",
    "Users": "/users",
}
ALLOWED = {
    "Administrator": set(PAGES),
    "Manager": {"Services", "Staff", "Reports"},
    "Receptionist": {"Customers", "Appointments"},
    "Staff": set(),
    "Cashier": {"Billing", "Payments"},
}
ACCOUNTS = [("Administrator", "admin"), ("Manager", "manager1"), ("Receptionist", "reception1"),
            ("Staff", "maria.santos"), ("Cashier", "cashier1")]

LOG, FAILS = [], []


def out(line=""):
    print(line)
    LOG.append(line)


def result(ok, message):
    out(f"  [{'PASS' if ok else 'FAIL'}] {message}")
    if not ok:
        FAILS.append(message)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def opener():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)


def get(op, path, data=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        r = op.open(BASE + path, data=body, timeout=15)
        return r.status, r.read().decode("utf-8", "replace"), r.headers.get("Location", "")
    except urllib.error.HTTPError as e:                 # 3xx (redirects not followed), 4xx, 5xx
        return e.code, e.read().decode("utf-8", "replace"), e.headers.get("Location", "")


def main():
    out("EL KALBO SALON MANAGEMENT SYSTEM - DEPLOYMENT TEST")
    out(f"Server: {BASE}    Tested on: {datetime.now():%Y-%m-%d %H:%M}")
    out("=" * 78)

    out("\nApplication")
    guest = opener()
    try:
        status, body, _ = get(guest, "/login")
    except urllib.error.URLError as e:
        result(False, f"Server not reachable at {BASE} ({e.reason}). Is python serve.py running?")
        return finish()
    result(status == 200 and "El Kalbo" in body, f"Login page opens (HTTP {status})")
    status, _, location = get(guest, "/customers/")
    result(status in (301, 302) and "/login" in location, "Pages are protected: not logged in -> sent to login")
    status, _, _ = get(guest, "/assets/css/theme.css")
    result(status == 200, f"Design (theme.css) loads (HTTP {status})")
    status, body, _ = get(guest, "/login", {"username": "admin", "password": "wrong-password-1"})
    result("Invalid username or password" in body, "Wrong password is refused")

    out("\nDatabase, user accounts and access permissions")
    out("  Type each account's password (hidden). Press Enter to skip an account.\n")
    tested = 0
    for role, default in ACCOUNTS:
        username = input(f"  {role} username [{default}]: ").strip() or default
        password = getpass.getpass(f"  {role} password: ")
        if not password:
            out(f"  - {role}: skipped")
            continue
        op = opener()
        status, body, location = get(op, "/login", {"username": username, "password": password})
        if status not in (301, 302):
            msg = re.search(r'flash-error">([^<]+)', body)
            result(False, f"{role} '{username}' could not log in" + (f": {msg.group(1)}" if msg else ""))
            continue
        tested += 1
        status, body, _ = get(op, "/")
        result(status == 200 and username in body, f"{role} '{username}' logged in; dashboard loads from the database")
        wrong = []
        for page, path in PAGES.items():
            code, _, loc = get(op, path)
            allowed = page in ALLOWED[role]
            ok = (code == 200) if allowed else (code == 403 or (code in (301, 302) and "/login" not in loc))
            if not ok:
                wrong.append(f"{page} ({code})")
        result(not wrong, f"{role} permissions correct: allowed {', '.join(sorted(ALLOWED[role])) or 'own pages only'}"
               + (f" - WRONG: {', '.join(wrong)}" if wrong else ""))
        get(op, "/logout")
    if tested == 0:
        result(False, "No account was tested - type at least the admin password")
    return finish()


def finish():
    out("\n" + "=" * 78)
    out(f"RESULT: {'PASSED - El Kalbo is deployed and working.' if not FAILS else f'FAILED - {len(FAILS)} problem(s) above.'}")
    with open("deployment_test_results.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")
    print("Saved to deployment_test_results.txt")


if __name__ == "__main__":
    main()
