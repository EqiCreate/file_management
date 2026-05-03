from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FolderRecord:
    folder_id: str
    folder_path: str
    folder_name: str
    parent_folder_id: str
    project: str
    folder_topic: str
    sensitivity_level: str
    allow_cloud_ai: str
    ai_mode: str
    inherit_policy: str
    user_confirmed: str
    notes: str = ""


@dataclass
class FileRecord:
    file_id: str
    parent_folder_id: str
    original_filename: str
    original_path: str
    extension: str
    file_size_kb: float
    modified_at: str

    inherited_project: str
    inherited_sensitivity: str
    detected_sensitivity: str
    final_sensitivity: str
    allow_cloud_ai: str
    ai_mode: str

    project: str
    topic: str
    doc_type: str
    status: str
    version: str
    keywords: str
    safe_summary: str
    ai_confidence: float

    suggested_filename: str
    suggested_folder: str
    naming_quality_score: int
    search_value_score: int
    risk_score: int
    priority: str

    inheritance_status: str
    override_reason: str
    user_action: str
    final_filename: str
    final_folder: str
    executed: str
    notes: str = ""
