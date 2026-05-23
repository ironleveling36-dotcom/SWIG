# 🍊 Swiggy Offer Bot

Telegram bot that automates the Swiggy JSON offer process via headless browser automation.

## ✨ Features

- 📋 Accepts JSON session data from user
- ✅ Validates JSON format instantly
- 🤖 Automates login + offer process via Playwright
- 🔔 Real-time step updates while processing
- 🎉 Success notification with order details
- 📂 Task history per user
- 🛡 Admin panel

## 🚀 Deploy to Railway

### Step 1 – Push to GitHub
```bash
git init && git add . && git commit -m "init"
git remote add origin https://github.com/YOU/swiggy-offer-bot.git
git push -u origin main
```

### Step 2 – Create Railway Project
1. [railway.app](https://railway.app) → New Project → Deploy from GitHub
2. Select your repo

### Step 3 – Set Environment Variables
| Variable | Value |
|---|---|
| `BOT_TOKEN` | Your BotFather token |
| `ADMIN_IDS` | Your Telegram user ID |
| `BOT_NAME` | Swiggy Offer Bot |
| `HEADLESS` | true |
| `TASK_TIMEOUT_MIN` | 10 |

### Step 4 – Deploy
Railway auto-deploys on every push. Check Logs to confirm bot is running.

## 💻 Local Setup
```bash
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
# Fill in .env
python main.py
```

## 📁 Structure
```
swiggy-offer-bot/
├── main.py          # Entry point
├── config.py        # Settings
├── database.py      # SQLite ORM
├── browser.py       # Playwright automation
├── task_manager.py  # Background task runner
├── keyboards.py     # Inline keyboards
├── messages.py      # Message texts
├── middlewares.py   # Rate limit + register
├── utils.py         # Helpers
├── handlers/
│   ├── user.py      # User commands
│   └── admin.py     # Admin commands
├── requirements.txt
├── railway.toml
└── nixpacks.toml
```
