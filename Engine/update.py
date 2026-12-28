import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

NEW_YORK = ZoneInfo("America/New_York")
SCRIPTS = ["curve.py", "data.py", "load_data.py"]


def next_update(now):
    target = now.replace(hour=18, minute=30, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    while target.weekday() >= 5:
        target += timedelta(days=1)
    return target


def update():
    for script in SCRIPTS:
        subprocess.run([sys.executable, script], check=True)


if __name__ == "__main__":
    while True:
        try:
            update()
            print("Update finished.")
        except subprocess.CalledProcessError as error:
            print(f"Update failed, keeping the old data: {error}")
        target = next_update(datetime.now(NEW_YORK))
        print("Next update:", target.strftime("%A %B %d, %I:%M %p New York time"))
        while datetime.now(NEW_YORK) < target:
            time.sleep(60)
