#This program playes voted song
import time
import urllib.request
import urllib.error
import json
from datetime import datetime, timezone

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


CURRENTLY_PLAYING_URL = "http://localhost:8000/currently_playing"
REQUEST_INTERVAL_SECONDS = 5
PAGE_LOAD_TIMEOUT_SECONDS = 30
PLAY_BUTTON_TIMEOUT_SECONDS = 20


def fetch_currently_playing() -> dict | None:
    try:
        with urllib.request.urlopen(CURRENTLY_PLAYING_URL, timeout=10) as response:
            if response.status != 200:
                print(f"Unexpected response status: {response.status}")
                return None

            return json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        print(f"Could not request currently playing song: {error}")
    except json.JSONDecodeError as error:
        print(f"Could not decode currently playing JSON: {error}")

    return None


def parse_start_time(value: str) -> datetime | None:
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def seconds_until_song_ends(song: dict) -> int:
    duration_seconds = int(song.get("duration_seconds", 0))
    start_time = parse_start_time(song.get("start_time", ""))

    if start_time is None:
        return duration_seconds

    elapsed_seconds = int((datetime.now(timezone.utc) - start_time).total_seconds())
    remaining_seconds = duration_seconds - elapsed_seconds

    return min(max(remaining_seconds, 0), duration_seconds)


def create_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--user-data-dir=./chrome-profile")
    options.add_argument("--autoplay-policy=no-user-gesture-required")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT_SECONDS)

    return driver

def click_play_button(driver: webdriver.Chrome) -> bool:
    wait = WebDriverWait(driver, PLAY_BUTTON_TIMEOUT_SECONDS)

    selectors = [
        (By.CSS_SELECTOR, "[data-testid='play-button']"),
        (By.CSS_SELECTOR, "[data-testid='control-button-playpause']"),
        (By.CSS_SELECTOR, "button[aria-label='Play']"),
        (By.CSS_SELECTOR, "button[title='Play']"),
        (By.XPATH, "//button[contains(@aria-label, 'Play')]"),
        (By.XPATH, "//button[.//*[name()='svg' and contains(@aria-label, 'Play')]]"),
    ]

    for selector in selectors:
        try:
            button = wait.until(EC.element_to_be_clickable(selector))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
            time.sleep(0.5)
            button.click()
            return True
        except TimeoutException:
            continue
        except WebDriverException as error:
            print(f"Could not click play button with selector {selector}: {error}")

    return False


def play_song(driver: webdriver.Chrome, song: dict) -> None:
    link = song.get("link")
    if not link:
        print("Song JSON does not contain a Spotify link.")
        return

    song_name = song.get("name", "Unknown song")
    artists = ", ".join(song.get("artists", []))
    remaining_seconds = seconds_until_song_ends(song)

    if remaining_seconds <= 0:
        print(f"Skipping '{song_name}' because it has already ended.")
        return

    print(f"Opening: {song_name} - {artists}")
    driver.get(link)

    """if click_play_button(driver):
        print(f"Playing for {remaining_seconds} seconds.")
        time.sleep(remaining_seconds)
    else:
        print("Could not find the Spotify play button.")
        time.sleep(REQUEST_INTERVAL_SECONDS)
    """

def main() -> None:
    driver = create_driver()
    last_song_id = None

    try:
        while True:
            song = fetch_currently_playing()

            if not song:
                time.sleep(REQUEST_INTERVAL_SECONDS)
                continue

            song_id = song.get("id")

            if song_id == last_song_id:
                time.sleep(REQUEST_INTERVAL_SECONDS)
                continue

            last_song_id = song_id
            play_song(driver, song)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()