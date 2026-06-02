#This program times the execution of scraping, playing and voting
import os
from datetime import datetime, date
import time
import sys
from pathlib import Path
import subprocess

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def wait_until(hour: int, minute: int):
    while True:
        now = datetime.now()

        if now.hour > hour or (now.hour == hour and now.minute >= minute):
            return

        time.sleep(10)


def wait_until_tomorrow():
    today = date.today()

    while date.today() == today:
        time.sleep(60)


def run_voting_server_until(hour: int, minute: int):
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "voting.voting:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ],
        cwd=PROJECT_ROOT,
    )

    try:
        while True:
            now = datetime.now()

            if now.hour > hour or (now.hour == hour and now.minute >= minute):
                process.terminate()
                process.wait()
                return

            time.sleep(10)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()


def run_scraper_once_per_day(last_scraper_run: date | None):
    today = date.today()

    if last_scraper_run == today:
        return last_scraper_run

    import scraper.scraper
    scraper.scraper.main()

    return today


def main():
    last_scraper_run = None # datetime.today()

    start_hour = int(os.environ.get("START_HOUR", 10))
    start_minute = int(os.environ.get("START_MINUTE", 0))
    end_hour = int(os.environ.get("END_HOUR", 15))
    end_minute = int(os.environ.get("END_MINUTE", 59))

    while True:
        wait_until(start_hour, start_minute)

        run_voting_server_until(end_hour, end_minute)

        last_scraper_run = run_scraper_once_per_day(last_scraper_run)

        wait_until_tomorrow()


if __name__ == "__main__":
    main()