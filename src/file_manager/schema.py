from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from .config import DEFAULT_MODE_CONFIG, IMAGE_EXTENSIONS
from .extractors import extract_text
from .models import FileRecord, FolderRecord
from .utils import (
    compact_topic,
    make_file_id,
    make_folder_id,
    normalize_path,
    safe_filename_part,
    should_skip,
    yyyymmdd_from_mtime,
)


PROJECT_RULES = [
    ("NRHM", ["nrhm", "nr-hm", "nicotinamide riboside hydrogen malate", "解离", "苹果酸"]),
    ("NMN", ["nmn", "β-nmn", "beta-nmn", "烟酰胺单核苷酸"]),
    ("NAD", ["nad+", "nadp", "nad ", "烟酰胺腺嘌呤二核苷酸"]),
    ("CoQ10", ["coq10", "coenzyme q10", "辅酶q10", "脂质体辅酶"]),
    ("S-Equol", ["s-equol", "equol", "雌马酚", "大豆异黄酮", "daidzein"]),
    ("Thesis", ["thesis", "论文", "约束签名", "constraint signature", "federated", "联邦知识"]),
    ("FAQ", ["faq", "客户问题", "常见问题", "问题汇总", "销售"]),
    ("Regulation", ["regulation", "法规", "监管", "合规", "备案", "标准"]),
    ("Experiment", ["实验", "检测", "报告", "释放率", "稳定性", "溶出"]),
    ("Market", ["市场", "竞品", "客户", "销售", "宣传"]),
]

DOMAIN_TERMS = [
    "NRHM", "NR+", "苹果酸", "解离", "释放率", "pH", "稳定性",
    "NMN", "β-NMN", "NAD+", "NADP", "辅酶Q10", "脂质体",
    "S-雌马酚", "Equol", "Daidzein", "大豆异黄酮",
    "客户问题", "FAQ", "法规", "监管", "论文", "约束签名", "联邦知识层",
]

CHINESE_STOPWORDS = {
    "文件", "资料", "报告", "数据", "内容", "这个", "进行", "使用",
    "说明", "相关", "整理", "一个", "我们", "他们", "可以",
}


def detect_project(path: Path, text: str) -> str:
    haystack = f"{path.name}\n{path.parent}\n{text[:2000]}".lower()
    for project, keywords in PROJECT_RULES:
        if any(keyword.lower() in haystack for keyword in keywords):
            return project
    return "General"


def detect_doc_type(path: Path, text: str) -> str:
    name = path.name.lower()
    haystack = f"{name}\n{text[:2000]}".lower()
    ext = path.suffix.lower()

    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in {".xlsx", ".xlsm", ".csv"}:
        if any(word in haystack for word in ["原始", "raw", "data", "结果", "sheet"]):
            return "rawdata"
        return "table"
    if ext == ".pptx":
        return "slides"
    if any(word in haystack for word in ["faq", "常见问题", "问题汇总", "客户问题"]):
        return "faq"
    if any(word in haystack for word in ["protocol", "sop", "方法学", "操作流程", "实验方案"]):
        return "protocol"
    if any(word in haystack for word in ["report", "报告", "检测", "实验结果", "测试结果"]):
        return "report"
    if any(word in haystack for word in ["literature", "paper", "reference", "文献", "论文", "doi"]):
        return "literature"
    if any(word in haystack for word in ["regulation", "法规", "标准", "合规", "备案"]):
        return "regulation"
    if any(word in haystack for word in ["translation", "翻译", "校对", "中译英", "英文"]):
        return "translation"

    return "note"


def detect_status(path: Path) -> str:
    name = path.name.lower()

    if any(word in name for word in ["final", "最终", "定稿"]):
        return "final"
    if any(word in name for word in ["review", "审核", "复核", "待确认"]):
        return "review"
    if any(word in name for word in ["draft", "草稿", "初稿"]):
        return "draft"
    if any(word in name for word in ["archive", "归档"]):
        return "archive"

    return "unknown"


def extract_keywords(path: Path, text: str, project: str, doc_type: str) -> List[str]:
    keywords = [project, doc_type]
    haystack = f"{path.name}\n{text[:3000]}"

    for term in DOMAIN_TERMS:
        if term.lower() in haystack.lower() and term not in keywords:
            keywords.append(term)

    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+\-]{2,}|[\u4e00-\u9fff]{2,8}", haystack)
    frequency: Dict[str, int] = {}

    for token in tokens:
        if token in CHINESE_STOPWORDS:
            continue
        if len(token) > 18:
            continue
        frequency[token] = frequency.get(token, 0) + 1

    for token, _count in sorted(frequency.items(), key=lambda item: item[1], reverse=True)[:8]:
        if token not in keywords:
            keywords.append(token)

    return keywords[:10]


