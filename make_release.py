"""
Laboratory Activity 43 - Prepare the System for Deployment
Step: Prepare installation files

    python make_release.py

Builds release/ElKalbo_v1.0_<date>.zip - everything needed to install El Kalbo
on another computer or server, without the things that must not travel:
your venv, .env (passwords), logs, backups, test results and caches.
"""
import os
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
VERSION = "1.0"

SKIP_DIRS = {"venv", "env", ".venv", "__pycache__", ".git", ".idea", ".vscode", "logs", "backups",
             "release", ".pytest_cache", "node_modules"}
SKIP_FILES = {".env", "unit_test_results.txt", "integration_test_results.txt", "e2e_test_results.txt",
              "deployment_readiness_report.txt", "test.txt"}
SKIP_ENDINGS = (".pyc", ".dump", ".zip", ".log")


def main():
    os.makedirs(os.path.join(ROOT, "release"), exist_ok=True)
    name = f"ElKalbo_v{VERSION}_{datetime.now():%Y-%m-%d}.zip"
    target = os.path.join(ROOT, "release", name)
    count = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in files:
                if f in SKIP_FILES or f.endswith(SKIP_ENDINGS):
                    continue
                full = os.path.join(folder, f)
                z.write(full, os.path.join("ElKalbo", os.path.relpath(full, ROOT)))
                count += 1
    print(f"Release package: release/{name}")
    print(f"{count} files, {os.path.getsize(target) / 1024:,.0f} KB")
    print("Left out: venv, .env, logs, backups, caches and test results.")


if __name__ == "__main__":
    main()
