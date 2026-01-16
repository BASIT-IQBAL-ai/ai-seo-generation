"""Configuration for the Streamlit UI."""

import os

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")

# UI Configuration
PAGE_TITLE = "SEO Article Generator"
PAGE_ICON = "✍️"

# Theme colors
COLORS = {
    "primary": "#6366f1",
    "primary_dark": "#4f46e5",
    "success": "#10b981",
    "warning": "#f59e0b",
    "error": "#ef4444",
    "bg_dark": "#1e1e2e",
    "bg_card": "#27273a",
    "text_primary": "#e2e8f0",
    "text_secondary": "#94a3b8",
}
