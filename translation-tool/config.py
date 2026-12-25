"""
Configuration file for Translation Pro
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Database
DATABASE_PATH = BASE_DIR / "data" / "translations.db"

# Logs
LOG_DIR = BASE_DIR / "data" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ============ UI COLOR PALETTE ============
COLORS = {
    "bg_dark":       "#0f0f1a",   # Main background
    "bg_card":       "#1a1a2e",   # Card background
    "bg_input":      "#16213e",   # Text areas
    "accent":        "#7c3aed",   # Primary purple
    "accent_hover":  "#8b5cf6",   # Purple hover
    "accent_dim":    "#4c1d95",   # Dark purple
    "success":       "#10b981",   # Green
    "success_hover": "#34d399",
    "warning":       "#f59e0b",   # Amber
    "warning_hover": "#fbbf24",
    "danger":        "#ef4444",   # Red
    "danger_hover":  "#f87171",
    "info":          "#3b82f6",   # Blue
    "info_hover":    "#60a5fa",
    "text_primary":  "#f1f5f9",   # Almost white
    "text_secondary":"#94a3b8",   # Gray
    "border":        "#2d2d44",   # Subtle borders
}

# Supported Languages (100+ languages via deep-translator)
LANGUAGES = {
    'auto': 'Auto Detect',
    'en': 'English', 'es': 'Spanish', 'fr': 'French', 'de': 'German',
    'it': 'Italian', 'pt': 'Portuguese', 'ru': 'Russian', 'ja': 'Japanese',
    'ko': 'Korean', 'zh-CN': 'Chinese (Simplified)', 'ar': 'Arabic',
    'hi': 'Hindi', 'bn': 'Bengali', 'ur': 'Urdu', 'ta': 'Tamil',
    'te': 'Telugu', 'mr': 'Marathi', 'gu': 'Gujarati', 'pa': 'Punjabi',
    'tr': 'Turkish', 'vi': 'Vietnamese', 'th': 'Thai', 'nl': 'Dutch',
    'pl': 'Polish', 'sv': 'Swedish', 'da': 'Danish', 'fi': 'Finnish',
    'no': 'Norwegian', 'el': 'Greek', 'he': 'Hebrew', 'id': 'Indonesian',
    'ms': 'Malay', 'fa': 'Persian', 'sw': 'Swahili', 'uk': 'Ukrainian',
}

# GUI Theme
THEME_MODE = "dark"  # "dark" or "light"
COLOR_THEME = "blue"  # "blue", "green", "dark-blue"

# App Info
APP_NAME = "Translation Pro"
APP_VERSION = "2.0.0"
APP_AUTHOR = "Your Name"

# Max characters per translation (long text is split automatically)
MAX_CHARS = 10000

# Web Server
WEB_HOST = "127.0.0.1"
WEB_PORT = 5000

# Tesseract Path (Windows only - update your path)
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

