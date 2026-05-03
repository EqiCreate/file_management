from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from .config import SKIP_DIR_NAMES, SKIP_FILENAMES


def normalize_path(path: Path) -> str:
    return str(path).replace("\\", "/")


def sha1_text(text: str, length: int = 12) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="ignore")).hexdigest()[:length]


def make_file_id(path: Path) -> str:
    try:
        stat = path.stat()
        raw = f"{path.resolve()}|{stat.st_size}|{stat.st_mtime}"
    except FileNotFoundError:
        raw = str(path)
    return "file_" + sha1_text(raw, 16)


def make_folder_id(path: Path) -> str:
    return "folder_" + sha1_text(str(path.resolve()), 16)


def yyyymmdd_from_mtime(path: Path) -> str:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d")
    except FileNotFoundError:
        return datetime.now().strftime("%Y%m%d")


def safe_filename_part(text: str, max_len: int = 40) -> str:
    """Keep Chinese characters; remove characters that are unsafe for filenames."""
    text = text.strip()
    text = re.sub(r"[\s]+", "-", text)
    text = re.sub(r"[\\/:*?\"<>|#%&{}$!'@+`=]", "", text)
    text = re.sub(r"-+", "-", text).strip("-_. ")
    if not text:
        text = "untitled"
    return text[:max_len]


def compact_topic(text: str, fallback: str = "资料") -> str:
    text = re.sub(r"\.[^.]+$", "", text)
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    noisy_words = [
        "微信文件",
        "新建文档",
        "未命名",
        "副本",
        "copy",
        "download",
        "document",
    ]
    for word in noisy_words:
        text = text.replace(word, "")

    text = text.strip(" -_()（）[]【】")
    return text if text else fallback


def should_skip(path: Path) -> bool:
    if path.name in SKIP_FILENAMES:
        return True
    if path.name.startswith("~$"):
        return True
    if set(path.parts).intersection(SKIP_DIR_NAMES):
        return True
    return False
