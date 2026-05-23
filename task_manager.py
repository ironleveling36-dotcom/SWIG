"""
Background task manager.
Each user gets one async task slot. Manages lifecycle + status push.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from aiogram import Bot

import config
import database
import messages
from browser import run_offer_process, OfferResult

logger = logging.getLogger(__name__)

# ── In-memory registry: user_id → running asyncio.Task ───────────────────────
_active_tasks: dict[int, asyncio.Task] = {}


def is_task_running(user_id: int) -> bool:
    task = _active_tasks.get(user_id)
    return task is not None and not task.done()


def cancel_user_task(user_id: int) -> bool:
    task = _active_tasks.get(user_id)
    if task and not task.done():
        task.cancel()
        _active_tasks.pop(user_id, None)
        return True
    return False


async def start_task(bot: Bot, user_id: int, json_data: dict) -> int:
    """
    Spawn a background asyncio task for the user.
    Returns task_id (DB row ID).
    """
    if is_task_running(user_id):
        return -1  # already running

    task_id = await database.log_task(user_id)
    task = asyncio.create_task(
        _run(bot, user_id, task_id, json_data),
        name=f"offer_task_{user_id}",
    )
    _active_tasks[user_id] = task
    return task_id


async def _run(bot: Bot, user_id: int, task_id: int, json_data: dict) -> None:
    """Internal coroutine — runs the browser automation and pushes updates."""
    start = time.time()
    await database.update_task(task_id, "running")

    # Build a step-callback that sends a Telegram message update
    last_step_msg_id: list[Optional[int]] = [None]

    async def on_step(step_text: str) -> None:
        elapsed = round(time.time() - start, 1)
        text = messages.TASK_RUNNING.format(step=step_text, elapsed=elapsed)
        try:
            if last_step_msg_id[0]:
                await bot.edit_message_text(
                    chat_id=user_id,
                    message_id=last_step_msg_id[0],
                    text=text,
                    parse_mode="HTML",
                )
            else:
                sent = await bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode="HTML",
                )
                last_step_msg_id[0] = sent.message_id
        except Exception as e:
            logger.warning(f"Step update failed: {e}")

    try:
        result: OfferResult = await asyncio.wait_for(
            run_offer_process(json_data, on_step),
            timeout=config.TASK_TIMEOUT_MIN * 60,
        )

        elapsed = round(time.time() - start, 1)

        if result.success:
            await database.update_task(task_id, "success", result.details)
            text = messages.TASK_SUCCESS.format(
                details=result.details or "No details.",
                elapsed=elapsed,
                task_id=task_id,
            )
        else:
            await database.update_task(task_id, "failed", result.message)
            text = messages.TASK_FAILED.format(reason=result.message)

    except asyncio.CancelledError:
        await database.update_task(task_id, "cancelled", "Cancelled by user")
        text = messages.CANCELLED
        logger.info(f"Task {task_id} cancelled for user {user_id}")

    except asyncio.TimeoutError:
        await database.update_task(task_id, "timeout", "Timed out")
        text = messages.TASK_TIMEOUT
        logger.warning(f"Task {task_id} timed out for user {user_id}")

    except Exception as e:
        await database.update_task(task_id, "failed", str(e)[:300])
        text = messages.TASK_FAILED.format(reason=str(e)[:200])
        logger.exception(f"Task {task_id} crashed: {e}")

    finally:
        _active_tasks.pop(user_id, None)

    # Delete the step update message (if still alive) and send final result
    try:
        if last_step_msg_id[0]:
            await bot.delete_message(chat_id=user_id, message_id=last_step_msg_id[0])
    except Exception:
        pass

    try:
        from keyboards import retry_kb, home_kb
        markup = retry_kb() if "failed" in text.lower() or "timeout" in text.lower() else home_kb()
        await bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode="HTML",
            reply_markup=markup,
        )
    except Exception as e:
        logger.error(f"Failed to send final result to {user_id}: {e}")