def generate_topic(path: Path, text: str, project: str, doc_type: str) -> str:
    topic_from_name = compact_topic(path.stem)
    is_noisy_name = len(topic_from_name) <= 3 or any(
        word in path.stem.lower()
        for word in ["微信", "新建", "未命名", "download", "document"]
    )

    if not is_noisy_name:
        return topic_from_name[:36]

    keywords = extract_keywords(path, text, project, doc_type)
    meaningful = [item for item in keywords if item not in {project, doc_type, "General"}]

    if meaningful:
        return "-".join(meaningful[:3])[:36]

    return "资料整理"


def estimate_confidence(project: str, topic: str, doc_type: str, text: str) -> float:
    score = 0.35

    if project != "General":
        score += 0.20
    if topic and topic != "资料整理":
        score += 0.15
    if doc_type != "other":
        score += 0.10
    if text and not text.startswith("[TEXT_EXTRACTION_ERROR]") and not text.startswith("[MISSING_DEPENDENCY]"):
        score += 0.20

    return round(min(score, 0.98), 2)


def build_safe_summary(project: str, topic: str, doc_type: str, keywords: List[str], text: str) -> str:
    visible_keywords = "、".join([item for item in keywords if item not in {"General", "other"}][:6])
    summary = f"Detected as a {doc_type} file under project {project}; topic: {topic}."

    if visible_keywords:
        summary += f" Keywords: {visible_keywords}."

    if text.startswith("[TEXT_EXTRACTION_ERROR]") or text.startswith("[MISSING_DEPENDENCY]"):
        summary += " Text extraction was incomplete; manual review is recommended."

    return summary


def suggest_folder(project: str, doc_type: str, sensitivity: str) -> str:
    category_map = {
        "report": "Reports",
        "rawdata": "RawData",
        "table": "Tables",
        "protocol": "Protocols",
        "literature": "Literature",
        "regulation": "Regulation",
        "translation": "Translation",
        "faq": "FAQ",
        "slides": "Slides",
        "image": "Images",
        "note": "Notes",
        "other": "Other",
    }
    category = category_map.get(doc_type, "Other")
    top_folder = "01_Public" if sensitivity == "public" else f"01_{sensitivity.title()}"
    return normalize_path(Path(top_folder) / project / category)


def suggest_filename(path: Path, project: str, topic: str, doc_type: str, status: str) -> str:
    date_part = yyyymmdd_from_mtime(path)
    project_part = safe_filename_part(project, 20)
    topic_part = safe_filename_part(topic, 36)
    type_part = safe_filename_part(doc_type, 20)
    extension = path.suffix.lower()

    if status in {"draft", "review", "final"} and doc_type in {"report", "slides", "translation", "faq"}:
        return f"{date_part}_{project_part}_{topic_part}_{type_part}_{status}_v01{extension}"

    return f"{date_part}_{project_part}_{topic_part}_{type_part}{extension}"


def score_record(project: str, topic: str, doc_type: str, keywords: List[str], summary: str, confidence: float) -> Tuple[int, int, int, str]:
    naming_score = 0
    naming_score += 20 if project != "General" else 0
    naming_score += 25 if topic and topic != "资料整理" else 0
    naming_score += 20 if doc_type != "other" else 0
    naming_score += 20 if confidence >= 0.75 else 10 if confidence >= 0.55 else 0
    naming_score += 15 if len(keywords) >= 3 else 0
    naming_score = min(naming_score, 100)

    search_score = 0
    search_score += min(35, len(keywords) * 5)
    search_score += 30 if summary else 0
    search_score += 15 if project != "General" else 0
    search_score += 10 if doc_type != "other" else 0
    search_score += 10 if topic != "资料整理" else 0
    search_score = min(search_score, 100)

    risk_score = max(0, 100 - naming_score)

    if risk_score >= 45:
        priority = "high"
    elif risk_score >= 25:
        priority = "medium"
    else:
        priority = "low"

    return naming_score, search_score, risk_score, priority


