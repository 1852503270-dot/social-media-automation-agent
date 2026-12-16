"""Publish pipeline: image upload -> caption fill -> publish with fallbacks.

Hard parts solved here (all platform-agnostic techniques):
- The creator-studio page hides its <input type=file>; we hook
  HTMLInputElement.prototype.click to capture the node, inject the file via
  CDP (DOM.setFileInputFiles) and re-dispatch a 'change' event.
- Rich-text editors turn pasted multi-line text into bullet noise, so the
  description is typed line by line with explicit newlines.
- Risk-control SMS verification pauses the flow and waits for manual
  completion in the browser window instead of failing.
"""
from __future__ import annotations

import time

from config import (DESC_MAX_LEN, LOGS_DIR, PUBLISH_URL,
                    SELECTORS, TITLE_MAX_LEN, UPLOAD_TIMEOUT, LOG_FILE)
from content import parse_copy, pick_img  # noqa: F401  (re-exported helpers)
import session


def log(msg: str) -> None:
    line = "[%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


# JS injected before clicking the upload button: capture the file input node
# that the page creates dynamically, keep it attached to the DOM, and expose
# it so we can inject the file through CDP afterwards.
HOOK_JS = """
if (!window.__pubHook) {
  const orig = HTMLInputElement.prototype.click;
  window.__lastFileInput = null;
  HTMLInputElement.prototype.click = function(){
    if (this.type === 'file') {
      window.__lastFileInput = this;
      const el = this;
      el.style.cssText = 'position:fixed;left:-9999px;top:0;width:1px;height:1px;opacity:0.01;';
      if (!el.isConnected) document.body.appendChild(el);
      if (!window.__pubGuard) {
        window.__pubGuard = new MutationObserver(function(){
          if (!el.isConnected) document.body.appendChild(el);
        });
        window.__pubGuard.observe(document.body, {childList: true});
      }
      return;
    }
    return orig.apply(this, arguments);
  };
  window.__pubHook = true;
}
return window.__pubHook;
"""


def _type_multiline(editor, text: str) -> None:
    """Type text into a rich-text editor line by line.

    Platforms' editors mangle a single insertText containing newlines into
    bullet marks, so we send each line separately with an explicit Enter.
    """
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln:
            editor.input(ln)
        if i < len(lines) - 1:
            editor.input("\n")


def publish_one(img: str, title: str, body: str, tags: str) -> bool:
    """Run the full publish flow for one item. Returns True on success.

    The browser is closed exactly once in finally, whatever the outcome —
    mid-flow failures (login errors, missing elements, upload timeout) must
    not leak Chromium processes.
    """
    page = session.new_browser()
    try:
        return _publish_flow(page, img, title, body, tags)
    finally:
        try:
            page.quit()
        except Exception:
            pass


def _publish_flow(page, img: str, title: str, body: str, tags: str) -> bool:
    """The publish steps themselves; the caller owns the page lifecycle."""
    tab = session.ensure_login(page)
    tab.get(PUBLISH_URL)
    session.human_pause(4, 6)

    # Switch to the image-text tab (page may need an expander click first)
    def _open_graphic_tab():
        wb = tab.ele(SELECTORS["publish_tab_expander"], timeout=4)
        if wb:
            wb.click(by_js=True)
            session.human_pause(1, 2)
        return tab.ele(SELECTORS["graphic_tab"], timeout=8)

    tabbtn = _open_graphic_tab() or _open_graphic_tab()
    if tabbtn:
        tabbtn.click(by_js=True)
        session.human_pause(3, 5)
    else:
        log("  WARN graphic-tab entry not found, continuing on default page")

    # Upload: hook file input -> click upload -> CDP inject -> fire change
    tab.run_js(HOOK_JS)
    btn = tab.ele(SELECTORS["upload_button"], timeout=8)
    if not btn:
        raise RuntimeError("upload button not found")
    btn.click(by_js=True)
    session.human_pause(1, 2)

    doc = tab.run_cdp("DOM.getDocument", depth=1)
    root = doc["root"]["nodeId"]
    q = tab.run_cdp("DOM.querySelectorAll", nodeId=root, selector="input[type=file]")
    if not q.get("nodeIds"):
        raise RuntimeError("CDP found no file input")
    for nid in q["nodeIds"]:
        tab.run_cdp("DOM.setFileInputFiles", files=[img], nodeId=nid)
    tab.run_js(
        "if(window.__lastFileInput){"
        "window.__lastFileInput.dispatchEvent(new Event('change',{bubbles:true}));"
        "return 'ok';}return 'no input';"
    )

    # Wait for the upload to finish (thumbnail / re-upload marker appears)
    up_ok = False
    for _ in range(UPLOAD_TIMEOUT // 2):
        time.sleep(2)
        if tab.ele(SELECTORS["upload_done"], timeout=1):
            up_ok = True
            break
    if not up_ok:
        raise RuntimeError(f"image upload timed out ({UPLOAD_TIMEOUT}s)")
    session.human_pause(2, 4)

    # Dismiss an onboarding dialog if present
    tip = tab.ele(SELECTORS["guide_dialog_done"], timeout=2)
    if tip:
        tip.click(by_js=True)
        session.human_pause(0.5, 1)

    # Title (length-capped)
    t_in = (tab.ele(SELECTORS["title_input"], timeout=15)
            or tab.ele(SELECTORS["title_input_fallback"], timeout=5))
    if t_in:
        t_in.input(title[:TITLE_MAX_LEN])
    else:
        log("  WARN title input not found")

    # Description: script + tags, typed line by line
    text = (body + ("\n\n" + tags if tags else ""))[:DESC_MAX_LEN]
    desc = (tab.ele(SELECTORS["description"], timeout=10)
            or tab.ele(SELECTORS["description_fallback"], timeout=5))
    if desc:
        desc.click()
        session.human_pause(0.5, 1)
        _type_multiline(desc, text)
    else:
        log("  WARN description box not found")

    # Publish
    btn = (tab.ele(SELECTORS["publish_button"], timeout=10)
           or tab.ele(SELECTORS["publish_button_fallback"], timeout=5))
    if not btn:
        raise RuntimeError("publish button not found")
    session.human_pause(1, 2)
    btn.click()

    ok, need_sms = False, False
    for _ in range(15):
        time.sleep(2)
        if tab.ele(SELECTORS["publish_success"], timeout=1):
            ok = True
            break
        # Risk control may demand an SMS code: wait for manual completion
        if tab.ele(SELECTORS["sms_verification"], timeout=1):
            need_sms = True
            log("  !! SMS verification requested: complete it in the browser "
                "window (up to 10 minutes)")
            break
    if need_sms:
        for _ in range(300):
            time.sleep(2)
            if tab.ele(SELECTORS["publish_success"], timeout=1):
                ok = True
                break
            if not tab.ele(SELECTORS["sms_verification"], timeout=1):
                if tab.ele(SELECTORS["publish_success"], timeout=1):
                    ok = True
                    break
        if not ok:
            log("  SMS wait timed out or verification not completed")
    if not ok and not need_sms:
        # Debug artifacts go to the gitignored logs dir with a timestamp —
        # never into the image library (they must not be picked as content).
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        fp = LOGS_DIR / f"publish_fail_{time.strftime('%Y%m%d_%H%M%S')}.png"
        tab.get_screenshot(str(fp), full_page=True)
        log(f"  failure screenshot: {fp}")
    log(f"  publish result: {'SUCCESS' if ok else 'no confirmation seen (verify manually)'}")
    return ok
