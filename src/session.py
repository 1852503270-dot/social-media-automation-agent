"""Browser session management with persistent login state.

Wraps DrissionPage (Chromium automation) with:
- a dedicated user-data directory so login survives restarts,
- anti-automation-flag hardening,
- human-like pauses between actions,
- login detection via session cookies or profile elements.

CLI check:
    python src/session.py        # prints whether the saved session is valid
"""
from __future__ import annotations

import random
import sys
import time

from config import (BROWSER_LANG, BROWSER_WINDOW, HOME_URL, LOGIN_WAIT_SECONDS,
                    PROFILE_DIR)


def human_pause(a: float = 1.0, b: float = 3.0) -> None:
    """Sleep for a randomized interval to mimic human pacing."""
    time.sleep(random.uniform(a, b))


def new_browser():
    """Start a Chromium session with a persistent, isolated profile."""
    from DrissionPage import ChromiumOptions, ChromiumPage

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    co = ChromiumOptions()
    co.set_user_data_path(str(PROFILE_DIR))   # login state persists here
    co.set_argument("--disable-blink-features=AutomationControlled")
    co.set_argument("--start-maximized")
    co.set_argument("--window-size", BROWSER_WINDOW)
    co.set_pref("intl.accept_languages", BROWSER_LANG)
    return ChromiumPage(co)


def is_logged_in(tab) -> bool:
    """Check login via session cookies first, then profile UI elements."""
    try:
        cookies = {c.get("name"): c.get("value") for c in tab.cookies()}
        if cookies.get("sessionid"):
            return True
    except Exception:
        pass
    for sel in ['.login-avatar', 'img[alt*="avatar" i]', '.avatar']:
        try:
            if tab.ele(sel, timeout=1):
                return True
        except Exception:
            pass
    return False


def ensure_login(page):
    """Return an authenticated tab, or raise RuntimeError so the caller can
    log and continue. The caller owns the browser lifecycle (page.quit())."""
    tab = page.latest_tab
    tab.get(HOME_URL)
    human_pause(2, 4)
    if is_logged_in(tab):
        return tab
    raise RuntimeError(
        "No valid session. Run first: python src/session.py --login")


def cmd_login() -> None:
    """Open the browser and wait for a manual QR-code login (max 12 min)."""
    page = new_browser()
    tab = page.latest_tab
    tab.get(HOME_URL)
    print("[login] Browser opened. Please scan the QR code in the window...")
    print("[login] The script exits automatically once logged in. Ctrl+C to abort.")
    try:
        for i in range(LOGIN_WAIT_SECONDS // 2):
            if is_logged_in(tab):
                print("[login] Logged in. Session saved to browser_profile/.")
                break
            if i % 6 == 3:  # refresh an expired QR code periodically
                try:
                    qr = tab.ele(
                        'xpath://*[contains(text(),"refresh") or contains(text(),"expired") '
                        'or contains(text(),"Refresh") or contains(text(),"Expired")]',
                        timeout=1)
                    if qr:
                        qr.click()
                        print("[login] QR expired, refreshed.")
                except Exception:
                    pass
            time.sleep(2)
        else:
            print("[login] Timed out waiting for login. Re-run with --login.")
    finally:
        try:
            page.quit()
        except Exception:
            pass


def cmd_check() -> None:
    page = new_browser()
    tab = page.latest_tab
    tab.get(HOME_URL)
    human_pause(2, 3)
    ok = is_logged_in(tab)
    print(f"[check] Session: {'VALID' if ok else 'INVALID — run with --login'}")
    page.quit()


if __name__ == "__main__":
    if "--login" in sys.argv:
        cmd_login()
    else:
        cmd_check()
