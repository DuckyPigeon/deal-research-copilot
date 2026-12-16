from pathlib import Path
import profile
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from research.profile_generator import build_company_profile

from database.db import (
    get_company,
    get_company_sources,
    get_company_facts,
    get_company_gaps
)

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"


# Workbook formatting
HEADER_FILL = PatternFill(
    fill_type="solid",
    fgColor="1F4E78"
)

HEADER_FONT = Font(
    bold=True,
    color="FFFFFF"
)

TITLE_FONT = Font(
    bold=True,
    size=16,
    color="1F4E78"
)

SUBTITLE_FONT = Font(
    italic=True,
    color="666666"
)

THIN_BORDER = Border(
    bottom=Side(style="thin", color="D9E2F3")
)


def clean_value(value):
    """Convert database values into Excel-friendly values."""
    return "" if value is None else value


def setup_sheet(sheet, title, headers=None):
    """Apply consistent formatting to a worksheet."""

    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "A3"

    sheet["A1"] = title
    sheet["A1"].font = TITLE_FONT

    if headers:
        for column, header in enumerate(headers, start=1):
            cell = sheet.cell(row=2, column=column)
            cell.value = header
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(
                horizontal="left",
                vertical="center"
            )

        sheet.row_dimensions[2].height = 25


def format_data_sheet(sheet):
    """Apply filters, borders, and readable column widths."""

    if sheet.max_row >= 2 and sheet.max_column >= 1:
        sheet.auto_filter.ref = (
            f"A2:{get_column_letter(sheet.max_column)}{sheet.max_row}"
        )

    for row in sheet.iter_rows(min_row=3):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )
            cell.border = THIN_BORDER

    for column_cells in sheet.columns:
        column_letter = get_column_letter(column_cells[0].column)

        max_length = 0

        for cell in column_cells:
            if cell.value is not None:
                max_length = max(
                    max_length,
                    len(str(cell.value))
                )

        sheet.column_dimensions[column_letter].width = min(
            max(max_length + 3, 15),
            55
        )


