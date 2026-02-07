import os
import json

# --- AI SETTINGS ---
GEMINI_MODEL = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash")
GEMINI_TEMP = 0.1
# --- CONSTANTS ---
DECOMPOSE_TAGS = ["script", "style", "meta", "noscript", "footer", "header", "nav", "form", "input"]

# --- MONITORING TARGETS ---
# Default targets if not set in Environment Variables
DEFAULT_MONITORS = [
    {
        "name": "Dreamville Shop",
        "url": "https://shop.dreamville.com/collections/t-shirts",
        "strategy": "shopify_json"
    },
    {
        "name": "The Fall Off Landing",
        "url": "https://www.thefalloff.com/physical",
        "strategy": "browser_dynamic"
    }
]

def get_monitors():
    """
    Loads monitors from Env Var (JSON string) or falls back to default.
    Allows changing targets via AWS Lambda Console without redeploying.
    """
    env_monitors = os.getenv("MONITORS_CONFIG")
    if env_monitors:
        try:
            return json.loads(env_monitors)
        except json.JSONDecodeError:
            print("⚠️ Error parsing MONITORS_CONFIG env var. Using default.")
            
    return DEFAULT_MONITORS
