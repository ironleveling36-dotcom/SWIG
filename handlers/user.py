"""
User handlers:
  /start  – welcome
  /run    – ask for JSON
  /status – check active task
  /cancel – cancel task
  /history – recent tasks
  Inline callbacks for menu
"""
from __future__ import annotations
import json
import logging
import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import config
import database
import keyboards
import messages
import task_manager

logger = logging.getLogger(__name__)
router = Router(name="user")


class UserState(StatesGroup):
    waiting_json = State()


# ── /start ────────────────────────────────────────────────────────────────────
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        messages.WELCOME.format(bot_name=config.BOT_NAME),
        reply_markup=keyboards.main_menu_kb(),
        parse_mode="HTML",
    )


# ── /run — ask for JSON ───────────────────────────────────────────────────────
@router.message(Command("run"))
async def cmd_run(message: Message, state: FSMContext) -> None:
    if task_manager.is_task_running(message.from_user.id):
        await message.answer(messages.TASK_ALREADY_RUNNING, parse_mode="HTML")
        return
    await state.set_state(UserState.waiting_json)
    await message.answer(messages.ASK_JSON, parse_mode="HTML", reply_markup=keyboards.cancel_kb())


# ── /status ───────────────────────────────────────────────────────────────────
@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    tasks = await database.get_user_tasks(message.from_user.id, limit=1)
    if not tasks:
        await message.answer(messages.STATUS_NO_TASK, parse_mode="HTML")
        return
    t = tasks[0]
    started = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t.created_at))
    status_emoji = messages.STATUS_EMOJI.get(t.status, "❓")
    await message.answer(
        messages.STATUS_REPORT.format(
            task_id=t.id,
            status_emoji=status_emoji,
            status=t.status.upper(),
            started=started,
            result=t.result or "—",
        ),
        parse_mode="HTML",
        reply_markup=keyboards.home_kb(),
    )


# ── /cancel ───────────────────────────────────────────────────────────────────
@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    cancelled = task_manager.cancel_user_task(message.from_user.id)
    if cancelled:
        await message.answer(messages.CANCELLED, parse_mode="HTML", reply_markup=keyboards.home_kb())
    else:
        await message.answer("ℹ️ No active task to cancel.", reply_markup=keyboards.home_kb())


# ── /history ──────────────────────────────────────────────────────────────────
@router.message(Command("history"))
async def cmd_history(message: Message) -> None:
    tasks = await database.get_user_tasks(message.from_user.id, limit=5)
    if not tasks:
        await message.answer(messages.HISTORY_EMPTY, parse_mode="HTML")
        return

    lines = [messages.HISTORY_HEADER]
    for t in tasks:
        started = time.strftime("%m/%d %H:%M", time.localtime(t.created_at))
        emoji = messages.STATUS_EMOJI.get(t.status, "❓")
        lines.append(f"{emoji} <b>Task #{t.id}</b> — {t.status.upper()} — {started}")
    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=keyboards.home_kb())


