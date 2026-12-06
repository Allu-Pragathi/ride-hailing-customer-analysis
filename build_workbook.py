"""Build the shareable Excel workbook from the project CSV outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import xlsxwriter

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "outputs" / "ride_hailing_review_analytics_2026-12-06"
OUTPUT_FILE = OUTPUT_DIR / "ride_hailing_customer_voice.xlsx"
FONT = "Helvetica Neue"
PRIMARY = "#233B50"
SECONDARY = "#336B87"
PALE = "#E5EEF2"
GRID = "#E6E9EC"
APPS = ["Gojek", "Grab", "Maxim"]
APP_COLORS = {"Gojek": "#168C78", "Grab": "#3979A8", "Maxim": "#D99B2B"}
RATING_COLORS = ["#B94743", "#DB805A", "#E3C75B", "#72A99A", "#347A6B"]
RAW_FILE = PROJECT_DIR / "data" / "raw" / "subride_reviews_raw.csv"
CLEAN_FILE = PROJECT_DIR / "data" / "processed" / "ride_hailing_reviews.csv"


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False)


def add_title(sheet, title: str, tab_name: str, last_column: int, workbook) -> None:
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 2.17)
    title_format = workbook.add_format({
        "font_name": FONT, "font_size": 14, "bold": True, "font_color": PRIMARY,
        "bottom": 1, "bottom_color": "#9FB3C0", "valign": "vcenter",
    })
    for column in range(1, last_column + 1):
        sheet.write_blank(1, column, None, title_format)
    sheet.write(1, 1, title, title_format)
    sheet.write(2, 1, tab_name, workbook.add_format({
        "font_name": FONT, "font_size": 9, "font_color": "#637381", "valign": "vcenter",
    }))
    sheet.set_row(1, 22)


def add_section(sheet, row: int, first_col: int, last_col: int, label: str, workbook) -> None:
    section_format = workbook.add_format({
        "font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY,
        "bg_color": PALE, "bottom": 1, "bottom_color": "#B8C9D2", "valign": "vcenter",
    })
    for column in range(first_col, last_col + 1):
        sheet.write_blank(row, column, None, section_format)
    sheet.write(row, first_col, label, section_format)
    sheet.set_row(row, 18)


def chart_style(chart, title: str, percent_axis: bool = False, legend: bool = True) -> None:
    chart.set_title({"name": title, "name_font": {"name": FONT, "size": 12, "color": PRIMARY}})
    chart.set_size({"width": 720, "height": 310})
    chart.set_chartarea({"border": {"none": True}, "fill": {"color": "#FFFFFF"}})
    chart.set_plotarea({"border": {"none": True}, "fill": {"color": "#FFFFFF"}})
    if legend:
        chart.set_legend({"position": "top", "font": {"name": FONT, "size": 9}})
    else:
        chart.set_legend({"none": True})
    chart.set_x_axis({
        "label_position": "low", "major_tick_mark": "none",
        "num_font": {"name": FONT, "size": 9},
        "line": {"color": "#AAB7C0", "width": 0.75},
    })
    axis = {
        "min": 0,
        "num_font": {"name": FONT, "size": 9},
        "major_gridlines": {"visible": True, "line": {"color": GRID, "width": 0.75}},
        "line": {"none": True},
    }
    if percent_axis:
        axis.update({"max": 1, "major_unit": 0.2, "num_format": "0%"})
    chart.set_y_axis(axis)


def add_table_header(sheet, row: int, first_col: int, labels: list[str], header_format) -> None:
    for offset, label in enumerate(labels):
        sheet.write(row, first_col + offset, label, header_format)
    sheet.set_row(row, 30)


def write_records(sheet, frame: pd.DataFrame, start_row: int, start_col: int, text_format, number_format) -> None:
    for row_offset, row in enumerate(frame.itertuples(index=False, name=None)):
        excel_row = start_row + row_offset
        for col_offset, value in enumerate(row):
            cell_format = text_format if isinstance(value, str) else number_format
            if value == "":
                sheet.write_blank(excel_row, start_col + col_offset, None, cell_format)
            elif isinstance(value, str):
                sheet.write_string(excel_row, start_col + col_offset, value, cell_format)
            else:
                sheet.write(excel_row, start_col + col_offset, value, cell_format)


def add_formula(sheet, row: int, col: int, formula: str, value, cell_format) -> None:
    sheet.write_formula(row, col, formula, cell_format, value)


def main() -> None:
    if not RAW_FILE.exists() or not CLEAN_FILE.exists():
        raise SystemExit("Raw or cleaned CSV missing. Run `python prepare_data.py` first.")

    raw = load_csv(RAW_FILE)
    clean = load_csv(CLEAN_FILE)
    app_summary = load_csv(PROJECT_DIR / "outputs" / "app_summary.csv")
    theme_summary = load_csv(PROJECT_DIR / "outputs" / "low_rating_themes.csv")
    theme_by_app = load_csv(PROJECT_DIR / "outputs" / "low_rating_themes_by_app.csv")
    tests = load_csv(PROJECT_DIR / "outputs" / "statistical_tests.csv")
    pairwise = load_csv(PROJECT_DIR / "outputs" / "pairwise_app_tests.csv")
    audit = load_csv(PROJECT_DIR / "outputs" / "data_quality_audit.csv")
    subjectivity_by_app = load_csv(PROJECT_DIR / "outputs" / "subjectivity_low_rating.csv")

    clean["rating"] = pd.to_numeric(clean["rating"], errors="raise").astype(int)
    clean["source_record_number"] = pd.to_numeric(clean["source_record_number"], errors="raise").astype(int)
    raw["score"] = pd.to_numeric(raw["score"], errors="raise").astype(int)
    raw["label"] = pd.to_numeric(raw["label"], errors="raise").astype(int)
    app_summary = app_summary.set_index("app").reindex(APPS).reset_index()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    workbook = xlsxwriter.Workbook(str(OUTPUT_FILE), {
        "strings_to_formulas": False,
        "strings_to_urls": False,
        "nan_inf_to_errors": False,
    })
    workbook.set_properties({
        "title": "Ride-Hailing Customer Voice",
        "subject": "Analysis of SubRide v2 ride-hailing app reviews",
        "author": "Customer review analytics project",
        "keywords": "data analytics, customer experience, ride hailing, reviews",
    })
    workbook.set_calc_mode("auto")

    fmt = {
        "body": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "valign": "vcenter"}),
        "wrap": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "valign": "vcenter", "text_wrap": True}),
        "number": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "num_format": "#,##0", "align": "right", "valign": "vcenter"}),
        "decimal": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "num_format": "0.00", "align": "right", "valign": "vcenter"}),
        "percent": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "num_format": "0.0%", "align": "right", "valign": "vcenter"}),
        "integer": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "num_format": "0", "align": "right", "valign": "vcenter"}),
        "pvalue": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "num_format": "0.000E+00", "align": "right", "valign": "vcenter"}),
        "header": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": "#FFFFFF", "bg_color": PRIMARY, "align": "center", "valign": "vcenter", "text_wrap": True, "bottom": 1, "bottom_color": "#FFFFFF"}),
        "section": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY, "bg_color": PALE, "bottom": 1, "bottom_color": "#B8C9D2", "valign": "vcenter"}),
        "note": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#34495E", "valign": "vcenter"}),
        "note_italic": workbook.add_format({"font_name": FONT, "font_size": 9, "italic": True, "font_color": "#637381", "valign": "vcenter"}),
        "title": workbook.add_format({"font_name": FONT, "font_size": 14, "bold": True, "font_color": PRIMARY, "bottom": 1, "bottom_color": "#9FB3C0", "valign": "vcenter"}),
        "tab": workbook.add_format({"font_name": FONT, "font_size": 9, "font_color": "#637381", "valign": "vcenter"}),
        "kpi_label": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY, "bg_color": "#F2F5F7", "valign": "vcenter"}),
        "kpi_count": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY, "bg_color": "#F2F5F7", "num_format": "#,##0", "valign": "vcenter"}),
        "kpi_decimal": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY, "bg_color": "#F2F5F7", "num_format": "0.00", "valign": "vcenter"}),
        "kpi_percent": workbook.add_format({"font_name": FONT, "font_size": 10, "bold": True, "font_color": PRIMARY, "bg_color": "#F2F5F7", "num_format": "0.0%", "valign": "vcenter"}),
        "hyperlink": workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#0563C1", "underline": 1, "valign": "vcenter"}),
    }

    # Dashboard
    dashboard = workbook.add_worksheet("Dashboard")
    add_title(dashboard, "Ride-Hailing Customer Voice", "Dashboard", 18, workbook)
    dashboard.set_tab_color(PRIMARY)
    for col in range(1, 19):
        dashboard.set_column(col, col, 12)
    dashboard.set_column("B:B", 18)
    cleaned_last = 5 + len(clean)
    total_reviews = len(clean)
    overall_mean = float(clean["rating"].mean())
    overall_low = float((clean["rating"] <= 2).mean())
    overall_high = float((clean["rating"] >= 4).mean())
    kpis = [
        ("B5", "B6", "Reviews", f"=COUNTA('Cleaned Data'!$B$6:$B${cleaned_last})", total_reviews, fmt["kpi_count"]),
        ("D5", "D6", "Average rating", f"=AVERAGE('Cleaned Data'!$D$6:$D${cleaned_last})", overall_mean, fmt["kpi_decimal"]),
        ("F5", "F6", "1–2 star share", f'=IFERROR(COUNTIF(\'Cleaned Data\'!$D$6:$D${cleaned_last},"<=2")/COUNTA(\'Cleaned Data\'!$B$6:$B${cleaned_last}),"n.a.")', overall_low, fmt["kpi_percent"]),
        ("H5", "H6", "4–5 star share", f'=IFERROR(COUNTIF(\'Cleaned Data\'!$D$6:$D${cleaned_last},">=4")/COUNTA(\'Cleaned Data\'!$B$6:$B${cleaned_last}),"n.a.")', overall_high, fmt["kpi_percent"]),
    ]
    for label_cell, value_cell, label, formula, cached, value_fmt in kpis:
        dashboard.write(label_cell, label, fmt["kpi_label"])
        dashboard.write_formula(value_cell, formula, value_fmt, cached)
    dashboard.set_row(4, 20)
    dashboard.set_row(5, 28)
    add_section(dashboard, 7, 1, 18, "What stands out", workbook)
    dashboard.merge_range(8, 1, 8, 18, "Gojek contributes 56.4% of the sample, so within-app shares are more useful than comparing raw review counts.", fmt["note"])
    dashboard.merge_range(9, 1, 9, 18, "Maxim has the highest average rating (3.09) and the highest 4–5 star share (48.9%) in this dataset.", fmt["note"])
    dashboard.merge_range(10, 1, 10, 18, "Driver and app/technology keywords are the most common flags in low-rated reviews. Topic flags overlap.", fmt["note"])
    dashboard.merge_range(11, 1, 11, 18, "Collection window: Nov 2024–Mar 2025. Individual review dates are not supplied.", fmt["note_italic"])
    for row in range(8, 12):
        dashboard.set_row(row, 20)
    add_section(dashboard, 13, 1, 18, "Rating and customer feedback patterns", workbook)

    # App Analysis
    app_sheet = workbook.add_worksheet("App Analysis")
    add_title(app_sheet, "App Rating Analysis", "App Analysis", 16, workbook)
    app_sheet.set_tab_color(SECONDARY)
    app_sheet.set_column("B:B", 17)
    app_sheet.set_column("C:C", 12)
    app_sheet.set_column("D:D", 14)
    app_sheet.set_column("E:G", 14)
    app_sheet.set_column("H:H", 15)
    app_sheet.set_column("I:O", 16)
    app_sheet.set_column("P:Q", 16)
    add_section(app_sheet, 4, 1, 16, "App rating summary", workbook)
    summary_headers = ["App", "Reviews", "Sample share", "Average rating", "Mean CI lower", "Mean CI upper", "1–2 star reviews", "1–2 star share", "Wilson CI lower", "Wilson CI upper", "4–5 star reviews", "4–5 star share", "4–5 minus 1–2 share", "Subjective share", "Mean CI +", "Mean CI –"]
    add_table_header(app_sheet, 5, 1, summary_headers, fmt["header"])
    app_index = {name: i for i, name in enumerate(APPS)}
    rating_counts: dict[str, list[int]] = {}
    for i, app in enumerate(APPS):
        app_values = clean.loc[clean["app"].eq(app), "rating"]
        counts = [int((app_values == rating).sum()) for rating in range(1, 6)]
        rating_counts[app] = counts
        app_row = 6 + i
        dist_row = 14 + i
        info = app_summary.iloc[i]
        n = int(info["reviews"])
        avg = float(info["average_rating"])
        mean_low = float(info["mean_rating_ci_95_low"])
        mean_high = float(info["mean_rating_ci_95_high"])
        low_n = int(info["low_rating_reviews"])
        low_share = float(info["low_rating_share"])
        low_ci_low = float(info["low_rating_ci_95_low"])
        low_ci_high = float(info["low_rating_ci_95_high"])
        high_n = int(info["high_rating_reviews"])
        high_share = float(info["high_rating_share"])
        subjectivity_share = float(info["subjective_review_share"])
        app_sheet.write(app_row, 1, app, fmt["body"])
        formulas = [
            (2, f"=SUM(C{dist_row + 1}:G{dist_row + 1})", n, fmt["number"]),
            (3, f'=IFERROR(C{app_row + 1}/COUNTA(\'Cleaned Data\'!$B$6:$B${cleaned_last}),"n.a.")', float(info["sample_share"]), fmt["percent"]),
            (4, f"=(C{dist_row + 1}+2*D{dist_row + 1}+3*E{dist_row + 1}+4*F{dist_row + 1}+5*G{dist_row + 1})/C{app_row + 1}", avg, fmt["decimal"]),
            (5, "", mean_low, fmt["decimal"]),
            (6, "", mean_high, fmt["decimal"]),
            (7, f"=C{dist_row + 1}+D{dist_row + 1}", low_n, fmt["number"]),
            (8, f'=IFERROR(H{app_row + 1}/C{app_row + 1},"n.a.")', low_share, fmt["percent"]),
            (9, f'=IFERROR((I{app_row + 1}+3.8416/(2*C{app_row + 1}))/(1+3.8416/C{app_row + 1})-1.96*SQRT(I{app_row + 1}*(1-I{app_row + 1})/C{app_row + 1}+3.8416/(4*C{app_row + 1}^2))/(1+3.8416/C{app_row + 1}),"n.a.")', low_ci_low, fmt["percent"]),
            (10, f'=IFERROR((I{app_row + 1}+3.8416/(2*C{app_row + 1}))/(1+3.8416/C{app_row + 1})+1.96*SQRT(I{app_row + 1}*(1-I{app_row + 1})/C{app_row + 1}+3.8416/(4*C{app_row + 1}^2))/(1+3.8416/C{app_row + 1}),"n.a.")', low_ci_high, fmt["percent"]),
            (11, f"=F{dist_row + 1}+G{dist_row + 1}", high_n, fmt["number"]),
            (12, f'=IFERROR(L{app_row + 1}/C{app_row + 1},"n.a.")', high_share, fmt["percent"]),
            (13, f'=IFERROR(M{app_row + 1}-I{app_row + 1},"n.a.")', high_share - low_share, fmt["percent"]),
            (14, f'=IFERROR(COUNTIFS(\'Cleaned Data\'!$C$6:$C${cleaned_last},B{app_row + 1},\'Cleaned Data\'!$G$6:$G${cleaned_last},"Subjective")/C{app_row + 1},"n.a.")', subjectivity_share, fmt["percent"]),
            (15, f"=E{app_row + 1}-F{app_row + 1}", avg - mean_low, fmt["decimal"]),
            (16, f"=G{app_row + 1}-E{app_row + 1}", mean_high - avg, fmt["decimal"]),
        ]
        for col, formula, cached, cell_format in formulas:
            if formula:
                add_formula(app_sheet, app_row, col, formula, cached, cell_format)
            else:
                app_sheet.write(app_row, col, cached, cell_format)
        app_sheet.set_row(app_row, 18)

    add_section(app_sheet, 12, 1, 11, "Rating counts and within-app shares", workbook)
    distribution_headers = ["App", 1, 2, 3, 4, 5, "1 star share", "2 star share", "3 star share", "4 star share", "5 star share"]
    add_table_header(app_sheet, 13, 1, ["App", "1 star", "2 star", "3 star", "4 star", "5 star", "1 star share", "2 star share", "3 star share", "4 star share", "5 star share"], fmt["header"])
    for i, app in enumerate(APPS):
        row = 14 + i
        app_excel_row = 7 + i
        app_sheet.write(row, 1, app, fmt["body"])
        total = len(clean.loc[clean["app"].eq(app)])
        for j, count in enumerate(rating_counts[app]):
            app_sheet.write(row, 2 + j, count, fmt["number"])
        for j, count in enumerate(rating_counts[app]):
            share = count / total if total else 0
            add_formula(app_sheet, row, 7 + j, f'=IFERROR({chr(67+j)}{row+1}/SUM($C{row+1}:$G{row+1}),"n.a.")', share, fmt["percent"])
    app_sheet.freeze_panes(6, 1)

    # Statistical comparisons
    stats_sheet = workbook.add_worksheet("Statistical Tests")
    add_title(stats_sheet, "Statistical Comparisons", "Statistical Tests", 9, workbook)
    stats_sheet.set_tab_color(SECONDARY)
    for column, width in {"B:B": 32, "C:C": 36, "D:D": 13, "E:E": 15, "F:F": 10,
                          "G:G": 17, "H:H": 24, "I:I": 20, "J:J": 54}.items():
        stats_sheet.set_column(column, width)
    add_section(stats_sheet, 4, 1, 9, "Omnibus and association comparisons", workbook)
    test_headers = ["Comparison", "Method", "n", "Statistic", "df", "p-value", "Effect size", "Effect size value", "Diagnostic"]
    add_table_header(stats_sheet, 5, 1, test_headers, fmt["header"])
    for i, row in tests.iterrows():
        excel_row = 6 + i
        stats_sheet.write(excel_row, 1, row["comparison"], fmt["wrap"])
        stats_sheet.write(excel_row, 2, row["method"], fmt["wrap"])
        stats_sheet.write_number(excel_row, 3, int(row["n"]), fmt["number"])
        stats_sheet.write_number(excel_row, 4, float(row["statistic"]), fmt["decimal"])
        stats_sheet.write_number(excel_row, 5, int(row["degrees_of_freedom"]), fmt["integer"])
        stats_sheet.write_number(excel_row, 6, float(row["p_value"]), fmt["pvalue"])
        stats_sheet.write(excel_row, 7, row["effect_size_name"], fmt["body"])
        stats_sheet.write_number(excel_row, 8, float(row["effect_size"]), fmt["decimal"])
        stats_sheet.write(excel_row, 9, row["diagnostic"], fmt["wrap"])
        stats_sheet.set_row(excel_row, 48)

    add_section(stats_sheet, 10, 1, 8, "Pairwise app rating tests", workbook)
    pair_headers = ["App A", "App B", "n A", "n B", "Mann–Whitney U", "p-value", "Rank-biserial correlation", "Holm-adjusted p-value"]
    add_table_header(stats_sheet, 11, 1, pair_headers, fmt["header"])
    for i, row in pairwise.iterrows():
        excel_row = 12 + i
        stats_sheet.write(excel_row, 1, row["app_a"], fmt["body"])
        stats_sheet.write(excel_row, 2, row["app_b"], fmt["body"])
        stats_sheet.write_number(excel_row, 3, int(row["n_app_a"]), fmt["number"])
        stats_sheet.write_number(excel_row, 4, int(row["n_app_b"]), fmt["number"])
        stats_sheet.write_number(excel_row, 5, float(row["mann_whitney_u"]), fmt["decimal"])
        stats_sheet.write_number(excel_row, 6, float(row["p_value"]), fmt["pvalue"])
        stats_sheet.write_number(excel_row, 7, float(row["rank_biserial_correlation"]), fmt["decimal"])
        stats_sheet.write_number(excel_row, 8, float(row["p_value_holm"]), fmt["pvalue"])
        stats_sheet.set_row(excel_row, 20)
    stats_sheet.merge_range(16, 1, 16, 9, "P-values describe associations in this self-selected sample; they are not evidence of population representativeness.", fmt["note_italic"])
    stats_sheet.set_row(16, 24)
    stats_sheet.freeze_panes(6, 1)

    # Theme analysis
    theme_sheet = workbook.add_worksheet("Theme Analysis")
    add_title(theme_sheet, "Exploratory Review Topics", "Theme Analysis", 13, workbook)
    theme_sheet.set_tab_color(SECONDARY)
    for col, width in {"B:B": 29, "C:D": 17, "E:E": 15, "F:G": 16, "H:H": 15, "I:J": 16, "K:K": 15, "L:M": 16, "N:N": 15}.items():
        theme_sheet.set_column(col, width)
    add_section(theme_sheet, 4, 1, 13, "Keyword match rates among low-rated reviews", workbook)
    theme_headers = ["Theme", "All mentions", "Low-rating denominator", "Overall share", "Gojek mentions", "Gojek low-rating n", "Gojek share", "Grab mentions", "Grab low-rating n", "Grab share", "Maxim mentions", "Maxim low-rating n", "Maxim share"]
    add_table_header(theme_sheet, 5, 1, theme_headers, fmt["header"])
    for i, row in theme_summary.iterrows():
        excel_row = 6 + i
        theme_sheet.write(excel_row, 1, row["theme"], fmt["body"])
        theme_sheet.write_number(excel_row, 2, int(row["reviews_mentioning_theme"]), fmt["number"])
        theme_sheet.write_number(excel_row, 3, int(row["low_rating_review_denominator"]), fmt["number"])
        theme_sheet.write_number(excel_row, 4, float(row["share_of_low_rating_reviews"]), fmt["percent"])
        by_app = theme_by_app.loc[theme_by_app["theme"].eq(row["theme"])].set_index("app")
        for offset, app in enumerate(APPS):
            match = by_app.loc[app]
            base_col = 5 + offset * 3
            theme_sheet.write_number(excel_row, base_col, int(match["reviews_mentioning_theme"]), fmt["number"])
            theme_sheet.write_number(excel_row, base_col + 1, int(match["low_rating_review_denominator"]), fmt["number"])
            theme_sheet.write_number(excel_row, base_col + 2, float(match["share_of_low_rating_reviews"]), fmt["percent"])
        theme_sheet.set_row(excel_row, 20)
    for col in ["E7:E11", "H7:H11", "K7:K11", "N7:N11"]:
        theme_sheet.conditional_format(col, {"type": "3_color_scale", "min_color": "#FFF4D6", "mid_color": "#F1B65C", "max_color": "#A53F2B"})
    add_section(theme_sheet, 13, 1, 13, "Theme keyword rules", workbook)
    theme_sheet.write(14, 1, "Theme", fmt["header"])
    theme_sheet.merge_range(14, 2, 14, 13, "Keywords searched in provided English translations", fmt["header"])
    theme_sheet.set_row(14, 30)
    keyword_rules = [
        ("Driver experience", "driver, rider, rude, polite, attitude"),
        ("Waiting and trip issues", "wait, waiting, late, delay, pickup, pick up, cancel"),
        ("Fare and payment", "price, cost, fare, charge, payment, pay, expensive, fee"),
        ("App and technology", "app, application, error, crash, gps, map, interface"),
        ("Customer support", "support, help, contact, complaint, response"),
    ]
    wrap_format = workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "text_wrap": True, "valign": "vcenter"})
    for i, (theme, words) in enumerate(keyword_rules, start=15):
        theme_sheet.write(i, 1, theme, fmt["body"])
        theme_sheet.merge_range(i, 2, i, 13, words, wrap_format)
        theme_sheet.set_row(i, 22)
    theme_sheet.freeze_panes(6, 1)

    # Subjectivity and rating analysis
    label_sheet = workbook.add_worksheet("Label Analysis")
    add_title(label_sheet, "Subjectivity and Rating", "Label Analysis", 6, workbook)
    label_sheet.set_tab_color(SECONDARY)
    label_sheet.set_column("B:B", 23)
    label_sheet.set_column("C:G", 18)
    add_section(label_sheet, 4, 1, 6, "Overall rating shares by language label", workbook)
    add_table_header(label_sheet, 5, 1, ["Subjectivity", "Reviews", "1–2 star reviews", "1–2 star share", "4–5 star reviews", "4–5 star share"], fmt["header"])
    for i, label in enumerate(["Objective", "Subjective"]):
        row = 6 + i
        subgroup = clean.loc[clean["subjectivity"].eq(label)]
        total = len(subgroup)
        low = int((subgroup["rating"] <= 2).sum())
        high = int((subgroup["rating"] >= 4).sum())
        label_sheet.write(row, 1, label, fmt["body"])
        add_formula(label_sheet, row, 2, f'=COUNTIF(\'Cleaned Data\'!$G$6:$G${cleaned_last},B{row+1})', total, fmt["number"])
        add_formula(label_sheet, row, 3, f'=COUNTIFS(\'Cleaned Data\'!$G$6:$G${cleaned_last},B{row+1},\'Cleaned Data\'!$D$6:$D${cleaned_last},"<=2")', low, fmt["number"])
        add_formula(label_sheet, row, 4, f'=IFERROR(D{row+1}/C{row+1},"n.a.")', low / total if total else 0, fmt["percent"])
        add_formula(label_sheet, row, 5, f'=COUNTIFS(\'Cleaned Data\'!$G$6:$G${cleaned_last},B{row+1},\'Cleaned Data\'!$D$6:$D${cleaned_last},">=4")', high, fmt["number"])
        add_formula(label_sheet, row, 6, f'=IFERROR(F{row+1}/C{row+1},"n.a.")', high / total if total else 0, fmt["percent"])
    add_section(label_sheet, 11, 1, 3, "App-level low-rating shares", workbook)
    add_table_header(label_sheet, 12, 1, ["App", "Objective", "Subjective"], fmt["header"])
    app_label_rows: dict[tuple[str, str], pd.Series] = {}
    for _, row in subjectivity_by_app.iterrows():
        app_label_rows[(row["app"], row["subjectivity"])] = row
    for i, app in enumerate(APPS):
        excel_row = 13 + i
        label_sheet.write(excel_row, 1, app, fmt["body"])
        for j, label in enumerate(["Objective", "Subjective"]):
            source = app_label_rows[(app, label)]
            denom = int(source["reviews"])
            low = int(source["low_rating_reviews"])
            col_letter = "C" if label == "Objective" else "D"
            formula = (
                f'=IFERROR(COUNTIFS(\'Cleaned Data\'!$C$6:$C${cleaned_last},$B{excel_row+1},'
                f'\'Cleaned Data\'!$G$6:$G${cleaned_last},{col_letter}$13,'
                f'\'Cleaned Data\'!$D$6:$D${cleaned_last},"<=2")/'
                f'COUNTIFS(\'Cleaned Data\'!$C$6:$C${cleaned_last},$B{excel_row+1},'
                f'\'Cleaned Data\'!$G$6:$G${cleaned_last},{col_letter}$13),"n.a.")'
            )
            add_formula(label_sheet, excel_row, 2 + j, formula, low / denom if denom else 0, fmt["percent"])
    add_section(label_sheet, 19, 1, 6, "App and subjectivity detail", workbook)
    add_table_header(label_sheet, 20, 1, ["App", "Subjectivity", "Reviews", "1–2 star reviews", "1–2 star share", "4–5 star share"], fmt["header"])
    for i, row in subjectivity_by_app.iterrows():
        excel_row = 21 + i
        label_sheet.write(excel_row, 1, row["app"], fmt["body"])
        label_sheet.write(excel_row, 2, row["subjectivity"], fmt["body"])
        label_sheet.write_number(excel_row, 3, int(row["reviews"]), fmt["number"])
        label_sheet.write_number(excel_row, 4, int(row["low_rating_reviews"]), fmt["number"])
        label_sheet.write_number(excel_row, 5, float(row["low_rating_share"]), fmt["percent"])
        label_sheet.write_number(excel_row, 6, float(row["high_rating_share"]), fmt["percent"])
    label_sheet.freeze_panes(6, 1)

    # Raw and cleaned input sheets
    raw_sheet = workbook.add_worksheet("Raw Data")
    add_title(raw_sheet, "Raw SubRide Reviews", "Raw Data", 5, workbook)
    raw_sheet.set_column("B:B", 12)
    raw_sheet.set_column("C:C", 13)
    raw_sheet.set_column("D:E", 62)
    raw_sheet.set_column("F:F", 12)
    raw_headers = ["score", "app", "review", "translated_review", "label"]
    add_table_header(raw_sheet, 4, 1, raw_headers, fmt["header"])
    raw_text = workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "text_wrap": True, "valign": "vcenter"})
    for i, row in enumerate(raw.itertuples(index=False, name=None), start=5):
        for j, value in enumerate(row, start=1):
            if j in (1, 5):
                raw_sheet.write_number(i, j, int(value), fmt["integer"])
            else:
                raw_sheet.write_string(i, j, str(value), raw_text)
        raw_sheet.set_row(i, 30)
    raw_sheet.autofilter(4, 1, 4 + len(raw), 5)
    raw_sheet.freeze_panes(5, 1)

    clean_sheet = workbook.add_worksheet("Cleaned Data")
    add_title(clean_sheet, "Cleaned Ride-Hailing Reviews", "Cleaned Data", 6, workbook)
    clean_sheet.set_column("B:B", 19)
    clean_sheet.set_column("C:C", 13)
    clean_sheet.set_column("D:D", 12)
    clean_sheet.set_column("E:F", 62)
    clean_sheet.set_column("G:G", 17)
    clean_headers = ["source_record_number", "app", "rating", "review_original", "review_english", "subjectivity"]
    add_table_header(clean_sheet, 4, 1, clean_headers, fmt["header"])
    clean_text = workbook.add_format({"font_name": FONT, "font_size": 10, "font_color": "#24323D", "text_wrap": True, "valign": "vcenter"})
    for i, row in enumerate(clean.itertuples(index=False, name=None), start=5):
        clean_sheet.write_number(i, 1, int(row[0]), fmt["number"])
        clean_sheet.write_string(i, 2, str(row[1]), fmt["body"])
        clean_sheet.write_number(i, 3, int(row[2]), fmt["integer"])
        clean_sheet.write_string(i, 4, str(row[3]), clean_text)
        clean_sheet.write_string(i, 5, str(row[4]), clean_text)
        clean_sheet.write_string(i, 6, str(row[5]), fmt["body"])
        clean_sheet.set_row(i, 30)
    clean_sheet.autofilter(4, 1, 4 + len(clean), 6)
    clean_sheet.freeze_panes(5, 1)

    # Source metadata, cleaning details, quality checks, and definitions
    audit_sheet = workbook.add_worksheet("Data Audit")
    add_title(audit_sheet, "Dataset Notes and Quality Audit", "Data Audit", 4, workbook)
    audit_sheet.set_tab_color("#9FB3C0")
    audit_sheet.set_column("B:B", 30)
    audit_sheet.set_column("C:C", 20)
    audit_sheet.set_column("D:D", 63)
    audit_sheet.set_column("E:E", 52)
    add_section(audit_sheet, 4, 1, 2, "Dataset source", workbook)
    source_items = [
        ("Dataset", "SubRide: Subjectivity Detection in Ride-Hailing App Reviews, version 2"),
        ("Authors", "Violeta Arifin, Yuriashi Adelia Putri, and Richard Wiputra"),
        ("Source URL", "https://data.mendeley.com/datasets/3gsbkm8p8r/2"),
        ("DOI", "https://doi.org/10.17632/3gsbkm8p8r.2"),
        ("License", "CC BY 4.0"),
        ("Collection window", "November 2024 to March 2025; per-review dates are not supplied"),
    ]
    for i, (label, value) in enumerate(source_items, start=5):
        audit_sheet.write(i, 1, label, fmt["kpi_label"])
        if label == "Source URL":
            audit_sheet.write_url(i, 2, value, fmt["hyperlink"], string="SubRide v2 on Mendeley Data")
        elif label == "DOI":
            audit_sheet.write_url(i, 2, value, fmt["hyperlink"], string=value)
        else:
            audit_sheet.write(i, 2, value, fmt["body"])
        audit_sheet.set_row(i, 20)
    add_section(audit_sheet, 12, 1, 2, "Cleaning rules", workbook)
    cleaning = [
        ("Source row ID", "1-based record order in the consolidated source CSV, retained for traceability."),
        ("Rating", "Converted the source score to an integer and retained values 1–5."),
        ("Subjectivity", "Mapped source label 1 to Subjective and 0 to Objective."),
        ("Review text", "Trimmed leading/trailing whitespace; preserved Indonesian text and the supplied translation."),
    ]
    for i, (label, detail) in enumerate(cleaning, start=13):
        audit_sheet.write(i, 1, label, fmt["kpi_label"])
        audit_sheet.write(i, 2, detail, fmt["body"])
        audit_sheet.set_row(i, 20)
    add_section(audit_sheet, 18, 1, 3, "Data quality audit", workbook)
    add_table_header(audit_sheet, 19, 1, list(audit.columns), fmt["header"])
    for i, row in enumerate(audit.itertuples(index=False, name=None), start=20):
        audit_sheet.write(i, 1, str(row[0]), fmt["body"])
        audit_sheet.write_number(i, 2, int(row[1]), fmt["number"])
        audit_sheet.write(i, 3, str(row[2]), fmt["wrap"])
        audit_sheet.set_row(i, 22)
    dict_start = 22 + len(audit)
    add_section(audit_sheet, dict_start - 1, 1, 4, "Data dictionary", workbook)
    add_table_header(audit_sheet, dict_start, 1, ["Field", "Type", "Definition", "Cleaning or source note"], fmt["header"])
    dictionary = [
        ("score / rating", "Integer", "User star score on a 1–5 scale.", "Raw field score; cleaned field rating."),
        ("app", "Text", "Ride-hailing app named in the source row.", "Trimmed in cleaned data."),
        ("review / review_original", "Text", "Original Indonesian review text.", "Raw field review; cleaned field review_original."),
        ("translated_review / review_english", "Text", "English translation provided with the dataset.", "Raw and cleaned text retained separately."),
        ("label / subjectivity", "Category", "Human-assigned objective or subjective language label.", "Raw 0/1 maps to Objective/Subjective."),
        ("source_record_number", "Integer", "Record order in the consolidated source CSV.", "Added to the cleaned file for lineage."),
    ]
    for i, row in enumerate(dictionary, start=dict_start + 1):
        for j, value in enumerate(row, start=1):
            audit_sheet.write(i, j, value, fmt["wrap"] if j >= 3 else fmt["body"])
        audit_sheet.set_row(i, 30)
    audit_sheet.freeze_panes(5, 1)

    # Source-linked dashboard charts
    rating_chart = workbook.add_chart({"type": "column", "subtype": "percent_stacked"})
    for j, rating in enumerate(range(1, 6)):
        rating_chart.add_series({
            "name": f"{rating} star",
            "categories": "='App Analysis'!$B$15:$B$17",
            "values": f"='App Analysis'!${chr(72+j)}$15:${chr(72+j)}$17",
            "fill": {"color": RATING_COLORS[j]},
            "border": {"none": True},
        })
    chart_style(rating_chart, "Within-app star rating distribution", percent_axis=True)
    rating_chart.set_y_axis({"min": 0, "max": 1, "major_unit": 0.2, "num_format": "0%", "num_font": {"name": FONT, "size": 9}, "major_gridlines": {"visible": True, "line": {"color": GRID, "width": 0.75}}, "line": {"none": True}})
    dashboard.insert_chart("B15", rating_chart)

    mean_chart = workbook.add_chart({"type": "column"})
    mean_chart.add_series({
        "name": "Average rating",
        "categories": "='App Analysis'!$B$7:$B$9",
        "values": "='App Analysis'!$E$7:$E$9",
        "fill": {"color": SECONDARY},
        "border": {"none": True},
        "data_labels": {"value": True, "num_format": "0.00", "position": "outside_end"},
        "y_error_bars": {
            "type": "custom",
            "plus_values": "='App Analysis'!$P$7:$P$9",
            "minus_values": "='App Analysis'!$Q$7:$Q$9",
            "end_style": 1,
            "line": {"color": PRIMARY, "width": 1},
        },
    })
    chart_style(mean_chart, "Average rating with 95% bootstrap interval", legend=False)
    mean_chart.set_y_axis({"min": 0, "max": 5, "major_unit": 1, "num_format": "0.0", "num_font": {"name": FONT, "size": 9}, "major_gridlines": {"visible": True, "line": {"color": GRID, "width": 0.75}}, "line": {"none": True}})
    dashboard.insert_chart("K15", mean_chart)

    theme_chart = workbook.add_chart({"type": "column"})
    for app, col, color in [("Gojek", "H", APP_COLORS["Gojek"]), ("Grab", "K", APP_COLORS["Grab"]), ("Maxim", "N", APP_COLORS["Maxim"])]:
        theme_chart.add_series({
            "name": app,
            "categories": "='Theme Analysis'!$B$7:$B$11",
            "values": f"='Theme Analysis'!${col}$7:${col}$11",
            "fill": {"color": color},
            "border": {"none": True},
        })
    chart_style(theme_chart, "Theme keyword rates within low-rated reviews", percent_axis=True)
    theme_chart.set_y_axis({"min": 0, "max": 1, "major_unit": 0.2, "num_format": "0%", "num_font": {"name": FONT, "size": 9}, "major_gridlines": {"visible": True, "line": {"color": GRID, "width": 0.75}}, "line": {"none": True}})
    theme_chart.set_x_axis({"label_position": "low", "text_axis": True, "num_font": {"name": FONT, "size": 8}, "line": {"color": "#AAB7C0", "width": 0.75}})
    dashboard.insert_chart("B31", theme_chart)

    label_chart = workbook.add_chart({"type": "column"})
    label_chart.add_series({"name": "Objective", "categories": "='Label Analysis'!$B$14:$B$16", "values": "='Label Analysis'!$C$14:$C$16", "fill": {"color": "#D9A84E"}, "border": {"none": True}})
    label_chart.add_series({"name": "Subjective", "categories": "='Label Analysis'!$B$14:$B$16", "values": "='Label Analysis'!$D$14:$D$16", "fill": {"color": SECONDARY}, "border": {"none": True}})
    chart_style(label_chart, "Low-rating share by subjectivity label", percent_axis=True)
    label_chart.set_y_axis({"min": 0, "max": 1, "major_unit": 0.2, "num_format": "0%", "num_font": {"name": FONT, "size": 9}, "major_gridlines": {"visible": True, "line": {"color": GRID, "width": 0.75}}, "line": {"none": True}})
    dashboard.insert_chart("K31", label_chart)

    workbook.close()
    print(f"Workbook created: {OUTPUT_FILE}")
    print(f"Raw records: {len(raw):,}; cleaned records: {len(clean):,}; charts: 4")


if __name__ == "__main__":
    main()
