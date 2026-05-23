"""All bot message texts."""

WELCOME = (
    "👋 <b>Welcome to {bot_name}!</b>\n\n"
    "This bot automates the Swiggy offer process for you.\n\n"
    "📋 <b>How to use:</b>\n"
    "1. Send /start\n"
    "2. Paste your Swiggy JSON session data\n"
    "3. Bot validates and processes it automatically\n"
    "4. You'll get a notification when done!\n\n"
    "➡️ Send your <b>JSON session data</b> to begin."
)

ASK_JSON = (
    "📋 <b>Paste Your JSON Session Data</b>\n\n"
    "Please paste your Swiggy JSON session data below.\n\n"
    "<i>It should look like:</i>\n"
    "<code>{\"key\": \"value\", ...}</code>"
)

VALIDATING = "🔍 <b>Validating JSON...</b>"

JSON_INVALID = (
    "❌ <b>Invalid JSON Format</b>\n\n"
    "The data you sent is not valid JSON.\n\n"
    "Please check and try again.\n"
    "Example: <code>{\"sid\": \"abc123\", ...}</code>"
)

JSON_VALID = (
    "✅ <b>JSON Validated!</b>\n\n"
    "Your session data looks good.\n"
    "🚀 Starting the automated process now...\n\n"
    "<i>Please wait, this may take a few minutes.</i>"
)

TASK_STARTED = (
    "⚙️ <b>Process Started</b>\n\n"
    "🔄 Logging in to Swiggy...\n"
    "📊 Task ID: <code>{task_id}</code>\n\n"
    "<i>I'll notify you when completed!</i>"
)

TASK_RUNNING = (
    "⏳ <b>Still Processing...</b>\n\n"
    "Step: {step}\n"
    "Elapsed: {elapsed}s\n\n"
    "<i>Please wait...</i>"
)

TASK_SUCCESS = (
    "🎉 <b>Offer Completed Successfully!</b>\n\n"
    "✅ <b>Status:</b> Success\n"
    "📦 <b>Details:</b>\n{details}\n\n"
    "⏱ <b>Completed in:</b> {elapsed}s\n"
    "🆔 <b>Task ID:</b> <code>{task_id}</code>"
)

TASK_FAILED = (
    "❌ <b>Process Failed</b>\n\n"
    "⚠️ <b>Reason:</b> {reason}\n\n"
    "Please try again with /start or /retry"
)

TASK_TIMEOUT = (
    "⏰ <b>Process Timed Out</b>\n\n"
    "The process took too long and was stopped.\n"
    "Please try again with /start"
)

TASK_ALREADY_RUNNING = (
    "⚠️ <b>Task Already Running</b>\n\n"
    "You already have an active process.\n"
    "Please wait for it to complete.\n\n"
    "Use /status to check progress."
)

STATUS_NO_TASK = (
    "ℹ️ <b>No Active Task</b>\n\n"
    "You don't have any running tasks.\n"
    "Use /start to begin."
)

STATUS_REPORT = (
    "📊 <b>Task Status</b>\n\n"
    "🆔 Task ID: <code>{task_id}</code>\n"
    "📌 Status: {status_emoji} <b>{status}</b>\n"
    "⏱ Started: {started}\n"
    "📝 Details: {result}"
)

HISTORY_EMPTY = "📂 <b>No task history found.</b>\n\nUse /start to run your first task."

HISTORY_HEADER = "📂 <b>Recent Tasks</b>\n\n"

CANCELLED = "🚫 <b>Task cancelled.</b> Use /start to begin again."

NOT_ADMIN = "⛔ You don't have permission."
RATE_LIMITED = "⏳ Slow down! Please wait a moment."

# Admin
ADMIN_WELCOME = "🛡 <b>Admin Panel</b>\n\nHello {name}!"
ADMIN_STATS = (
    "📊 <b>Bot Stats</b>\n\n"
    "👥 Total Users: <b>{users}</b>\n"
    "✅ Tasks Today: <b>{tasks}</b>"
)

STATUS_EMOJI = {
    "pending":  "🕐",
    "running":  "🔄",
    "success":  "✅",
    "failed":   "❌",
    "timeout":  "⏰",
    "cancelled":"🚫",
}