def build_folder_record(folder: Path, root: Path, mode: str, parent_folder_id: str = "") -> FolderRecord:
    relative_text = str(folder.relative_to(root)) if folder != root else folder.name
    project = detect_project(folder, relative_text)
    mode_config = DEFAULT_MODE_CONFIG[mode]

    return FolderRecord(
        folder_id=make_folder_id(folder),
        folder_path=normalize_path(folder),
        folder_name=folder.name,
        parent_folder_id=parent_folder_id,
        project=project,
        folder_topic=compact_topic(folder.name, fallback="PublicFiles"),
        sensitivity_level=mode,
        allow_cloud_ai=mode_config["allow_cloud_ai"],
        ai_mode=mode_config["ai_mode"],
        inherit_policy="inherit_by_default",
        user_confirmed="no",
    )


def build_file_record(
    path: Path,
    parent_folder_id: str,
    inherited_project: str,
    inherited_sensitivity: str,
    mode: str,
    max_text_chars: int,
) -> FileRecord:
    text = extract_text(path, max_chars=max_text_chars)
    mode_config = DEFAULT_MODE_CONFIG[mode]
    stat = path.stat()

    project = detect_project(path, text)
    if project == "General" and inherited_project != "General":
        project = inherited_project

    doc_type = detect_doc_type(path, text)
    status = detect_status(path)
    topic = generate_topic(path, text, project, doc_type)
    keywords = extract_keywords(path, text, project, doc_type)
    confidence = estimate_confidence(project, topic, doc_type, text)
    summary = build_safe_summary(project, topic, doc_type, keywords, text)

    final_sensitivity = inherited_sensitivity or mode
    suggested_filename = suggest_filename(path, project, topic, doc_type, status)
    suggested_folder = suggest_folder(project, doc_type, final_sensitivity)

    naming_score, search_score, risk_score, priority = score_record(
        project, topic, doc_type, keywords, summary, confidence
    )

    return FileRecord(
        file_id=make_file_id(path),
        parent_folder_id=parent_folder_id,
        original_filename=path.name,
        original_path=normalize_path(path),
        extension=path.suffix.lower(),
        file_size_kb=round(stat.st_size / 1024, 2),
        modified_at=datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),

        inherited_project=inherited_project,
        inherited_sensitivity=inherited_sensitivity,
        detected_sensitivity=mode,
        final_sensitivity=final_sensitivity,
        allow_cloud_ai=mode_config["allow_cloud_ai"],
        ai_mode=mode_config["ai_mode"],

        project=project,
        topic=topic,
        doc_type=doc_type,
        status=status,
        version="v01",
        keywords="; ".join(keywords),
        safe_summary=summary,
        ai_confidence=confidence,

        suggested_filename=suggested_filename,
        suggested_folder=suggested_folder,
        naming_quality_score=naming_score,
        search_value_score=search_score,
        risk_score=risk_score,
        priority=priority,

        inheritance_status="inherited",
        override_reason="",
        user_action="hold",
        final_filename=suggested_filename,
        final_folder=suggested_folder,
        executed="no",
    )


def scan_root(root: Path, mode: str, max_text_chars: int) -> Tuple[List[FolderRecord], List[FileRecord]]:
    root = root.resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Root folder does not exist or is not a folder: {root}")

    folder_map: Dict[Path, FolderRecord] = {}
    file_records: List[FileRecord] = []

    for dirpath, dirnames, filenames in os.walk(root):
        current_folder = Path(dirpath)
        dirnames[:] = [
            item for item in dirnames
            if not item.startswith(".") and item not in {".git", "__pycache__", ".venv", "venv", "node_modules"}
        ]

        if should_skip(current_folder):
            continue

        parent_folder = current_folder.parent
        parent_id = folder_map[parent_folder].folder_id if parent_folder in folder_map else ""
        folder_record = build_folder_record(current_folder, root, mode, parent_id)
        folder_map[current_folder] = folder_record

        for filename in filenames:
            file_path = current_folder / filename

            if should_skip(file_path) or not file_path.is_file():
                continue

            file_records.append(
                build_file_record(
                    path=file_path,
                    parent_folder_id=folder_record.folder_id,
                    inherited_project=folder_record.project,
                    inherited_sensitivity=folder_record.sensitivity_level,
                    mode=mode,
                    max_text_chars=max_text_chars,
                )
            )

    return list(folder_map.values()), file_records
