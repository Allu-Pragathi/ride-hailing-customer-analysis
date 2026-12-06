"""Build an editable four-page Power BI project for the SubRide review sample."""

from __future__ import annotations

import base64
import hashlib
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "processed" / "ride_hailing_reviews.csv"
OUT = ROOT / "outputs" / "powerbi"
PROJECT = "RideHailingCustomerExperience"
REPORT = f"{PROJECT}.Report"
MODEL = f"{PROJECT}.SemanticModel"

SCHEMAS = {
    "pbip": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "pbism": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "pbir": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "version": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "report": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.2.0/schema.json",
    "pages": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    "page": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
    "visual": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.7.0/schema.json",
}
PALETTE = ["#0F766E", "#2563EB", "#E9A23B", "#D45D5D", "#7C65A9", "#4D7C91"]
THEMES = {
    "Driver experience": ["driver", "rider", "rude", "polite", "attitude"],
    "Waiting and trip issues": ["wait", "waiting", "late", "delay", "pickup", "pick up", "cancel"],
    "Fare and payment": ["price", "cost", "fare", "charge", "payment", "pay", "expensive", "fee"],
    "App and technology": ["app", "application", "error", "crash", "gps", "map", "interface"],
    "Customer support": ["support", "help", "contact", "complaint", "response"],
}


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def stable_id(label: str) -> str:
    return hashlib.sha1(label.encode("utf-8")).hexdigest()[:20]


def dax_line(expression: str) -> str:
    value = " ".join(line.strip() for line in expression.strip().splitlines())
    if len(value) <= 160:
        return value
    formatted = textwrap.dedent(expression).strip()
    return "```\n" + textwrap.indent(formatted, "            ") + "\n            ```"


def measure_tmdl(name: str, expression: str, format_string: str, folder: str, description: str) -> str:
    return (
        f"    /// {description}\n"
        f"    measure '{name}' = {dax_line(expression)}\n"
        f"        formatString: {format_string}\n"
        f"        displayFolder: '{folder}'\n\n"
    )


def contains_any(terms: list[str], variable: str = "_text") -> str:
    return " || ".join(f'CONTAINSSTRING({variable}, "{term}")' for term in terms)


def theme_expression() -> str:
    branches = []
    for theme, terms in THEMES.items():
        keyword_match = (" ||\n" + " " * 28).join(
            f'CONTAINSSTRING(_text, "{term}")' for term in terms
        )
        branches.append(f'                        "{theme}",\n                        {keyword_match}')
    switch = ",\n".join(branches + ["                        FALSE()"])
    return f"""VAR _theme = SELECTEDVALUE('Themes'[Theme])
RETURN
    IF(
        ISBLANK(_theme),
        BLANK(),
        CALCULATE(
            [Total Reviews],
            REMOVEFILTERS('Reviews'[Rating]),
            'Reviews'[Rating] <= 2,
            FILTER(
                ALL('Reviews'[English Review]),
                VAR _text = LOWER('Reviews'[English Review])
                RETURN
                    SWITCH(
                        _theme,
{switch}
                    )
            )
        )
    )"""


def any_topic_expression() -> str:
    terms = sorted({term for topic_terms in THEMES.values() for term in topic_terms})
    keyword_match = (" ||\n" + " " * 20).join(
        f'CONTAINSSTRING(_text, "{term}")' for term in terms
    )
    return f"""CALCULATE(
        DISTINCTCOUNT('Reviews'[Source Record Number]),
        REMOVEFILTERS('Reviews'[Rating]),
        'Reviews'[Rating] <= 2,
        FILTER(
            ALL('Reviews'[English Review]),
            VAR _text = LOWER('Reviews'[English Review])
            RETURN
                {keyword_match}
        )
    )"""


