import os
import json
from src.logger import logger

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
    },
    {
        "name": "The Fall Off Landing",
        "url": "https://www.thefalloff.com/physical",
    }
]

SITE_PROFILES = {
    "shop.dreamville.com": {
        "strategy": "shopify_json",
    },
    "www.thefalloff.com": {
        "strategy": "browser_dynamic",
        "selectors": ["body"], 
    }
}

ANALYSIS_PROMPT = """You are a shopping assistant monitoring a website.
Your Goal: Determine if OFFICIAL CLOTHING, especially Tees and Hoodies, merchandise for J. Cole's new album 'The Fall Off' is available to buy. Ignore the other Dreamville and partner merchandise.

Rules:
- Ignore "Coming Soon", "Sign up", or "Digital Album".
- Look for "Add to Cart", prices, or "Sold Out" (which implies it WAS there).
- Return ONLY a JSON object. Do not write any other text.

JSON Format:
{
    "is_drop": true/false,
    "name": "name of the merchandise",
    "reason": "short explanation why you think this item is the item you're looking for."
}
"""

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
            logger.warning("⚠️ Error parsing MONITORS_CONFIG env var. Using default.")
            
    return DEFAULT_MONITORS

def validate_config():
    """Validate required environment variables are set"""
    required = ["GEMINI_API_KEY", "DISCORD_WEBHOOK_URL", "TABLE_NAME"]
    missing = [var for var in required if not os.getenv(var)]
    
    if missing:
        logger.error(f"Missing required environment variables: {', '.join(missing)}")
        raise EnvironmentError(f"Missing required config: {missing}")