# File Manager Public MVP

A local-first, review-before-apply file management MVP.

## What it does

- Scans a public input folder.
- Extracts basic metadata and partial text from files.
- Supports Chinese filenames and Chinese document content.
- Generates an Excel review workbook.
- Does **not** rename or move files during scan.
- Applies rename/move only after explicit confirmation.

## Install

```bash
pip install -r requirements.txt
```

## Scan public files

```bash
python run.py scan --root ./00_Inbox --out ./review_public.xlsx --mode public
```

## Review Excel

Open `review_public.xlsx`, then edit the `02_Files` sheet:

- `user_action = hold`: do nothing
- `user_action = confirm`: accept suggested filename/folder
- `user_action = modify`: use your manually edited `final_filename` and `final_folder`
- `user_action = skip`: skip this file

## Preview before applying

```bash
python run.py apply --review ./review_public.xlsx --dry-run
```

## Actually rename/move

```bash
python run.py apply \
  --review ./review_public.xlsx \
  --execute \
  --confirm-token I_UNDERSTAND_RENAME_MOVE
```

## Notes on Chinese support

- Plain text reading tries `utf-8-sig`, `utf-8`, `gb18030`, then `latin-1`.
- Filenames keep Chinese characters by default.
- Regex keyword extraction supports CJK text.
- Excel output uses UTF-8-compatible `.xlsx`.