def measures_tmdl() -> str:
    measures = [
        ("Total Reviews", "COUNTROWS('Reviews')", "#,##0", "01 Core", "Count of reviews in the current filter context."),
        ("Reviews Excluding Rating Filter", "CALCULATE([Total Reviews], REMOVEFILTERS('Reviews'[Rating]))", "#,##0", "01 Core", "Review count with star-rating selection removed."),
        ("Average Rating", "AVERAGE('Reviews'[Rating])", "0.00", "01 Core", "Mean star rating on the 1 to 5 scale."),
        ("Median Rating", "MEDIAN('Reviews'[Rating])", "0.0", "01 Core", "Median star rating; useful alongside the mean for an ordinal scale."),
        ("Rating Standard Deviation", "STDEV.P('Reviews'[Rating])", "0.00", "01 Core", "Population standard deviation in the observed review sample."),
        ("Low-Star Reviews", "CALCULATE([Total Reviews], REMOVEFILTERS('Reviews'[Rating]), 'Reviews'[Rating] <= 2)", "#,##0", "02 Rating Mix", "Count of 1 to 2 star reviews, ignoring a rating slicer."),
        ("Low-Star Share", "DIVIDE([Low-Star Reviews], [Reviews Excluding Rating Filter])", "0.0%", "02 Rating Mix", "Share of reviews rated 1 or 2, ignoring a rating slicer."),
        ("High-Star Reviews", "CALCULATE([Total Reviews], REMOVEFILTERS('Reviews'[Rating]), 'Reviews'[Rating] >= 4)", "#,##0", "02 Rating Mix", "Count of 4 to 5 star reviews, ignoring a rating slicer."),
        ("High-Star Share", "DIVIDE([High-Star Reviews], [Reviews Excluding Rating Filter])", "0.0%", "02 Rating Mix", "Share of reviews rated 4 or 5, ignoring a rating slicer."),
        ("High-Low Share Gap", "[High-Star Share] - [Low-Star Share]", "+0.0%;-0.0%;0.0%", "02 Rating Mix", "High-star share minus low-star share; descriptive, not a satisfaction score."),
        ("Rating Share", "DIVIDE([Total Reviews], CALCULATE([Total Reviews], REMOVEFILTERS('Reviews'[Rating])))", "0.0%", "02 Rating Mix", "Share in a star category within the current app and label context."),
        ("App Sample Share", "DIVIDE([Reviews Excluding Rating Filter], CALCULATE([Reviews Excluding Rating Filter], REMOVEFILTERS('Reviews'[App])))", "0.0%", "03 App Comparison", "App's share of the currently selected review sample."),
        ("Average Rating vs All Apps", "[Average Rating] - CALCULATE([Average Rating], REMOVEFILTERS('Reviews'[App]))", "+0.00;-0.00;0.00", "03 App Comparison", "Difference from the all-app mean under other active filters."),
        ("App Rating Rank", "RANKX(ALLSELECTED('Reviews'[App]), [Average Rating], , DESC, DENSE)", "0", "03 App Comparison", "Ranks apps by mean rating within the visible app selection."),
        ("Apps Represented", "DISTINCTCOUNT('Reviews'[App])", "0", "03 App Comparison", "Number of apps in the current context."),
        ("Subjective Reviews", 'CALCULATE([Total Reviews], \'Reviews\'[Subjectivity] = "Subjective")', "#,##0", "04 Review Language", "Count of reviews labeled Subjective by the dataset authors."),
        ("Subjective Share", "DIVIDE([Subjective Reviews], CALCULATE([Total Reviews], REMOVEFILTERS('Reviews'[Subjectivity])))", "0.0%", "04 Review Language", "Subjective share of the current app-filtered sample."),
        ("Low-Star Share by Subjectivity", "DIVIDE([Low-Star Reviews], [Reviews Excluding Rating Filter])", "0.0%", "04 Review Language", "Within-label share of 1 to 2 star reviews."),
        ("Theme Low-Star Reviews", theme_expression(), "#,##0", "05 Exploratory Themes", "Low-star reviews matching the selected exploratory topic; topics can overlap."),
        ("Theme Low-Star Share", "DIVIDE([Theme Low-Star Reviews], [Low-Star Reviews])", "0.0%", "05 Exploratory Themes", "Share of low-star reviews matching a selected topic; not mutually exclusive."),
        ("Low-Star Theme Mentions", "SUMX(VALUES('Themes'[Theme]), [Theme Low-Star Reviews])", "#,##0", "05 Exploratory Themes", "Sum of theme matches; a review can count under more than one topic."),
        ("Low-Star Reviews with Any Topic", any_topic_expression(), "#,##0", "05 Exploratory Themes", "Distinct low-star reviews with at least one exploratory keyword match."),
        ("Theme Coverage Share", "DIVIDE([Low-Star Reviews with Any Topic], [Low-Star Reviews])", "0.0%", "05 Exploratory Themes", "Share of low-star reviews that match one or more topic keywords."),
    ]
    text = "table Measures\n\n"
    for measure in measures:
        text += measure_tmdl(*measure)
    text += (
        "    column Placeholder\n"
        "        dataType: int64\n"
        "        isHidden\n"
        "        sourceColumn: Placeholder\n"
        "        summarizeBy: none\n\n"
        "    partition Measures = m\n"
        "        mode: import\n"
        "        source = #table(type table [Placeholder = Int64.Type], {})\n"
    )
    return text