# ── JSON input handler ─────────────────────────────────────────────────────────
@router.message(UserState.waiting_json)
async def process_json_input(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("⚠️ Please send text (JSON data).")
        return

    # Validate JSON
    validating_msg = await message.answer(messages.VALIDATING, parse_mode="HTML")

    raw = message.text.strip()
    try:
        json_data = json.loads(raw)
        if not isinstance(json_data, dict):
            raise ValueError("JSON must be an object ({})")
    except (json.JSONDecodeError, ValueError) as e:
        await validating_msg.edit_text(
            messages.JSON_INVALID + f"\n\n<code>{str(e)[:100]}</code>",
            parse_mode="HTML",
            reply_markup=keyboards.cancel_kb(),
        )
        return

    await validating_msg.edit_text(messages.JSON_VALID, parse_mode="HTML")
    await state.clear()

    # Store JSON in FSM for confirm step
    await state.update_data(json_data=json_data)

    # Show preview of keys and confirm button
    keys_preview = ", ".join(list(json_data.keys())[:8])
    await message.answer(
        f"📋 <b>JSON Keys Found:</b> <code>{keys_preview}</code>\n\n"
        f"Ready to start the automated process?",
        parse_mode="HTML",
        reply_markup=keyboards.confirm_json_kb(),
    )


# ── Callbacks ─────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "start_process")
async def cb_start_process(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    if task_manager.is_task_running(call.from_user.id):
        await call.answer(messages.TASK_ALREADY_RUNNING, show_alert=True)
        return
    await state.set_state(UserState.waiting_json)
    await call.message.edit_text(
        messages.ASK_JSON,
        parse_mode="HTML",
        reply_markup=keyboards.cancel_kb(),
    )


@router.callback_query(F.data == "confirm_json")
async def cb_confirm_json(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    data = await state.get_data()
    json_data = data.get("json_data")

    if not json_data:
        await call.message.edit_text(
            "⚠️ Session expired. Please send your JSON again.",
            reply_markup=keyboards.home_kb(),
            parse_mode="HTML",
        )
        return

    await state.clear()

    if task_manager.is_task_running(call.from_user.id):
        await call.answer(messages.TASK_ALREADY_RUNNING, show_alert=True)
        return

    task_id = await task_manager.start_task(call.bot, call.from_user.id, json_data)

    await call.message.edit_text(
        messages.TASK_STARTED.format(task_id=task_id),
        parse_mode="HTML",
        reply_markup=keyboards.cancel_kb(),
    )


@router.callback_query(F.data == "my_status")
async def cb_my_status(call: CallbackQuery) -> None:
    await call.answer()
    tasks = await database.get_user_tasks(call.from_user.id, limit=1)
    if not tasks:
        await call.message.edit_text(messages.STATUS_NO_TASK, parse_mode="HTML", reply_markup=keyboards.home_kb())
        return
    t = tasks[0]
    started = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t.created_at))
    status_emoji = messages.STATUS_EMOJI.get(t.status, "❓")
    await call.message.edit_text(
        messages.STATUS_REPORT.format(
            task_id=t.id,
            status_emoji=status_emoji,
            status=t.status.upper(),
            started=started,
            result=t.result or "—",
        ),
        parse_mode="HTML",
        reply_markup=keyboards.home_kb(),
    )


@router.callback_query(F.data == "cancel_task")
async def cb_cancel_task(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    await state.clear()
    task_manager.cancel_user_task(call.from_user.id)
    await call.message.edit_text(
        messages.CANCELLED,
        parse_mode="HTML",
        reply_markup=keyboards.home_kb(),
    )


@router.callback_query(F.data == "history")
async def cb_history(call: CallbackQuery) -> None:
    await call.answer()
    tasks = await database.get_user_tasks(call.from_user.id, limit=5)
    if not tasks:
        await call.message.edit_text(messages.HISTORY_EMPTY, parse_mode="HTML", reply_markup=keyboards.home_kb())
        return
    lines = [messages.HISTORY_HEADER]
    for t in tasks:
        started = time.strftime("%m/%d %H:%M", time.localtime(t.created_at))
        emoji = messages.STATUS_EMOJI.get(t.status, "❓")
        lines.append(f"{emoji} <b>Task #{t.id}</b> — {t.status.upper()} — {started}")
    await call.message.edit_text("\n".join(lines), parse_mode="HTML", reply_markup=keyboards.home_kb())


@router.callback_query(F.data == "go_home")
async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    await state.clear()
    await call.message.edit_text(
        messages.WELCOME.format(bot_name=config.BOT_NAME),
        reply_markup=keyboards.main_menu_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "help")
async def cb_help(call: CallbackQuery) -> None:
    await call.answer()
    help_text = (
        "❓ <b>Help</b>\n\n"
        "<b>Commands:</b>\n"
        "/start – Main menu\n"
        "/run – Start a new process\n"
        "/status – Check current task status\n"
        "/cancel – Cancel running task\n"
        "/history – View recent tasks\n\n"
        "<b>How it works:</b>\n"
        "1. Send your Swiggy JSON session\n"
        "2. Bot logs in automatically\n"
        "3. Offer is processed in background\n"
        "4. You receive a notification when done!"
    )
    await call.message.edit_text(help_text, parse_mode="HTML", reply_markup=keyboards.home_kb())
