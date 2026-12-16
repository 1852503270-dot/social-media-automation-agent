"""Central configuration for the publishing automation project.

Platform URLs, UI selectors and runtime paths are all collected here so the
core logic stays platform-agnostic. Point the PLATFORM_* values at any target
site (creator studio of a short-video platform, blog CMS, etc.).

Secrets are read from environment variables / .env — never committed.
"""
import os
from pathlib import Path

try:                      # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ---------------------------------------------------------------- paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "runtime_data"
PROFILE_DIR = DATA_DIR / "browser_profile"      # persistent browser login state
QUEUE_DIR = BASE_DIR / "copy_queue"             # generated captions awaiting publish
STATE_FILE = DATA_DIR / "publish_state.json"
LOG_FILE = DATA_DIR / "publish.log"
LOGS_DIR = BASE_DIR / "logs"                    # failure screenshots etc. (gitignored)

# ---------------------------------------------------------------- platform endpoints
# Replace with the creator-studio URLs of your target platform.
HOME_URL = os.getenv("PLATFORM_HOME_URL", "https://www.example-platform.com/")
PUBLISH_URL = os.getenv(
    "PLATFORM_PUBLISH_URL",
    "https://creator.example-platform.com/creator-micro/content/publish",
)

# ---------------------------------------------------------------- LLM API
# Any OpenAI-compatible endpoint works (chat/completions).
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.example-llm.com")
LLM_MODEL = os.getenv("LLM_MODEL", "chat-model")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "180"))
LLM_MAX_TOKENS = 2000
LLM_TEMPERATURE = 0.9

# ---------------------------------------------------------------- browser
BROWSER_WINDOW = "1600,900"
BROWSER_LANG = "zh-CN,zh"
LOGIN_WAIT_SECONDS = 720            # max wait for manual QR-code login (12 min)

# ---------------------------------------------------------------- publish flow
PUBLISH_BATCH_DELAY = (60, 180)     # random pause between two publishes (seconds)
UPLOAD_TIMEOUT = 120                # image upload timeout (seconds)
TITLE_MAX_LEN = 20                  # caption title limit on the platform
DESC_MAX_LEN = 1000                 # description limit on the platform

# Content category -> keyword mapping used to pick a matching card image.
# Keywords are for Chinese-language content accounts.
IMAGE_CATEGORIES = {
    "tech": ["ai", "algorithm", "robot", "technology", "future", "data",
             "software", "code", "machine", "internet", "automation", "digital"],
    "money": ["money", "wealth", "income", "invest", "finance", "rich",
              "salary", "savings", "budget", "spend", "cost", "capital", "cash"],
    "human": ["emotion", "psychology", "relationship", "social", "friend",
              "lonely", "love", "family", "marriage", "circle", "colleague"],
    "growth": ["growth", "learn", "habit", "discipline", "persist", "read",
               "fitness", "morning", "action", "time", "goal", "change", "life"],
    "dark": ["truth", "secret", "lie", "anxiety", "trap", "mindset", "logic",
             "scam", "manipulation", "survivor", "cognition", "illusion"],
}

# ---------------------------------------------------------------- UI selectors
# Keep all platform-specific selectors in one place: when the target site
# updates its DOM, you only patch this dict.
# NOTE: the visible-text variants below are English placeholders matching a
# generic creator-studio UI — replace the quoted text (and attribute names)
# with the equivalents used by YOUR target platform, keeping the fallback
# structure. The original production selectors were written for a
# non-English UI and are intentionally not shipped here.
SELECTORS = {
    "publish_tab_expander": 'xpath://*[contains(text(),"Publish")]',
    "graphic_tab": 'xpath://*[contains(text(),"Image & text") or contains(text(),"Article")]',
    "upload_button": 'xpath://button[contains(., "Upload image")]',
    "upload_done": 'xpath://*[contains(text(),"Re-upload") or contains(text(),"Added")]',
    "guide_dialog_done": 'xpath://button[normalize-space()="Done"]',
    "title_input": 'xpath://input[contains(@placeholder,"Title")]',
    "title_input_fallback": 'xpath://input[@type="text"]',
    "description": 'xpath://*[contains(@placeholder,"Description") or contains(@data-placeholder,"Description")]',
    "description_fallback": '.zone-container, [contenteditable="true"]',
    "publish_button": 'xpath://button[normalize-space()="Publish"]',
    "publish_button_fallback": (
        'xpath://button[contains(., "Publish") and not(contains(., "Save")) '
        'and not(contains(., "Draft")) and not(contains(., "Video"))]'
    ),
    "publish_success": 'xpath://*[contains(text(),"published") or contains(text(),"Published")]',
    "sms_verification": 'xpath://*[contains(text(),"verification code")]',
}

# Markers of a generated copy file (markdown section headers).
COPY_FORMAT = {
    "titles": "### Title candidates",   # candidate titles
    "body": "### Script",               # spoken-word script / post body
    "tags": "### Tags",                 # hashtags
}
