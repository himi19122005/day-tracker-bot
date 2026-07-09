import asyncio
import os
import csv
from datetime import datetime, timezone, timedelta, date
from telegram import Bot
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.environ["CHECKIN_BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
CALENDAR_ID = os.environ["CALENDAR_ID"]

OFFSET_FILE = "last_offset.txt"
RATINGS_FILE = "ratings.csv"
CREDENTIALS_FILE = "credentials.json"

DHAKA_TZ = timezone(timedelta(hours=6))
SCOPES = ["https://www.googleapis.com/auth/calendar"]

NUM_EVENTS = 5

# Color mapping: day rating 1-10 → Google Calendar colorId
# If colors look wrong on your phone, let me know and we'll remap.
COLOR_MAP = {
    1: "11",  # Tomato  – red
    2: "6",   # Tangerine – orange
    3: "5",   # Banana  – yellow
    4: "2",   # Sage    – light green
    5: "10",  # Basil   – dark green
}


def get_color_id(rating: float) -> str:
    clamped = max(1, min(5, round(rating)))
    return COLOR_MAP[clamped]


def create_calendar_events(rating: float, target_date: date):
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    service = build("calendar", "v3", credentials=creds)
    color_id = get_color_id(rating)
    date_str = target_date.isoformat()

    for _ in range(NUM_EVENTS):
        event = {
            "summary": " ",
            "start": {"date": date_str},
            "end":   {"date": date_str},
            "colorId": color_id,
        }
        service.events().insert(calendarId=CALENDAR_ID, body=event).execute()

    print(f"Created {NUM_EVENTS} events for {date_str} — colorId {color_id} (rating {rating})")


async def main():
    # Read last offset
    offset = 0
    if os.path.exists(OFFSET_FILE):
        content = open(OFFSET_FILE).read().strip()
        if content:
            offset = int(content)

    # Fetch new updates
    async with Bot(token=BOT_TOKEN) as bot:
        updates = await bot.get_updates(offset=offset, timeout=10)

    if not updates:
        print("No new messages.")
        return

    # Collect numeric replies from your chat, in order
    numeric_replies = []
    for update in updates:
        msg = update.message
        if not msg:
            continue
        if str(msg.chat_id) != CHAT_ID:
            continue
        try:
            val = float(msg.text.strip())
            numeric_replies.append(val)
        except (ValueError, AttributeError):
            pass  # skip non-numeric messages

    if len(numeric_replies) < 2:
        print(f"Only got {len(numeric_replies)} numeric reply/replies — need 2. Will try again next run.")
    else:
        # First reply = day rating (1-10), second = work percentage (0-100)
        day_rating = numeric_replies[0]
        work_pct   = numeric_replies[1]

        # Clamp to valid ranges
        day_rating = max(1, min(5, day_rating))
        work_pct   = max(0, min(100, work_pct))

        # Yesterday's date (we ask at 10pm, collect at Fajr next morning)
        yesterday = (datetime.now(DHAKA_TZ) - timedelta(days=1)).date()

        # Save to CSV
        file_exists = os.path.exists(RATINGS_FILE)
        with open(RATINGS_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["date", "day_rating", "work_pct"])
            if not file_exists:
                writer.writeheader()
            writer.writerow({
                "date":       yesterday.isoformat(),
                "day_rating": day_rating,
                "work_pct":   work_pct,
            })

        print(f"Saved — date: {yesterday}, day_rating: {day_rating}, work_pct: {work_pct}%")

        # Color the calendar
        create_calendar_events(day_rating, yesterday)

    # Advance offset so we don't reprocess these messages
    with open(OFFSET_FILE, "w") as f:
        f.write(str(updates[-1].update_id + 1))


if __name__ == "__main__":
    asyncio.run(main())