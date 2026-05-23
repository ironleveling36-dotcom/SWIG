from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🚀 Start Process", callback_data="start_process"),
        InlineKeyboardButton(text="📊 My Status",     callback_data="my_status"),
    )
    builder.row(
        InlineKeyboardButton(text="📂 History",       callback_data="history"),
        InlineKeyboardButton(text="❓ Help",           callback_data="help"),
    )
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🚫 Cancel", callback_data="cancel_task"))
    return builder.as_markup()


def retry_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔁 Try Again", callback_data="start_process"),
        InlineKeyboardButton(text="🏠 Home",      callback_data="go_home"),
    )
    return builder.as_markup()


def home_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🏠 Home", callback_data="go_home"))
    return builder.as_markup()


def confirm_json_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Confirm & Run", callback_data="confirm_json"),
        InlineKeyboardButton(text="❌ Cancel",        callback_data="cancel_task"),
    )
    return builder.as_markup()


def admin_panel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Stats",       callback_data="adm_stats"),
        InlineKeyboardButton(text="🚫 Block User",  callback_data="adm_block"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Close",       callback_data="adm_close"),
    )
    return builder.as_markup()
