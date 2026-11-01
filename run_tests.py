"""
Laboratory Activity 37 - Unit Testing

Runs every unit test and saves the results to unit_test_results.txt
(the "Unit test results" deliverable). Your real database is not used.

    python run_tests.py
"""
import glob
import subprocess
import sys
from datetime import datetime

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-v", "--tb=short", "-p", "no:cacheprovider",
     *sorted(glob.glob("tests/test_0*.py"))],          # unit tests only (Lab 38 has its own runner)
    capture_output=True, text=True,
)
output = result.stdout + result.stderr
header = (
    "SALON MANAGEMENT SYSTEM - UNIT TEST RESULTS\n"
    f"Run on: {datetime.now():%Y-%m-%d %H:%M}\n"
    "Components: Login, Customer registration, Service registration, Staff registration,\n"
    "            Appointment creation, Billing, Payment, Reports\n"
    + "=" * 78 + "\n"
)
with open("unit_test_results.txt", "w", encoding="utf-8") as f:
    f.write(header + output)

print(output)
print("Saved to unit_test_results.txt")
sys.exit(result.returncode)
