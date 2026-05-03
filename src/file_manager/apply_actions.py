from __future__ import annotations

import shutil
from pathlib import Path
from typing import List, Tuple

from .config import CONFIRM_TOKEN
from .excel_io import read_file_review_rows


def collect_apply_candidates(review_path: Path) -> List[Tuple[Path, Path, str]]:
    rows = read_file_review_rows(review_path)
    candidates: List[Tuple[Path, Path, str]] = []

    for row in rows:
        action = row.get("user_action", "hold")
        executed = row.get("executed", "no")

        if action not in {"confirm", "modify"}:
            continue
        if executed.lower() == "yes":
            continue

        source = Path(row.get("original_path", ""))
        final_folder = row.get("final_folder", "").strip()
        final_filename = row.get("final_filename", "").strip()

        if not final_folder or not final_filename:
            continue

        destination = Path(final_folder) / final_filename
        candidates.append((source, destination, action))

    return candidates


def apply_review(review_path: Path, dry_run: bool, execute: bool, confirm_token: str) -> None:
    if execute and confirm_token != CONFIRM_TOKEN:
        raise ValueError(f"Real execution requires --confirm-token {CONFIRM_TOKEN}")

    if not dry_run and not execute:
        dry_run = True

    candidates = collect_apply_candidates(review_path)

    print(f"[INFO] Candidate count: {len(candidates)}")
    for source, destination, action in candidates:
        print(f"- [{action}] {source} -> {destination}")

    if dry_run or not execute:
        print("\n[DRY-RUN] No file was renamed or moved.")
        print(f"To execute, pass: --execute --confirm-token {CONFIRM_TOKEN}")
        return

    for source, destination, _action in candidates:
        if not source.exists():
            print(f"[SKIP] Source does not exist: {source}")
            continue

        destination.parent.mkdir(parents=True, exist_ok=True)

        if destination.exists():
            print(f"[SKIP] Destination exists; no overwrite: {destination}")
            continue

        shutil.move(str(source), str(destination))
        print(f"[DONE] {source} -> {destination}")

    print("\n[INFO] Done. This MVP does not write executed=yes back to Excel yet.")
