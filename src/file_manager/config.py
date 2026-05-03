from __future__ import annotations

SENSITIVITY_LEVELS = ["public", "internal", "confidential", "restricted"]
AI_MODES = ["cloud_allowed", "cloud_summary", "local_only", "no_ai"]
USER_ACTIONS = ["hold", "confirm", "modify", "skip"]

DOC_TYPES = [
    "report",
    "rawdata",
    "note",
    "protocol",
    "literature",
    "regulation",
    "translation",
    "faq",
    "slides",
    "image",
    "table",
    "other",
]

STATUSES = ["draft", "review", "final", "archive", "unknown"]

PROJECTS = [
    "NMN",
    "NRHM",
    "NAD",
    "CoQ10",
    "S-Equol",
    "Thesis",
    "FAQ",
    "Regulation",
    "Experiment",
    "Market",
    "General",
]

DEFAULT_MODE_CONFIG = {
    "public": {"allow_cloud_ai": "yes", "ai_mode": "cloud_allowed"},
    "internal": {"allow_cloud_ai": "conditional", "ai_mode": "cloud_summary"},
    "confidential": {"allow_cloud_ai": "no", "ai_mode": "local_only"},
    "restricted": {"allow_cloud_ai": "no", "ai_mode": "local_only"},
}

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".tex"}
DOCX_EXTENSIONS = {".docx"}
PDF_EXTENSIONS = {".pdf"}
XLSX_EXTENSIONS = {".xlsx", ".xlsm"}
PPTX_EXTENSIONS = {".pptx"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

SKIP_FILENAMES = {".DS_Store", "Thumbs.db"}
SKIP_DIR_NAMES = {".git", "__pycache__", ".venv", "venv", "node_modules"}

CONFIRM_TOKEN = "I_UNDERSTAND_RENAME_MOVE"
