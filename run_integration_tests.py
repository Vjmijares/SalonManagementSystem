"""
Laboratory Activity 38 - Integration Testing

Runs the integration tests (connected modules) and saves the results to
integration_test_results.txt. Your real database is not used.

    python run_integration_tests.py
"""
import glob
import subprocess
import sys
from datetime import datetime

files = sorted(glob.glob("tests/test_2*.py"))
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-v", "--tb=short", "-p", "no:cacheprovider", *files],
    capture_output=True, text=True,
)
output = result.stdout + result.stderr
header = (
    "EL KALBO SALON MANAGEMENT SYSTEM - INTEGRATION TEST RESULTS\n"
    f"Run on: {datetime.now():%Y-%m-%d %H:%M}\n"
    "Connections tested:\n"
    "  Customer -> Appointment            (test_21)\n"
    "  Staff -> Appointment               (test_22)\n"
    "  Service -> Appointment             (test_23)\n"
    "  Appointment -> Service Transaction (test_24)\n"
    "  Service -> Payment                 (test_25)\n"
    "  Payment -> Receipt -> History -> Reports (test_26)\n"
    + "=" * 78 + "\n"
)
with open("integration_test_results.txt", "w", encoding="utf-8") as f:
    f.write(header + output)

print(output)
print("Saved to integration_test_results.txt")
sys.exit(result.returncode)
