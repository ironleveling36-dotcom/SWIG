"""
Playwright browser automation engine.

CORRECT ORDER:
  1. Open target URL
  2. Wait for page to fully load
  3. Dismiss popup ("Got It") if it appears  ← FIXED: moved BEFORE login
  4. Paste JSON into input box
  5. Click "Login with JSON"
  6. Wait for next page / post-login state
  7. Dismiss any post-login popup
  8. Start offer process (click offer/claim button)
  9. Monitor for success or error
 10. Return result
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import Callable, Awaitable

from playwright.async_api import (
    async_playwright,
    Page,
    Browser,
    BrowserContext,
    TimeoutError as PWTimeout,
)
import config

logger = logging.getLogger(__name__)

StepCallback = Callable[[str], Awaitable[None]]


@dataclass
class OfferResult:
    success: bool
    message: str
    details: str = ""
    elapsed: float = 0.0


# ── Helper: dismiss any visible popup ────────────────────────────────────────
async def _dismiss_popup(page: Page, timeout: int = 4000) -> bool:
    """
    Try to click any dismiss/got-it/close button.
    Returns True if a popup was found and dismissed.
    """
    popup_selectors = [
        "button:has-text('Got It')",
        "button:has-text('Got it')",
        "button:has-text('got it')",
        "button:has-text('OK')",
        "button:has-text('Ok')",
        "button:has-text('Okay')",
        "button:has-text('Close')",
        "button:has-text('Dismiss')",
        "button:has-text('Accept')",
        ".popup-close",
        ".modal-close",
        ".close-btn",
        "[data-dismiss='modal']",
        "[aria-label='Close']",
        ".btn-close",
    ]
    for selector in popup_selectors:
        try:
            btn = await page.wait_for_selector(selector, timeout=timeout)
            if btn and await btn.is_visible():
                await btn.click()
                logger.info(f"[popup] Dismissed with selector: {selector}")
                await asyncio.sleep(1)
                return True
        except PWTimeout:
            continue
        except Exception as e:
            logger.debug(f"[popup] selector={selector} err={e}")
            continue
    return False


# ── Helper: click a button from a list of selectors ──────────────────────────
async def _click_one(page: Page, selectors: list[str], label: str, timeout: int = 4000) -> bool:
    """Try each selector; click the first visible one. Returns True if clicked."""
    for selector in selectors:
        try:
            btn = await page.wait_for_selector(selector, timeout=timeout)
            if btn and await btn.is_visible():
                await btn.click()
                logger.info(f"[{label}] Clicked: {selector}")
                return True
        except PWTimeout:
            continue
        except Exception as e:
            logger.debug(f"[{label}] selector={selector} err={e}")
            continue

    # JS fallback — search all buttons by inner text
    js_texts = []
    for s in selectors:
        if ":has-text('" in s:
            text = s.split(":has-text('")[1].rstrip("')")
            js_texts.append(text.lower())

    if js_texts:
        clicked = await page.evaluate(
            """(texts) => {
                const btns = Array.from(document.querySelectorAll('button, input[type=submit], a.btn, a[role=button]'));
                for (const b of btns) {
                    const t = (b.innerText || b.value || '').toLowerCase().trim();
                    if (texts.some(tx => t.includes(tx))) {
                        b.click();
                        return true;
                    }
                }
                return false;
            }""",
            js_texts,
        )
        if clicked:
            logger.info(f"[{label}] Clicked via JS fallback")
            return True

    logger.warning(f"[{label}] Could not find/click any button")
    return False


# ── Helper: fill the JSON input ───────────────────────────────────────────────
async def _fill_json_input(page: Page, json_str: str) -> bool:
    """Find the JSON input/textarea and fill it. Returns True on success."""
    input_selectors = [
        "textarea",
        "#json_input",
        "#jsonInput",
        "input[name='json']",
        "input[name='jsonData']",
        "[placeholder*='json' i]",
        "[placeholder*='paste' i]",
        "[placeholder*='session' i]",
        "[placeholder*='data' i]",
        "input[type='text']",
    ]
    for selector in input_selectors:
        try:
            el = await page.wait_for_selector(selector, timeout=3000)
            if el and await el.is_visible():
                await el.click()
                await el.fill("")          # clear first
                await el.fill(json_str)
                logger.info(f"[json_input] Filled with selector: {selector}")
                return True
        except PWTimeout:
            continue
        except Exception as e:
            logger.debug(f"[json_input] selector={selector} err={e}")
            continue

    # JS fallback
    filled = await page.evaluate(
        """(jsonStr) => {
            const els = document.querySelectorAll('textarea, input[type=text]');
            if (els.length > 0) {
                els[0].focus();
                els[0].value = jsonStr;
                els[0].dispatchEvent(new Event('input', { bubbles: true }));
                els[0].dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }
            return false;
        }""",
        json_str,
    )
    if filled:
        logger.info("[json_input] Filled via JS fallback")
        return True

    logger.error("[json_input] Could not find any input element")
    return False


# ── Main automation function ──────────────────────────────────────────────────
async def run_offer_process(
    json_data: dict,
    on_step: StepCallback,
    task_timeout: int = config.TASK_TIMEOUT_MIN * 60,
) -> OfferResult:
    start_time = time.time()

    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(
            headless=config.HEADLESS,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-extensions",
                "--single-process",
            ],
        )
        context: BrowserContext = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page: Page = await context.new_page()

        try:

            # ── STEP 1: Open URL ───────────────────────────────────────────
            await on_step("🌐 Opening Swiggy portal...")
            logger.info(f"Navigating to {config.TARGET_URL}")
            await page.goto(config.TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

            # ── STEP 2: Dismiss popup BEFORE doing anything else ───────────
            # (popup appears right on page load on this site)
            await on_step("🔔 Checking for popup on page load...")
            dismissed = await _dismiss_popup(page, timeout=5000)
            if dismissed:
                logger.info("Popup dismissed on page load")
                await asyncio.sleep(1)
            else:
                logger.info("No popup found on page load — continuing")

            # ── STEP 3: Paste JSON into input ──────────────────────────────
            await on_step("📋 Pasting JSON session data...")
            json_str = json.dumps(json_data)
            filled = await _fill_json_input(page, json_str)
            if not filled:
                return OfferResult(
                    success=False,
                    message="Could not find JSON input field on the page.",
                    elapsed=round(time.time() - start_time, 1),
                )
            await asyncio.sleep(1)

            # ── STEP 4: Click "Login with JSON" ───────────────────────────
            await on_step("🔑 Clicking Login with JSON...")
            login_clicked = await _click_one(
                page,
                selectors=[
                    "button:has-text('Login with JSON')",
                    "button:has-text('Login With JSON')",
                    "button:has-text('Login')",
                    "button:has-text('Submit')",
                    "input[type='submit']",
                    "button[type='submit']",
                    "#login_btn",
                    ".login-btn",
                    "#submit_btn",
                ],
                label="login",
            )
            if not login_clicked:
                return OfferResult(
                    success=False,
                    message="Could not find the Login button on the page.",
                    elapsed=round(time.time() - start_time, 1),
                )

            # Wait for page to respond after login
            await asyncio.sleep(4)

            # ── STEP 5: Check for post-login popup ─────────────────────────
            await on_step("🔔 Checking for post-login popup...")
            dismissed2 = await _dismiss_popup(page, timeout=4000)
            if dismissed2:
                logger.info("Post-login popup dismissed")
                await asyncio.sleep(1)

            # ── STEP 6: Start offer process ────────────────────────────────
            await on_step("🎁 Starting offer process...")
            offer_clicked = await _click_one(
                page,
                selectors=[
                    "button:has-text('Start')",
                    "button:has-text('Claim Offer')",
                    "button:has-text('Claim')",
                    "button:has-text('Get Offer')",
                    "button:has-text('Apply Offer')",
                    "button:has-text('Apply')",
                    "button:has-text('Proceed')",
                    "button:has-text('Continue')",
                    "button:has-text('Next')",
                    "#start_offer",
                    "#claim_btn",
                    ".offer-btn",
                    ".claim-btn",
                ],
                label="offer",
            )
            if offer_clicked:
                await asyncio.sleep(3)
                # Dismiss any confirmation popup after clicking offer
                await _dismiss_popup(page, timeout=3000)
            else:
                logger.info("No offer button found — page may auto-process")

            # ── STEP 7: Monitor for success / error ────────────────────────
            await on_step("⏳ Monitoring for result...")

            success_indicators = [
                ".success", ".success-message", ".success-box",
                "#success_msg", "#successMsg",
            ]
            success_texts = [
                "success", "congratulations", "order placed",
                "offer applied", "completed", "done", "claimed",
            ]
            error_indicators = [
                ".error", ".error-message", ".error-box",
                "#error_msg", "#errorMsg", ".alert-danger",
            ]
            error_texts = [
                "invalid", "expired", "failed", "error",
                "something went wrong", "not valid",
            ]

            deadline = start_time + task_timeout
            found_success = False
            found_error   = False
            result_text   = ""
            error_text    = ""

            while time.time() < deadline:
                # Check CSS-class success indicators
                for sel in success_indicators:
                    try:
                        el = page.locator(sel).first
                        if await el.is_visible(timeout=1000):
                            result_text = (await el.inner_text()).strip()
                            found_success = True
                            logger.info(f"[success] selector={sel} text={result_text}")
                            break
                    except Exception:
                        pass

                if not found_success:
                    # Check page body text for success keywords
                    try:
                        body = (await page.inner_text("body")).lower()
                        for kw in success_texts:
                            if kw in body:
                                # Extract a short relevant snippet
                                idx = body.find(kw)
                                snippet = body[max(0, idx-30):idx+100].strip()
                                result_text = snippet
                                found_success = True
                                logger.info(f"[success] keyword={kw}")
                                break
                    except Exception:
                        pass

                if found_success:
                    break

                # Check CSS-class error indicators
                for sel in error_indicators:
                    try:
                        el = page.locator(sel).first
                        if await el.is_visible(timeout=1000):
                            error_text = (await el.inner_text()).strip()
                            found_error = True
                            logger.warning(f"[error] selector={sel} text={error_text}")
                            break
                    except Exception:
                        pass

                if not found_error:
                    # Check page body text for error keywords
                    try:
                        body = (await page.inner_text("body")).lower()
                        for kw in error_texts:
                            if kw in body:
                                idx = body.find(kw)
                                snippet = body[max(0, idx-30):idx+100].strip()
                                error_text = snippet
                                found_error = True
                                logger.warning(f"[error] keyword={kw}")
                                break
                    except Exception:
                        pass

                if found_error:
                    break

                await asyncio.sleep(config.POLL_INTERVAL)

            # ── Final result ───────────────────────────────────────────────
            elapsed = round(time.time() - start_time, 1)

            if found_success:
                try:
                    # Take a full-page text snapshot for details
                    full_text = await page.inner_text("body")
                    details = result_text or full_text[:600]
                except Exception:
                    details = result_text or "Offer completed."

                return OfferResult(
                    success=True,
                    message="Offer completed successfully!",
                    details=details[:600],
                    elapsed=elapsed,
                )

            if found_error:
                return OfferResult(
                    success=False,
                    message="Page returned an error",
                    details=error_text[:300],
                    elapsed=elapsed,
                )

            return OfferResult(
                success=False,
                message="Timed out — no result detected within time limit.",
                details="Try increasing TASK_TIMEOUT_MIN in settings.",
                elapsed=elapsed,
            )

        except Exception as e:
            elapsed = round(time.time() - start_time, 1)
            logger.exception(f"Browser automation crashed: {e}")
            return OfferResult(
                success=False,
                message=f"Automation error: {str(e)[:200]}",
                elapsed=elapsed,
            )

        finally:
            try:
                await context.close()
                await browser.close()
            except Exception:
                pass
