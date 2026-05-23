import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
BOT_NAME: str  = os.getenv("BOT_NAME", "Swiggy Offer Bot")

_raw_admins = os.getenv("ADMIN_IDS", "")
ADMIN_IDS: list[int] = [
    int(x.strip()) for x in _raw_admins.split(",") if x.strip().isdigit()
]

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db")

TARGET_URL: str = os.getenv("TARGET_URL", "https://lookupinfo.in/swiggy/json.php")

# Playwright headless mode (True in production / Railway)
HEADLESS: bool = os.getenv("HEADLESS", "true").lower() == "true"

# How often (seconds) the status poller checks the background task
POLL_INTERVAL: int = int(os.getenv("POLL_INTERVAL", "5"))

# Max minutes to wait before marking as timeout
TASK_TIMEOUT_MIN: int = int(os.getenv("TASK_TIMEOUT_MIN", "10"))

RATE_LIMIT_SECONDS: int = int(os.getenv("RATE_LIMIT_SECONDS", "3"))
