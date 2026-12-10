"""Test configuration. Every value comes from the environment; nothing is hardcoded."""
import os

BASE_URL = os.environ.get("LIBRETRANSLATE_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
API_KEY = os.environ.get("LIBRETRANSLATE_API_KEY") or None
TIMEOUT = float(os.environ.get("LIBRETRANSLATE_TIMEOUT", "30"))
SOURCE_LANG = os.environ.get("LIBRETRANSLATE_SOURCE_LANG", "en")
TARGET_LANG = os.environ.get("LIBRETRANSLATE_TARGET_LANG", "es")

# When set, known defects are NOT marked as expected failures, so they show as real FAILs.
STRICT_DEFECTS = os.environ.get("QE_STRICT_DEFECTS", "").lower() in {"1", "true", "yes"}