def col_field(table: str, column: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def measure_field(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Measures"}}, "Property": name}}


def projection(field: dict, table: str, name: str, is_measure: bool = False) -> dict:
    result = {"field": field, "queryRef": f"{table}.{name}", "nativeQueryRef": name}
    if not is_measure:
        result["active"] = True
    return result


def col_projection(table: str, name: str) -> dict:
    return projection(col_field(table, name), table, name)


def measure_projection(name: str) -> dict:
    return projection(measure_field(name), "Measures", name, True)


def literal(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def title_object(text: str) -> dict:
    safe_text = text.replace("'", "''")
    return {
        "title": [{
            "properties": {
                "show": literal("true"),
                "text": literal(f"'{safe_text}'"),
                "fontColor": {"solid": {"color": literal("'#183153'")}},
                "fontSize": literal("12D"),
                "fontFamily": literal("'Segoe UI Semibold'"),
                "bold": literal("true"),
                "alignment": literal("'left'"),
            }
        }]
    }


def write_visual(page_id: str, key: str, kind: str, position: tuple[int, int, int, int],
                 query_state: dict | None = None, title: str | None = None,
                 objects: dict | None = None, static_text: tuple[str, int, str, bool] | None = None) -> None:
    x, y, width, height = position
    visual_id = stable_id(f"{page_id}:{key}")
    visual: dict = {"visualType": kind, "drillFilterOtherVisuals": True}
    if static_text is not None:
        text, size, color, bold = static_text
        visual["objects"] = {"general": [{"properties": {"paragraphs": [{
            "textRuns": [{"value": text, "textStyle": {
                "fontFamily": "Segoe UI Semibold" if bold else "Segoe UI",
                "fontSize": f"{size}px", "fontWeight": "bold" if bold else "normal",
                "color": color,
            }}],
            "horizontalTextAlignment": "left",
        }]}}]}
        visual["visualContainerObjects"] = {
            "background": [{"properties": {"show": literal("false")}}],
            "border": [{"properties": {"show": literal("false")}}],
            "padding": [{"properties": {"top": literal("0D"), "bottom": literal("0D"),
                                        "left": literal("0D"), "right": literal("0D")}}],
        }
    else:
        visual["query"] = {"queryState": query_state or {}}
        if objects:
            visual["objects"] = objects
        if title:
            visual["visualContainerObjects"] = title_object(title)
    payload = {
        "$schema": SCHEMAS["visual"],
        "name": visual_id,
        "position": {"x": x, "y": y, "z": 1000, "width": width, "height": height, "tabOrder": y * 100 + x},
        "visual": visual,
    }
    write_json(OUT / REPORT / "definition" / "pages" / page_id / "visuals" / visual_id / "visual.json", payload)


def add_text(page_id: str, key: str, text: str, position: tuple[int, int, int, int],
             size: int, color: str, bold: bool = False) -> None:
    write_visual(page_id, key, "textbox", position, static_text=(text, size, color, bold))


def add_card(page_id: str, key: str, label: str, measure: str, x: int, y: int) -> None:
    write_visual(page_id, key, "cardVisual", (x, y, 280, 92),
                 {"Data": {"projections": [measure_projection(measure)]}}, title=label)


def add_chart(page_id: str, key: str, title: str, kind: str, x: int, y: int, width: int, height: int,
              category: tuple[str, str], measure: str, series: tuple[str, str] | None = None,
              sort_by_measure: bool = False) -> None:
    state = {"Category": {"projections": [col_projection(*category)]},
             "Y": {"projections": [measure_projection(measure)]}}
    if series:
        state["Series"] = {"projections": [col_projection(*series)]}
    query: dict = {"queryState": state}
    if sort_by_measure:
        query["sortDefinition"] = {"sort": [{
            "field": measure_field(measure), "direction": "Descending",
        }], "isDefaultSort": True}
    write_visual(page_id, key, kind, (x, y, width, height), query, title=title)


def add_table(page_id: str, key: str, title: str, x: int, y: int, width: int, height: int,
              fields: list[dict]) -> None:
    write_visual(page_id, key, "tableEx", (x, y, width, height),
                 {"Values": {"projections": fields}}, title=title)


def add_slicer(page_id: str, key: str, label: str, column: str, x: int, y: int, width: int = 270) -> None:
    objects = {
        "data": [{"properties": {"mode": literal("'Dropdown'")}}],
        "header": [{"properties": {"show": literal("true"), "text": literal(f"'{label}'")}}],
    }
    write_visual(page_id, key, "slicer", (x, y, width, 66),
                 {"Values": {"projections": [col_projection("Reviews", column)]}}, objects=objects)


def page_root(page_id: str, label: str, subtitle: str) -> None:
    page_dir = OUT / REPORT / "definition" / "pages" / page_id
    write_json(page_dir / "page.json", {
        "$schema": SCHEMAS["page"], "name": page_id, "displayName": label,
        "displayOption": "FitToPage", "height": 720, "width": 1280,
    })
    add_text(page_id, "title", label, (24, 12, 800, 36), 26, "#183153", True)
    add_text(page_id, "subtitle", subtitle, (24, 48, 1220, 24), 13, "#526179")


def build_report() -> list[str]:
    pages = [
        ("executive_snapshot", "Executive Snapshot", "Published SubRide sample • 1,338 reviews • no review-level dates"),
        ("app_scorecards", "App Scorecards", "Compare rating levels and rating mix; sample sizes differ substantially by app."),
        ("customer_pain_points", "Customer Pain Points", "Exploratory keyword matches in provided English translations; topic flags overlap."),
        ("review_explorer", "Review Explorer", "Filter the source language label, star rating, app, and English translation."),
    ]
    for page in pages:
        page_root(*page)
    page_ids = [page[0] for page in pages]
    write_json(OUT / REPORT / "definition" / "pages" / "pages.json", {
        "$schema": SCHEMAS["pages"], "pageOrder": page_ids, "activePageName": page_ids[0],
    })

    pid = page_ids[0]
    add_slicer(pid, "app_filter", "App", "App", 24, 80)
    add_slicer(pid, "label_filter", "Review language label", "Subjectivity", 314, 80)
    for key, label, measure, x in [
        ("review_count", "Reviews in selection", "Total Reviews", 24),
        ("average_rating", "Average rating / 5", "Average Rating", 324),
        ("low_star", "1–2 star share", "Low-Star Share", 624),
        ("high_star", "4–5 star share", "High-Star Share", 924),
    ]:
        add_card(pid, key, label, measure, x, 158)
    add_chart(pid, "avg_by_app", "Average rating by app", "clusteredBarChart", 24, 270, 604, 195, ("Reviews", "App"), "Average Rating", sort_by_measure=True)
    add_chart(pid, "mix_by_app", "Star mix within each app", "hundredPercentStackedColumnChart", 644, 270, 612, 195, ("Reviews", "App"), "Total Reviews", ("Reviews", "Rating"))
    add_chart(pid, "volume_by_app", "Review volume (sample size)", "clusteredBarChart", 24, 480, 604, 216, ("Reviews", "App"), "Total Reviews", sort_by_measure=True)
    add_chart(pid, "overall_rating_mix", "Overall rating distribution", "columnChart", 644, 480, 612, 216, ("Reviews", "Rating"), "Total Reviews")

    pid = page_ids[1]
    add_slicer(pid, "app_filter", "App", "App", 24, 80)
    add_slicer(pid, "label_filter", "Review language label", "Subjectivity", 314, 80)
    for key, label, measure, x in [
        ("app_count", "Apps represented", "Apps Represented", 24),
        ("rating_median", "Median star rating", "Median Rating", 324),
        ("rating_spread", "Rating standard deviation", "Rating Standard Deviation", 624),
        ("share_gap", "High-star minus low-star share", "High-Low Share Gap", 924),
    ]:
        add_card(pid, key, label, measure, x, 158)
    add_chart(pid, "rating_mix_by_app", "Within-app star rating mix", "hundredPercentStackedColumnChart", 24, 270, 604, 205, ("Reviews", "App"), "Total Reviews", ("Reviews", "Rating"))
    add_chart(pid, "low_share_by_app", "Low-star share by app", "clusteredBarChart", 644, 270, 612, 205, ("Reviews", "App"), "Low-Star Share", sort_by_measure=True)
    scorecard = [
        col_projection("Reviews", "App"), measure_projection("Total Reviews"), measure_projection("App Sample Share"),
        measure_projection("Average Rating"), measure_projection("Median Rating"), measure_projection("Low-Star Share"),
        measure_projection("High-Star Share"), measure_projection("High-Low Share Gap"), measure_projection("App Rating Rank"),
    ]
    add_table(pid, "app_scorecard", "App scorecard", 24, 493, 1232, 203, scorecard)

    pid = page_ids[2]
    add_slicer(pid, "app_filter", "App", "App", 24, 80)
    add_slicer(pid, "label_filter", "Review language label", "Subjectivity", 314, 80)
    for key, label, measure, x in [
        ("low_base", "1–2 star review base", "Low-Star Reviews", 24),
        ("topic_unique", "Low-star reviews with any topic", "Low-Star Reviews with Any Topic", 324),
        ("topic_coverage", "Low-star topic coverage", "Theme Coverage Share", 624),
        ("topic_mentions", "Topic matches (overlap)", "Low-Star Theme Mentions", 924),
    ]:
        add_card(pid, key, label, measure, x, 158)
    add_chart(pid, "theme_share_by_app", "Low-star theme share by app", "clusteredBarChart", 24, 270, 604, 205, ("Themes", "Theme"), "Theme Low-Star Share", ("Reviews", "App"))
    theme_table = [col_projection("Themes", "Theme"), col_projection("Reviews", "App"),
                   measure_projection("Theme Low-Star Reviews"), measure_projection("Theme Low-Star Share")]
    add_table(pid, "theme_detail", "Topic detail by app", 644, 270, 612, 205, theme_table)
    add_chart(pid, "topic_coverage_app", "Low-star reviews with any topic by app", "clusteredBarChart", 24, 493, 604, 203, ("Reviews", "App"), "Low-Star Reviews with Any Topic", sort_by_measure=True)
    add_chart(pid, "theme_count_app", "Theme matches by app (overlap allowed)", "clusteredBarChart", 644, 493, 612, 203, ("Reviews", "App"), "Low-Star Theme Mentions", sort_by_measure=True)

    pid = page_ids[3]
    add_slicer(pid, "app_filter", "App", "App", 24, 80)
    add_slicer(pid, "label_filter", "Review language label", "Subjectivity", 314, 80)
    add_slicer(pid, "rating_filter", "Star rating", "Rating", 604, 80)
    for key, label, measure, x in [
        ("review_count", "Reviews in selection", "Total Reviews", 24),
        ("average_rating", "Average rating / 5", "Average Rating", 324),
        ("low_star", "1–2 star share", "Low-Star Share", 624),
        ("subjective", "Subjective share", "Subjective Share", 924),
    ]:
        add_card(pid, key, label, measure, x, 158)
    add_chart(pid, "average_by_label", "Average rating by source language label", "columnChart", 24, 270, 604, 195, ("Reviews", "Subjectivity"), "Average Rating")
    add_chart(pid, "low_share_by_label", "Low-star share by source language label", "clusteredBarChart", 644, 270, 612, 195, ("Reviews", "Subjectivity"), "Low-Star Share")
    detail = [
        col_projection("Reviews", "App"), col_projection("Reviews", "Rating"),
        col_projection("Reviews", "Subjectivity"), col_projection("Reviews", "Source Record Number"),
        col_projection("Reviews", "English Review"),
    ]
    add_table(pid, "review_detail", "Review detail (researcher-provided English translation)", 24, 480, 1232, 216, detail)
    return page_ids


def build_project() -> None:
    source = CSV_PATH.read_bytes()
    source_b64 = base64.b64encode(source).decode("ascii")
    report_root = OUT / REPORT
    model_root = OUT / MODEL

    write_json(OUT / f"{PROJECT}.pbip", {
        "$schema": SCHEMAS["pbip"], "version": "1.0",
        "artifacts": [{"report": {"path": REPORT}}],
    })
    write_json(report_root / "definition.pbir", {
        "$schema": SCHEMAS["pbir"], "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{MODEL}"}},
    })
    write_json(report_root / "definition" / "version.json", {
        "$schema": SCHEMAS["version"], "version": "2.0.0",
    })
    theme_name = "RideHailingClean"
    write_json(report_root / "StaticResources" / "RegisteredResources" / f"{theme_name}.json", {
        "name": "Ride Hailing Clean", "dataColors": PALETTE,
        "background": "#F4F7FA", "foreground": "#183153",
        "foregroundNeutralSecondary": "#526179", "tableAccent": "#0F766E",
        "textClasses": {
            "callout": {"fontSize": 24, "fontFace": "Segoe UI Semibold", "color": "#183153"},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#183153"},
            "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#183153"},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": "#526179"},
        },
    })
    write_json(report_root / "definition" / "report.json", {
        "$schema": SCHEMAS["report"],
        "themeCollection": {"customTheme": {
            "name": theme_name,
            "reportVersionAtImport": {"visual": "2.7.0", "report": "3.2.0", "page": "2.1.0"},
            "type": "RegisteredResources",
        }},
        "resourcePackages": [{
            "name": "RegisteredResources", "type": "RegisteredResources",
            "items": [{"name": f"{theme_name}.json", "path": f"{theme_name}.json", "type": "CustomTheme"}],
        }],
        "settings": {"useEnhancedTooltips": True, "defaultDrillFilterOtherVisuals": True},
    })
    write_json(model_root / "definition.pbism", {
        "$schema": SCHEMAS["pbism"], "version": "4.2", "settings": {"qnaEnabled": False},
    })

    definition = model_root / "definition"
    (definition / "database.tmdl").parent.mkdir(parents=True, exist_ok=True)
    (definition / "database.tmdl").write_text(
        "database\n    compatibilityLevel: 1600\n    compatibilityMode: powerBI\n", encoding="utf-8"
    )
    (definition / "model.tmdl").write_text(
        "model Model\n    culture: en-US\n    defaultPowerBIDataSourceVersion: powerBI_V3\n", encoding="utf-8"
    )
    m_expression = f'''let
    Source = Csv.Document(
        Binary.FromText("{source_b64}", BinaryEncoding.Base64),
        [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(
        PromotedHeaders,
        {{
            {{"source_record_number", Int64.Type}},
            {{"app", type text}},
            {{"rating", Int64.Type}},
            {{"review_original", type text}},
            {{"review_english", type text}},
            {{"subjectivity", type text}}
        }},
        "en-US"
    )
in
    ChangedTypes'''
    columns = [
        ("Source Record Number", "int64", "source_record_number"),
        ("App", "string", "app"), ("Rating", "int64", "rating"),
        ("Original Review", "string", "review_original"),
        ("English Review", "string", "review_english"),
        ("Subjectivity", "string", "subjectivity"),
    ]
    column_text = "".join(
        f"\n    column '{name}'\n        dataType: {dtype}\n        sourceColumn: {source}\n        summarizeBy: none\n"
        for name, dtype, source in columns
    )
    review_text = (
        "table Reviews\n\n"
        "    partition Reviews = m\n"
        "        mode: import\n"
        "        source =\n"
        + "\n".join("            " + line if line else "" for line in m_expression.splitlines())
        + "\n" + column_text
    )
    (definition / "tables" / "Reviews.tmdl").parent.mkdir(parents=True, exist_ok=True)
    (definition / "tables" / "Reviews.tmdl").write_text(review_text, encoding="utf-8")
    (definition / "tables" / "Themes.tmdl").write_text(
        '''table Themes

    partition Themes = m
        mode: import
        source = #table(type table [Theme = text], {
            {"App and technology"},
            {"Customer support"},
            {"Driver experience"},
            {"Fare and payment"},
            {"Waiting and trip issues"}
        })

    column Theme
        dataType: string
        sourceColumn: Theme
        summarizeBy: none
''', encoding="utf-8"
    )
    (definition / "tables" / "Measures.tmdl").write_text(measures_tmdl(), encoding="utf-8")
    build_report()
    (OUT / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")
    print(f"Power BI project written to: {OUT}")
    print(f"Embedded cleaned CSV: {len(source):,} bytes; records: 1,338")
    print("Pages: Executive Snapshot, App Scorecards, Customer Pain Points, Review Explorer")


if __name__ == "__main__":
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Cleaned CSV not found: {CSV_PATH}")
    OUT.mkdir(parents=True, exist_ok=True)
    build_project()

