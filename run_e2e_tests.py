"""
Laboratory Activity 39 - End-to-End System Testing

Runs the complete salon transaction (register -> book -> arrive -> service ->
pay -> receipt -> reports) and saves the step-by-step result to
e2e_test_results.txt. Your real database is not used.

    python run_e2e_tests.py
"""
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-v", "--tb=short", "-p", "no:cacheprovider",
     "tests/test_31_end_to_end.py"],
    capture_output=True, text=True,
)
output = result.stdout + result.stderr

if result.returncode == 0:
    with open("e2e_test_results.txt", encoding="utf-8") as f:
        report = f.read()
else:
    report = "EL KALBO - END-TO-END TEST RESULT\nRESULT: FAILED - see the details below.\n\n"

with open("e2e_test_results.txt", "w", encoding="utf-8") as f:
    f.write(report + "\n\nTest runner output\n" + "=" * 100 + "\n" + output)

print(report)
print(output.strip().splitlines()[-1] if output.strip() else "")
print("Saved to e2e_test_results.txt")
sys.exit(result.returncode)
