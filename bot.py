COURSE = "425"
NETID = "tmkelleh"

"""
Login Analysis audit bot.

Run from the repo root:  python bot.py
Each part of the lab adds one more function to this script.
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
LOG_PATH = DATA_DIR / "login_log.csv.gz"
EMPLOYEE_PATH = DATA_DIR / "employee_data.csv"


def load_data():
    """Read both data files. Blank cells stay as missing (NaN), never 0."""
    log = pd.read_csv(LOG_PATH)  # pandas reads the .gz directly
    employees = pd.read_csv(EMPLOYEE_PATH)
    return log, employees


def main():
    log, employees = load_data()
    print(f"Course {COURSE}, NetID {NETID}")
    print(f"Loaded {len(log):,} login attempts and {len(employees):,} employees.")


if __name__ == "__main__":
    main()
