import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference


DARK_NAVY = "1F2D3D"
ACCENT_BLUE = "1E88E5"
PALE_BLUE = "E3F2FD"
WHITE = "FFFFFF"
DARK_TEXT = "1A1A2E"


def build_formatted_excel(
    df,
    update_counts_df,
    category_frequency_df,
    updates_by_month_df,
    output_path="output/app_update_history.xlsx",
    github_url="https://github.com/firilanjm/app-update-history-project.git"
):
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Dataset", index=False)

    wb = openpyxl.load_workbook(output_path)

    _format_dataset_sheet(wb["Dataset"])
    _build_summary_sheet(
        wb,
        update_counts_df,
        category_frequency_df,
        updates_by_month_df
    )
    _build_methodology_sheet(wb, github_url)

    wb.save(output_path)


def _format_dataset_sheet(ws):
    ws.freeze_panes = "A2"
    ws.sheet_view.zoomScale = 90

    for cell in ws[1]:
        cell.font = Font(bold=True, color=WHITE, size=10)
        cell.fill = PatternFill("solid", fgColor=DARK_NAVY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _thin_border()

    header_map = {cell.value: idx for idx, cell in enumerate(ws[1], start=1)}
    source_col = header_map.get("Source of update history")

    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, ws.max_column + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = Font(size=9, color=DARK_TEXT)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = _thin_border()
            cell.fill = PatternFill("solid", fgColor="F8FBFD" if row_idx % 2 == 0 else WHITE)

            if col_idx == source_col and cell.value:
                cell.hyperlink = cell.value
                cell.style = "Hyperlink"

        ws.row_dimensions[row_idx].height = 48

    widths = {
        "A": 22, "B": 10, "C": 24, "D": 18, "E": 22,
        "F": 18, "G": 14, "H": 20, "I": 58, "J": 42,
        "K": 55, "L": 50, "M": 45,
    }

    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    ws.auto_filter.ref = ws.dimensions


def _build_summary_sheet(wb, update_counts_df, category_frequency_df, updates_by_month_df):
    if "Summary" in wb.sheetnames:
        del wb["Summary"]

    ws = wb.create_sheet("Summary")

    _section_title(ws, 1, 1, "A. Update Count by App & Platform", 4)
    _write_table(ws, update_counts_df, start_row=2, start_col=1)

    _section_title(ws, 1, 6, "B. Category Frequency", 3)
    _write_table(ws, category_frequency_df, start_row=2, start_col=6)

    _section_title(ws, 1, 11, "C. Updates by Month", 3)
    _write_table(ws, updates_by_month_df, start_row=2, start_col=11)

    _add_category_bar_chart(ws, category_frequency_df, start_row=2, start_col=6)
    _add_monthly_line_chart(ws, updates_by_month_df, start_row=2, start_col=11)

    for col in range(1, 15):
        ws.column_dimensions[get_column_letter(col)].width = 18

    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["F"].width = 42
    ws.column_dimensions["K"].width = 16


def _write_table(ws, df, start_row, start_col):
    for col_idx, col_name in enumerate(df.columns, start=start_col):
        cell = ws.cell(row=start_row, column=col_idx, value=col_name)
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=ACCENT_BLUE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _thin_border()

    for r_idx, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for c_idx, value in enumerate(row, start=start_col):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.font = Font(size=9, color=DARK_TEXT)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = _thin_border()
            cell.fill = PatternFill("solid", fgColor="F8FBFD" if r_idx % 2 == 0 else WHITE)


def _add_category_bar_chart(ws, category_frequency_df, start_row, start_col):
    if category_frequency_df.empty:
        return

    chart = BarChart()
    chart.type = "bar"
    chart.style = 10
    chart.title = "Update Category Frequency"
    chart.y_axis.title = "Category"
    chart.x_axis.title = "Count"

    data = Reference(
        ws,
        min_col=start_col + 1,
        min_row=start_row,
        max_row=start_row + len(category_frequency_df)
    )

    cats = Reference(
        ws,
        min_col=start_col,
        min_row=start_row + 1,
        max_row=start_row + len(category_frequency_df)
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.height = 8
    chart.width = 14

    ws.add_chart(chart, "F18")


def _add_monthly_line_chart(ws, updates_by_month_df, start_row, start_col):
    if updates_by_month_df.empty:
        return

    chart = LineChart()
    chart.title = "Aggregate Monthly Update Activity"
    chart.y_axis.title = "Total updates"
    chart.x_axis.title = "Month"

    data = Reference(
        ws,
        min_col=start_col + 1,
        min_row=start_row,
        max_row=start_row + len(updates_by_month_df)
    )

    cats = Reference(
        ws,
        min_col=start_col,
        min_row=start_row + 1,
        max_row=start_row + len(updates_by_month_df)
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.height = 8
    chart.width = 14

    ws.add_chart(chart, "K18")


def _build_methodology_sheet(wb, github_url):
    if "Methodology & Insights" in wb.sheetnames:
        del wb["Methodology & Insights"]

    ws = wb.create_sheet("Methodology & Insights")
    ws.column_dimensions["A"].width = 125

    title = ws.cell(row=1, column=1, value="METHODOLOGY, TIME-SERIES PATTERNS & DATA NOTES")
    title.font = Font(bold=True, color=WHITE, size=14)
    title.fill = PatternFill("solid", fgColor=DARK_NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 30

    text = f"""
APPROACH & METHODOLOGY
This dataset was collected through semi-automated Python pipeline combining
public app-store APIs, web scraping, and rule-based text processing.

1. PRIMARY SOURCES
   • iOS current metadata — Apple iTunes Lookup API
     Used for current version number, update date, developer, category,
     initial release date, release notes, and App Store URL.

   • iOS version history — public Apple App Store Version History pages
     Used to collect recent historical iOS version observations where visible.

   • Android current metadata — Google Play metadata via google-play-scraper
     Used for current Android version, update date, developer, category,
     initial release date, and current release notes where available.

   • Android version history — Uptodown old-version pages
     Used to collect historical Android version numbers and release/update dates.
     Release notes are usually unavailable from this source.

2. AUTOMATED STANDARDIZATION
   Release notes were processed using a deterministic Python rule-based classifier into:
   bug fixes/performance, UI/design, privacy/data policy, AI-related features,
   payments/monetization, personalization/recommendations, security/account safety,
   SDK/API/developer integration, new product feature, and other.

3. CROSS-PLATFORM DESIGN
   The final dataset includes 10 matched iOS/Android app pairs: Instagram, Spotify, WhatsApp, 
   Uber, DoorDash, PayPal, Amazon Shopping, Google Maps, Notion, and YouTube. Each row represents 
   one app-platform-version observation. iOS and Android versions were not forced into one-to-one 
   matches because version numbering systems and release schedules differ across platforms.

The final automated pipeline intentionally uses deterministic rule-based text classification rather 
than an external LLM API. This design improves reproducibility, interpretability, transparency, 
and auditability of the categorization process. Each update-category assignment can be directly 
traced to explicit keyword and rule logic within the Python pipeline.

LLMs were used only as development assistance during pipeline construction, debugging, 
and workflow refinement, not as part of the final automated dataset-generation pipeline.

GITHUB
{github_url}

TIME-SERIES AND INTERESTING PATTERNS
1. Maintenance-heavy updates dominate over time
   Apps such as Instagram, WhatsApp, Spotify, and YouTube frequently publish recurring stability fixes, 
   compatibility updates, and performance optimizations. This reflects the operational reality of 
   large-scale consumer applications that must continuously maintain reliability across devices, 
   operating-system versions, and user environments.

2. Update activity varies across months
   The number of app updates differs across months rather than remaining constant over time. 
   Some periods contain noticeably more updates, which may reflect maintenance periods, 
   coordinated release schedules, or periods of increased product development activity.

3. Feature-oriented updates appear less frequently but are more content-rich
   Feature-oriented updates occur less frequently than maintenance updates, but they typically 
   contain longer release notes and broader product changes. This suggests a release strategy 
   in which small maintenance updates occur continuously, while larger feature releases are deployed periodically.

4. Explicit AI terminology remains rare
   Explicit AI-related terminology appears infrequently in public release notes. This suggests 
   that AI functionality is often embedded within broader product updates, or that companies 
   do not explicitly market backend AI and machine-learning improvements in app-store changelogs.

DATA NOTES & CHALLENGES
• Neither Apple Developer API nor Google Play Store provides a complete official public 
  historical version-history API. As a result, multiple sources had to be combined.
• Some historical sources do not provide release notes and detailed changelogs. 
  This creates metadata incompleteness across observations.
• Public app-store metadata availability differs across platforms. 
  iOS sources generally provide richer release-note text, while Android 
  historical sources provide stronger version/date coverage.
• Missing values were retained transparently rather than fabricated
  in order to preserve research integrity and reproducibility.
• The dataset should be interpreted as a reproducible public-source dataset 
  rather than a complete official archive of all app updates.
"""

    for idx, line in enumerate(text.strip().split("\n"), start=2):
        cell = ws.cell(row=idx, column=1)
        cell.value = str(line)
        cell.number_format = "@"

        if line.strip().isupper() and len(line.strip()) > 3:
            cell.font = Font(bold=True, size=11, color=DARK_NAVY)
            cell.fill = PatternFill("solid", fgColor=PALE_BLUE)
        else:
            cell.font = Font(size=9, color=DARK_TEXT)

        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[idx].height = 18


def _section_title(ws, row, col, title, span):
    ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + span - 1)
    cell = ws.cell(row=row, column=col, value=title)
    cell.font = Font(bold=True, color=WHITE, size=11)
    cell.fill = PatternFill("solid", fgColor=DARK_NAVY)
    cell.alignment = Alignment(horizontal="left", vertical="center")


def _thin_border():
    side = Side(style="thin", color="D0D0D0")
    return Border(left=side, right=side, top=side, bottom=side)