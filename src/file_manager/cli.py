from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional

from .apply_actions import apply_review
from .config import SENSITIVITY_LEVELS
from .excel_io import write_review_workbook
from .schema import scan_root


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local-first file management MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Scan files and generate an Excel review workbook")
    scan_parser.add_argument("--root", required=True, help="Input root folder, for example ./00_Inbox")
    scan_parser.add_argument("--out", required=True, help="Output workbook path, for example ./review_public.xlsx")
    scan_parser.add_argument("--mode", choices=SENSITIVITY_LEVELS, default="public", help="Processing mode")
    scan_parser.add_argument("--max-text-chars", type=int, default=8000, help="Max extracted characters per file")

    apply_parser = subparsers.add_parser("apply", help="Preview or execute rename/move actions from the review workbook")
    apply_parser.add_argument("--review", required=True, help="Review workbook path")
    apply_parser.add_argument("--dry-run", action="store_true", help="Preview only")
    apply_parser.add_argument("--execute", action="store_true", help="Actually rename/move files")
    apply_parser.add_argument("--confirm-token", default="", help="Required token for real execution")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        root = Path(args.root).expanduser()
        out_path = Path(args.out).expanduser()

        print(f"[INFO] Root: {root}")
        print(f"[INFO] Output: {out_path}")
        print(f"[INFO] Mode: {args.mode}")

        folder_records, file_records = scan_root(
            root=root,
            mode=args.mode,
            max_text_chars=args.max_text_chars,
        )
        write_review_workbook(out_path, folder_records, file_records)

        print(f"[DONE] Review workbook generated: {out_path}")
        print(f"[INFO] Folder count: {len(folder_records)}, file count: {len(file_records)}")
        print("[NEXT] Open Excel, edit user_action, then run apply --dry-run.")
        return 0

    if args.command == "apply":
        apply_review(
            review_path=Path(args.review).expanduser(),
            dry_run=args.dry_run or not args.execute,
            execute=args.execute,
            confirm_token=args.confirm_token,
        )
        return 0

    return 1