def build_excel_workbook(company_id: int):
    company = get_company(company_id)

    if company is None:
        raise ValueError("Company not found.")

    profile = build_company_profile(company_id)
    coverage = profile["overall_research_coverage"]
    field_coverage = coverage["field_coverage"]
    research_sections = profile["research_sections"]

    sources = get_company_sources(company_id)
    facts = get_company_facts(company_id)
    gaps = get_company_gaps(company_id)

    verified_facts = [
        fact for fact in facts
        if fact["review_status"] == "verified"
    ]

    research_candidates = [
        fact for fact in facts
        if fact["review_status"] != "verified"
    ]

    workbook = Workbook()

    # --------------------------------
    # 1. COMPANY OVERVIEW
    # --------------------------------

    sheet = workbook.active
    sheet.title = "Company Overview"

    setup_sheet(sheet, "COMPANY RESEARCH PROFILE")

    overview = [
        ("Company Name", company["company_name"]),
        ("Website", company["website"]),
        ("Domain", company["domain"]),
        ("Industry", company["industry"]),
        ("Headquarters", company["headquarters"]),
        ("Business Model", company["business_model"]),
        ("Description", company["description"]),
        ("Research Status", company["research_status"]),
        ("Total Sources", len(sources)),
        ("Successful Sources", sum(
            1 for source in sources
            if source["crawl_status"] == "success"
        )),
        ("Verified Facts", len(verified_facts)),
        ("Unverified Candidates", len(research_candidates)),
        ("Research Gaps", sum(
            1 for gap in gaps
            if gap["status"] == "open"
        ))
    ]

    sheet["A3"] = "Field"
    sheet["B3"] = "Value"

    for cell in sheet[3]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for row_number, (field, value) in enumerate(
        overview,
        start=4
    ):
        sheet.cell(row=row_number, column=1, value=field)
        sheet.cell(
            row=row_number,
            column=2,
            value=clean_value(value)
        )

    sheet.column_dimensions["A"].width = 28
    sheet.column_dimensions["B"].width = 65
    sheet.freeze_panes = "A4"

    for row in sheet.iter_rows(min_row=4):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )
            cell.border = THIN_BORDER

    # --------------------------------
    # 2. VERIFIED FACTS
    # --------------------------------

    sheet = workbook.create_sheet("Verified Facts")

    headers = [
        "Fact ID",
        "Field",
        "Value",
        "Source URL",
        "Evidence Snippet",
        "Confidence",
        "Extraction Method"
    ]

    setup_sheet(sheet, "VERIFIED RESEARCH FACTS", headers)

    for fact in verified_facts:
        sheet.append([
            fact["id"],
            fact["field_name"],
            fact["extracted_value"],
            fact["source_url"],
            fact.get("evidence_snippet"),
            fact["confidence"],
            fact["extraction_method"]
        ])

    format_data_sheet(sheet)


    # --------------------------------
    # 2. RESEARCH COVERAGE
    # --------------------------------

    sheet = workbook.create_sheet("Research Coverage")

    setup_sheet(
        sheet,
        "COMPANY RESEARCH COVERAGE",
        ["Coverage Metric", "Value"]
    )

    coverage_metrics = [
        ("Total Research Sections", coverage["total_sections"]),
        ("Fully Complete Sections", coverage["complete_sections"]),
        ("Partially Complete Sections", coverage.get("partial_sections", 0)),
        ("Pending Sections", coverage["pending_sections"]),
        ("Rejected Sections", coverage["rejected_sections"]),
        ("Missing Sections", coverage["missing_sections"]),
        ("Fully Verified Section Coverage", f"{coverage['coverage_percentage']}%"),
        ("Total Research Fields", field_coverage["total_fields"]),
        ("Verified Fields", field_coverage["verified_fields"]),
        ("Pending Fields", field_coverage["pending_fields"]),
        ("Rejected Fields", field_coverage["rejected_fields"]),
        ("Missing Fields", field_coverage["missing_fields"]),
        ("Verified Field Coverage", f"{field_coverage['coverage_percentage']}%"),
    ]

    for metric, value in coverage_metrics:
        sheet.append([metric, value])

    # SECTION COVERAGE TABLE

    section_header_row = sheet.max_row + 2

    section_headers = [
        "Research Section",
        "Status",
        "Verified",
        "Pending",
        "Rejected",
        "Missing",
        "Explanation"
    ]

    for column, header in enumerate(section_headers, start=1):
        cell = sheet.cell(
            row=section_header_row,
            column=column,
            value=header
        )
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for section_name, section in research_sections.items():
        section_status = section["coverage"]

        sheet.append([
            section_name,
            section_status["status"].upper(),
            section_status["verified_count"],
            section_status["pending_count"],
            section_status["rejected_count"],
            section_status["missing_count"],
            section_status["explanation"]
        ])

    # FIELD COVERAGE TABLE

    field_header_row = sheet.max_row + 2

    field_headers = [
        "Research Section",
        "Field",
        "Status",
        "Verified",
        "Pending",
        "Rejected",
        "Total Candidates"
    ]

    for column, header in enumerate(field_headers, start=1):
        cell = sheet.cell(
            row=field_header_row,
            column=column,
            value=header
        )
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for section_name, section in research_sections.items():

        for field_name, field in section["fields"].items():

            sheet.append([
                section_name,
                field_name,
                field["status"]["status"].upper(),
                len(field["verified"]),
                len(field["pending"]),
                len(field["rejected"]),
                field["total_candidates"]
            ])

    # COVERAGE SHEET FORMATTING

    sheet.freeze_panes = "A3"

    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )
            cell.border = THIN_BORDER

    for row_number in [section_header_row, field_header_row]:
        sheet.row_dimensions[row_number].height = 25

    column_widths = {
        "A": 32,
        "B": 28,
        "C": 18,
        "D": 14,
        "E": 14,
        "F": 14,
        "G": 60
    }

    for column, width in column_widths.items():
        sheet.column_dimensions[column].width = width

    sheet.auto_filter.ref = (
        f"A{field_header_row}:G{sheet.max_row}"
    )



    # --------------------------------
    # 3. RESEARCH CANDIDATES
    # --------------------------------

    sheet = workbook.create_sheet("Research Candidates")

    headers = [
        "Fact ID",
        "Field",
        "Candidate Value",
        "Source URL",
        "Evidence Snippet",
        "Review Status",
        "Confidence",
        "Extraction Method"
    ]

    setup_sheet(sheet, "UNVERIFIED RESEARCH CANDIDATES", headers)

    for fact in research_candidates:
        sheet.append([
            fact["id"],
            fact["field_name"],
            fact["extracted_value"],
            fact["source_url"],
            fact.get("evidence_snippet"),
            fact["review_status"],
            fact["confidence"],
            fact["extraction_method"]
        ])

    format_data_sheet(sheet)

    # --------------------------------
    # 4. SOURCES
    # --------------------------------

    sheet = workbook.create_sheet("Sources")

    headers = [
        "Source ID",
        "Title",
        "URL",
        "Crawl Status",
        "HTTP Status",
        "Retrieved At",
        "Content Hash"
    ]

    setup_sheet(sheet, "RESEARCH SOURCES", headers)

    for source in sources:
        sheet.append([
            source["id"],
            source["title"],
            source["url"],
            source["crawl_status"],
            source["http_status"],
            source["retrieved_at"],
            source["content_hash"]
        ])

    format_data_sheet(sheet)

    # Make source URLs clickable.
    for row in range(3, sheet.max_row + 1):
        url_cell = sheet.cell(row=row, column=3)

        if url_cell.value:
            url_cell.hyperlink = url_cell.value
            url_cell.style = "Hyperlink"

    # --------------------------------
    # 5. RESEARCH GAPS
    # --------------------------------

    sheet = workbook.create_sheet("Research Gaps")

    headers = [
        "Field",
        "Description",
        "Status"
    ]

    setup_sheet(sheet, "OPEN RESEARCH QUESTIONS", headers)

    for gap in gaps:
        sheet.append([
            gap["field_name"],
            gap["description"],
            gap["status"]
        ])

    format_data_sheet(sheet)


    # --------------------------------
    # FINAL WORKBOOK FORMATTING
    # --------------------------------

    for sheet in workbook.worksheets:
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.page_setup.orientation = "landscape"

    return workbook


def export_company_excel(company_id: int):
    workbook = build_excel_workbook(company_id)

    company = get_company(company_id)
    company_name = company["company_name"]

    safe_name = "".join(
        character if character.isalnum() else "_"
        for character in company_name
    ).strip("_")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / f"{safe_name}_research.xlsx"

    workbook.save(output_path)

    return output_path
