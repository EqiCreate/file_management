from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .config import AI_MODES, DOC_TYPES, PROJECTS, SENSITIVITY_LEVELS, STATUSES, USER_ACTIONS
from .models import FileRecord, FolderRecord


def autosize_columns(worksheet, max_width: int = 52) -> None:
    for column in worksheet.columns:
        values = [str(cell.value) if cell.value is not None else "" for cell in column]
        width = min(max(len(value) for value in values) + 2, max_width)
        worksheet.column_dimensions[get_column_letter(column[0].column)].width = width


def style_header(worksheet) -> None:
    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(color="FFFFFF", bold=True)

    for cell in worksheet[1]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions


def write_records_sheet(workbook: Workbook, title: str, records: List[object]) -> None:
    worksheet = workbook.create_sheet(title)

    if not records:
        worksheet.append(["empty"])
        return

    headers = list(asdict(records[0]).keys())
    worksheet.append(headers)

    for record in records:
        data = asdict(record)
        worksheet.append([data.get(header, "") for header in headers])

    style_header(worksheet)
    autosize_columns(worksheet)

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def add_list_validation(worksheet, column_name: str, values: List[str], start_row: int = 2, end_row: int = 5000) -> None:
    headers = [cell.value for cell in worksheet[1]]
    if column_name not in headers:
        return

    column_index = headers.index(column_name) + 1
    column_letter = get_column_letter(column_index)
    formula = '"' + ",".join(values) + '"'

    validation = DataValidation(type="list", formula1=formula, allow_blank=True)
    worksheet.add_data_validation(validation)
    validation.add(f"{column_letter}{start_row}:{column_letter}{end_row}")


def add_conditional_formatting(worksheet) -> None:
    headers = [cell.value for cell in worksheet[1]]
    if "risk_score" not in headers:
        return

    risk_column_index = headers.index("risk_score") + 1
    risk_column_letter = get_column_letter(risk_column_index)

    red_fill = PatternFill("solid", fgColor="F4CCCC")
    yellow_fill = PatternFill("solid", fgColor="FFF2CC")

    worksheet.conditional_formatting.add(
        "A2:ZZ5000",
        FormulaRule(formula=[f"${risk_column_letter}2>=45"], fill=red_fill),
    )
    worksheet.conditional_formatting.add(
        "A2:ZZ5000",
        FormulaRule(formula=[f"AND(${risk_column_letter}2>=25,${risk_column_letter}2<45)"], fill=yellow_fill),
    )


def write_categories_sheet(workbook: Workbook) -> None:
    worksheet = workbook.create_sheet("03_Categories")

    sections = {
        "sensitivity_level": SENSITIVITY_LEVELS,
        "ai_mode": AI_MODES,
        "user_action": USER_ACTIONS,
        "doc_type": DOC_TYPES,
        "status": STATUSES,
        "project": PROJECTS,
    }

    column = 1
    for name, values in sections.items():
        worksheet.cell(1, column, name)
        worksheet.cell(1, column).font = Font(bold=True)
        for row_index, value in enumerate(values, start=2):
            worksheet.cell(row_index, column, value)
        column += 2

    autosize_columns(worksheet)


def write_naming_rules_sheet(workbook: Workbook) -> None:
    worksheet = workbook.create_sheet("04_NamingRules")

    rows = [
        ["rule", "description"],
        ["basic", "YYYYMMDD_project_topic_type.ext"],
        ["iterative", "YYYYMMDD_project_topic_type_status_v01.ext"],
        ["public_mode", "Scan only. Do not rename or move files."],
        ["sensitive_info", "Avoid customer names, prices, formulas, unpublished experimental details in filenames."],
        ["inheritance", "Files inherit project, sensitivity, and AI mode from parent folders by default."],
        ["manual_override", "Edit final_filename/final_folder/final_sensitivity and fill override_reason when needed."],
        ["apply_condition", "Only rows with user_action=confirm or modify and executed=no are candidates for apply."],
    ]

    for row in rows:
        worksheet.append(row)

    style_header(worksheet)
    autosize_columns(worksheet, max_width=88)


def write_search_index_sheet(workbook: Workbook, file_records: List[FileRecord]) -> None:
    worksheet = workbook.create_sheet("05_SearchIndex")
    worksheet.append(["file_id", "final_filename", "project", "doc_type", "keywords", "safe_summary", "original_path"])

    for record in file_records:
        worksheet.append([
            record.file_id,
            record.final_filename,
            record.project,
            record.doc_type,
            record.keywords,
            record.safe_summary,
            record.original_path,
        ])

    style_header(worksheet)
    autosize_columns(worksheet, max_width=70)


def write_review_workbook(out_path: Path, folder_records: List[FolderRecord], file_records: List[FileRecord]) -> None:
    workbook = Workbook()
    workbook.remove(workbook.active)

    write_records_sheet(workbook, "01_Folders", folder_records)
    write_records_sheet(workbook, "02_Files", file_records)
    write_categories_sheet(workbook)
    write_naming_rules_sheet(workbook)
    write_search_index_sheet(workbook, file_records)

    folder_sheet = workbook["01_Folders"]
    file_sheet = workbook["02_Files"]

    for worksheet in [folder_sheet, file_sheet]:
        add_list_validation(worksheet, "sensitivity_level", SENSITIVITY_LEVELS)
        add_list_validation(worksheet, "final_sensitivity", SENSITIVITY_LEVELS)
        add_list_validation(worksheet, "ai_mode", AI_MODES)
        add_list_validation(worksheet, "user_action", USER_ACTIONS)
        add_list_validation(worksheet, "doc_type", DOC_TYPES)
        add_list_validation(worksheet, "status", STATUSES)
        add_list_validation(worksheet, "project", PROJECTS)

    add_conditional_formatting(file_sheet)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(out_path)


def read_file_review_rows(review_path: Path) -> List[Dict[str, str]]:
    workbook = load_workbook(review_path)
    worksheet = workbook["02_Files"]

    headers = [str(cell.value) for cell in worksheet[1]]
    rows: List[Dict[str, str]] = []

    for row in worksheet.iter_rows(min_row=2, values_only=True):
        rows.append({
            headers[index]: "" if row[index] is None else str(row[index])
            for index in range(len(headers))
        })

    workbook.close()
    return rows
