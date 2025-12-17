"""
Configuration settings for PDF Diff Platform
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Upload and output directories
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
STATIC_DIR = BASE_DIR / "static"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)

# File size limits (50 MB)
MAX_FILE_SIZE = 50 * 1024 * 1024

# Supported file extensions
ALLOWED_EXTENSIONS = {".pdf"}

# PDF processing settings
PDF_DPI = 150  # For rendering if needed
MAX_PAGES = 1000  # Safety limit

# Diff output settings
DIFF_COLORS = {
    "added": (0.8, 1.0, 0.8),      # Light green (RGB normalized)
    "deleted": (1.0, 0.8, 0.8),     # Light red
    "modified": (1.0, 1.0, 0.8),    # Light yellow
}

# Chapter detection settings
CHAPTER_KEYWORDS = [
    "chapter", "section", "part", "unit",
    "CHAPTER", "SECTION", "PART", "UNIT"
]

# Minimum font size difference to consider as heading (points)
HEADING_FONT_SIZE_THRESHOLD = 2.0
