"""Create static PNG previews for the four-page Power BI report."""

from __future__ import annotations

from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed" / "ride_hailing_reviews.csv"
OUT = ROOT / "outputs" / "powerbi" / "previews"

BG = "#F3F6FA"
NAVY = "#183153"
INK = "#25364A"
MUTED = "#63748A"
TEAL = "#0F766E"
TEAL_LIGHT = "#7FC8B8"
BLUE = "#4E79A7"
AMBER = "#E9A23B"
CORAL = "#D45D5D"
PURPLE = "#7C65A9"
BORDER = "#E1E8F0"
WHITE = "#FFFFFF"
APP_ORDER = ["Gojek", "Grab", "Maxim"]
APP_COLORS = {"Gojek": "#0F766E", "Grab": "#4E79A7", "Maxim": "#E9A23B"}
RATING_COLORS = {1: "#C9535A", 2: "#E58A73", 3: "#E9B85B", 4: "#83BDA7", 5: "#238577"}
THEMES = {
    "Driver experience": ["driver", "rider", "rude", "polite", "attitude"],
    "Waiting and trip issues": ["wait", "waiting", "late", "delay", "pickup", "pick up", "cancel"],
    "Fare and payment": ["price", "cost", "fare", "charge", "payment", "pay", "expensive", "fee"],
    "App and technology": ["app", "application", "error", "crash", "gps", "map", "interface"],
    "Customer support": ["support", "help", "contact", "complaint", "response"],
}


def setup_style() -> None:
    plt.rcParams.update({
        "font.family": "Segoe UI",
        "font.size": 9,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "text.color": INK,
        "axes.titlecolor": NAVY,
        "figure.facecolor": BG,
        "savefig.facecolor": BG,
    })


def panel(fig, rect: tuple[float, float, float, float], title: str, subtitle: str = ""):
    x, y, w, h = rect
    card = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.008,rounding_size=0.018",
        transform=fig.transFigure,
        facecolor=WHITE,
        edgecolor=BORDER,
        linewidth=0.8,
        zorder=0.5,
    )
    fig.add_artist(card)
    fig.text(x + 0.018, y + h - 0.035, title, fontsize=11, fontweight="bold", color=NAVY, zorder=5)
    if subtitle:
        fig.text(x + 0.018, y + h - 0.057, subtitle, fontsize=7.8, color=MUTED, zorder=5)
    ax = fig.add_axes([x + 0.025, y + 0.035, w - 0.05, h - 0.09], zorder=2)
    ax.set_facecolor("none")
    return ax


def header(fig, page_number: str, title: str, subtitle: str, filters: list[str]) -> None:
    fig.text(0.04, 0.952, f"{page_number}  /  CUSTOMER VOICE ANALYTICS", fontsize=8, color=TEAL, fontweight="bold")
    fig.text(0.04, 0.908, title, fontsize=23, color=NAVY, fontweight="bold")
    fig.text(0.04, 0.875, subtitle, fontsize=9, color=MUTED)
    # Filter chips are visual reminders for the corresponding Power BI slicers.
    x = 0.61
    for label in filters:
        width = 0.105 if len(label) < 16 else 0.16
        chip = FancyBboxPatch(
            (x, 0.914), width, 0.034,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            transform=fig.transFigure,
            facecolor="#E9F1F5",
            edgecolor="none",
            zorder=1,
        )
        fig.add_artist(chip)
        fig.text(x + 0.009, 0.924, label, fontsize=7.5, color=NAVY)
        x += width + 0.008
    fig.text(
        0.04, 0.028,
        "SubRide v2 published review sample  •  App samples are unequal  •  No review-level dates",
        fontsize=7.5, color=MUTED,
    )


def canvas(number: str, title: str, subtitle: str, filters: list[str]):
    fig = plt.figure(figsize=(16, 9), dpi=130, facecolor=BG)
    header(fig, number, title, subtitle, filters)
    return fig


def kpi(fig, x: float, label: str, value: str, note: str, accent: str, y: float = 0.755) -> None:
    w, h = 0.22, 0.095
    card = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.007,rounding_size=0.015",
        transform=fig.transFigure,
        facecolor=WHITE,
        edgecolor=BORDER,
        linewidth=0.8,
        zorder=0.5,
    )
    fig.add_artist(card)
    fig.add_artist(FancyBboxPatch(
        (x + 0.012, y + 0.018), 0.004, h - 0.036,
        boxstyle="round,pad=0.001,rounding_size=0.002",
        transform=fig.transFigure,
        facecolor=accent,
        edgecolor="none",
        zorder=1,
    ))
    fig.text(x + 0.027, y + 0.065, label.upper(), fontsize=7.2, color=MUTED, fontweight="bold")
    fig.text(x + 0.027, y + 0.027, value, fontsize=20, color=NAVY, fontweight="bold")
    if note:
        fig.text(x + w - 0.012, y + 0.033, note, fontsize=7, color=MUTED, ha="right")


def style_axes(ax, grid_axis: str = "x") -> None:
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(axis="both", length=0, labelsize=8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=BORDER, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def base_calcs(df: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame, pd.DataFrame]:
    df = df.copy()
    df["review_english"] = df["review_english"].fillna("").astype(str)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["low_star"] = df["rating"].le(2)
    df["high_star"] = df["rating"].ge(4)
    keyword_flags = {}
    for theme, terms in THEMES.items():
        keyword_flags[theme] = df["review_english"].str.lower().map(
            lambda review: any(term in review for term in terms)
        )
        df[f"theme_{theme}"] = keyword_flags[theme]
    low = df.loc[df["low_star"]].copy()
    app_stats = (
        df.groupby("app")
        .agg(
            reviews=("rating", "size"),
            average_rating=("rating", "mean"),
            median_rating=("rating", "median"),
            low_star_share=("low_star", "mean"),
            high_star_share=("high_star", "mean"),
        )
        .reindex(APP_ORDER)
    )
    app_stats["sample_share"] = app_stats["reviews"] / len(df)
    app_stats["share_gap"] = app_stats["high_star_share"] - app_stats["low_star_share"]
    rating_mix = (
        df.groupby(["app", "rating"]).size().unstack(fill_value=0)
        .reindex(index=APP_ORDER, columns=[1, 2, 3, 4, 5], fill_value=0)
    )
    return df, {"app_stats": app_stats, "keyword_flags": keyword_flags}, low, rating_mix


def draw_rating_mix(ax, mix: pd.DataFrame, app_order: list[str], denominator: str = "app") -> None:
    colors = [RATING_COLORS[r] for r in [1, 2, 3, 4, 5]]
    if denominator == "app":
        totals = mix.sum(axis=1).replace(0, np.nan)
        values = mix.div(totals, axis=0).fillna(0)
    else:
        totals = mix.sum(axis=1).replace(0, np.nan)
        values = mix.div(totals, axis=0).fillna(0)
    left = np.zeros(len(values))
    positions = np.arange(len(values))
    for idx, rating in enumerate([1, 2, 3, 4, 5]):
        current = values[rating].to_numpy()
        ax.barh(positions, current, left=left, color=colors[idx], height=0.54, label=f"{rating} star")
        for j, val in enumerate(current):
            if val >= 0.115:
                ax.text(left[j] + val / 2, j, f"{val:.0%}", ha="center", va="center", fontsize=7, color="white", fontweight="bold")
        left += current
    ax.set_yticks(positions, values.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.legend(ncol=5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.35), fontsize=7.2)
    style_axes(ax, "x")


def add_footer_note(fig, text: str, y: float = 0.05) -> None:
    fig.text(0.04, y, text, fontsize=7.3, color=MUTED)


def build_executive(df: pd.DataFrame, app_stats: pd.DataFrame, rating_mix: pd.DataFrame) -> Path:
    n = len(df)
    low = float(df["low_star"].mean())
    high = float(df["high_star"].mean())
    mean = float(df["rating"].mean())
    fig = canvas("01", "Executive Snapshot", "A balanced view of rating level, distribution, and review volume.", ["APP  All", "LABEL  All"])
    for x, label, value, note, color in [
        (0.04, "Reviews", f"{n:,}", "published sample", TEAL),
        (0.28, "Average rating", f"{mean:.2f} / 5", "ordinal scale", BLUE),
        (0.52, "1–2 star share", f"{low:.1%}", "low-star reviews", CORAL),
        (0.76, "4–5 star share", f"{high:.1%}", "high-star reviews", AMBER),
    ]:
        kpi(fig, x, label, value, note, color)

    ax = panel(fig, (0.04, 0.445, 0.445, 0.275), "Average rating by app", "Mean rating on a 1–5 scale")
    stats = app_stats.dropna()
    y = np.arange(len(stats))
    bars = ax.barh(y, stats["average_rating"], color=[APP_COLORS[a] for a in stats.index], height=.56, zorder=3)
    ax.set_yticks(y, stats.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 5)
    ax.set_xticks(range(0, 6))
    style_axes(ax, "x")
    for bar, (_, row) in zip(bars, stats.iterrows()):
        ax.text(row["average_rating"] + .08, bar.get_y() + bar.get_height()/2, f'{row["average_rating"]:.2f}  •  n={int(row["reviews"])}', va="center", fontsize=8, color=INK)

    ax = panel(fig, (0.505, 0.445, 0.455, 0.275), "Star mix within each app", "Each bar sums to 100%; review volumes differ")
    draw_rating_mix(ax, rating_mix, APP_ORDER)

    ax = panel(fig, (0.04, 0.12, 0.445, 0.285), "Overall rating distribution", "Count of reviews by star score")
    counts = df["rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    bars = ax.bar([str(i) for i in counts.index], counts.values,
                  color=[RATING_COLORS[int(i)] for i in counts.index], width=.62, zorder=3)
    ax.set_ylabel("Reviews")
    style_axes(ax, "y")
    ax.set_ylim(0, max(counts.values) * 1.22)
    for bar, value in zip(bars, counts.values):
        ax.text(bar.get_x()+bar.get_width()/2, value+max(counts.values)*.025, f"{value:,}", ha="center", fontsize=8, color=INK)

    ax = panel(fig, (0.505, 0.12, 0.455, 0.285), "Review volume by app", "Use sample size alongside percentage comparisons")
    vals = stats["reviews"]
    bars = ax.barh(np.arange(len(vals)), vals.values, color=[APP_COLORS[a] for a in vals.index], height=.56, zorder=3)
    ax.set_yticks(np.arange(len(vals)), vals.index)
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals.values) * 1.25)
    style_axes(ax, "x")
    for bar, value in zip(bars, vals.values):
        ax.text(value + max(vals.values)*.025, bar.get_y()+bar.get_height()/2, f"{value:,}  ({value/n:.1%})", va="center", fontsize=8, color=INK)

    add_footer_note(fig, "Interpret app differences as descriptions of this self-selected review sample, not all customers.")
    return save(fig, "01_executive_snapshot.png")


def build_scorecards(df: pd.DataFrame, app_stats: pd.DataFrame, rating_mix: pd.DataFrame) -> Path:
    fig = canvas("02", "App Scorecards", "Compare rating quality and composition while keeping sample coverage visible.", ["APP  All", "LABEL  All"])
    total = len(df)
    kpi(fig, .04, "Apps represented", f"{df['app'].nunique()}", "in this sample", TEAL)
    kpi(fig, .28, "Median rating", f"{df['rating'].median():.1f}", "all apps combined", BLUE)
    kpi(fig, .52, "Rating spread", f"{df['rating'].std(ddof=0):.2f}", "standard deviation", PURPLE)
    kpi(fig, .76, "High–low share gap", f"{df['high_star'].mean()-df['low_star'].mean():+.1%}", "descriptive difference", AMBER)

    stats = app_stats.dropna()
    ax = panel(fig, (0.04, 0.445, 0.445, 0.275), "Mean rating by app", "App-level mean; sample size is shown at the end of each bar")
    positions = np.arange(len(stats))
    bars = ax.barh(positions, stats["average_rating"], color=[APP_COLORS[a] for a in stats.index], height=.56, zorder=3)
    ax.set_yticks(positions, stats.index)
    ax.invert_yaxis()
    ax.set_xlim(0, 5)
    ax.set_xticks(range(0, 6))
    style_axes(ax, "x")
    for bar, (_, row) in zip(bars, stats.iterrows()):
        ax.text(row["average_rating"] + .07, bar.get_y()+bar.get_height()/2, f'{row["average_rating"]:.2f}  (n={int(row["reviews"])})', va="center", fontsize=8)

    ax = panel(fig, (0.505, 0.445, 0.455, 0.275), "Within-app star distribution", "Distribution, not raw count, supports fairer comparison")
    draw_rating_mix(ax, rating_mix, APP_ORDER)

    ax = panel(fig, (0.04, 0.12, 0.92, 0.285), "App scorecard", "Share gap = 4–5 star share minus 1–2 star share")
    ax.axis("off")
    rows = []
    for app, row in stats.iterrows():
        rows.append([
            app,
            f'{int(row["reviews"]):,}',
            f'{row["sample_share"]:.1%}',
            f'{row["average_rating"]:.2f}',
            f'{row["median_rating"]:.1f}',
            f'{row["low_star_share"]:.1%}',
            f'{row["high_star_share"]:.1%}',
            f'{row["share_gap"]:+.1%}',
        ])
    table = ax.table(
        cellText=rows,
        colLabels=["App", "Reviews", "Sample share", "Mean", "Median", "1–2 star", "4–5 star", "Share gap"],
        cellLoc="center",
        colLoc="center",
        loc="center",
        bbox=[0, .04, 1, .83],
        colWidths=[.14, .10, .14, .10, .10, .13, .13, .13],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor(BORDER)
        cell.set_linewidth(.65)
        if row == 0:
            cell.set_facecolor(NAVY)
            cell.get_text().set_color(WHITE)
            cell.get_text().set_weight("bold")
        else:
            cell.set_facecolor("#F8FAFC" if row % 2 == 0 else WHITE)
            if col == 0:
                cell.get_text().set_weight("bold")
                cell.get_text().set_color(NAVY)
    add_footer_note(fig, "App samples are imbalanced: the review counts and sample-share columns make that visible.")
    return save(fig, "02_app_scorecards.png")


def build_topics(df: pd.DataFrame, low: pd.DataFrame, app_stats: pd.DataFrame) -> Path:
    topic_colors = [TEAL, BLUE, AMBER, CORAL, PURPLE]
    topic_counts = {theme: int(low[f"theme_{theme}"].sum()) for theme in THEMES}
    topic_shares = {theme: float(low[f"theme_{theme}"].mean()) for theme in THEMES}
    matched = low[list(f"theme_{theme}" for theme in THEMES)].any(axis=1)
    fig = canvas("03", "Customer Pain Points", "Explore recurring language in 1–2 star reviews; this is keyword-based, not validated topic coding.", ["APP  All", "LABEL  All"])
    kpi(fig, .04, "Low-star review base", f"{len(low):,}", "1–2 star reviews", CORAL)
    kpi(fig, .28, "Topic-matched reviews", f"{int(matched.sum()):,}", "at least one keyword match", TEAL)
    kpi(fig, .52, "Topic coverage", f"{matched.mean():.1%}", "of low-star reviews", BLUE)
    mentions = sum(topic_counts.values())
    kpi(fig, .76, "Topic matches", f"{mentions:,}", "overlap is allowed", AMBER)

    matrix = []
    for theme in THEMES:
        row = []
        for app in APP_ORDER:
            app_low = low.loc[low["app"] == app]
            row.append(float(app_low[f"theme_{theme}"].mean()) if len(app_low) else np.nan)
        matrix.append(row)
    ax = panel(fig, (0.04, 0.445, 0.57, 0.275), "Theme share among low-star reviews", "Each cell uses that app's 1–2 star reviews as denominator")
    arr = np.array(matrix)
    im = ax.imshow(arr, cmap="YlOrBr", vmin=0, vmax=max(.55, np.nanmax(arr)), aspect="auto")
    ax.set_xticks(np.arange(len(APP_ORDER)), APP_ORDER)
    ax.set_yticks(np.arange(len(THEMES)), list(THEMES.keys()))
    ax.tick_params(axis="y", labelsize=7.5, length=0)
    ax.tick_params(axis="x", labelsize=8, length=0)
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            val = arr[i, j]
            if np.isfinite(val):
                ax.text(j, i, f"{val:.1%}", ha="center", va="center", fontsize=8, color=NAVY, fontweight="bold")
    for spine in ax.spines.values():
        spine.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, fraction=.035, pad=.03)
    cbar.ax.tick_params(labelsize=7, length=0)
    cbar.set_label("Share with keyword match", fontsize=7, color=MUTED)

    ax = panel(fig, (0.635, 0.445, 0.325, 0.275), "Largest topic flags", "Review counts within low-star sample")
    sorted_topics = sorted(topic_counts, key=topic_counts.get)
    y = np.arange(len(sorted_topics))
    bars = ax.barh(y, [topic_counts[t] for t in sorted_topics],
                   color=[topic_colors[list(THEMES).index(t)] for t in sorted_topics], height=.62, zorder=3)
    ax.set_yticks(y, sorted_topics)
    ax.tick_params(axis="y", labelsize=7)
    ax.set_xlim(0, max(topic_counts.values()) * 1.25)
    style_axes(ax, "x")
    for bar, theme in zip(bars, sorted_topics):
        ax.text(topic_counts[theme] + 3, bar.get_y()+bar.get_height()/2,
                f'{topic_counts[theme]:,}  ({topic_shares[theme]:.1%})', va="center", fontsize=7)

    ax = panel(fig, (0.04, 0.12, 0.445, 0.285), "Theme coverage by app", "Unique low-star reviews with any listed keyword")
    app_coverage = {}
    for app in APP_ORDER:
        app_low = low.loc[low["app"] == app]
        app_coverage[app] = float(app_low[list(f"theme_{theme}" for theme in THEMES)].any(axis=1).mean()) if len(app_low) else 0
    order = sorted(APP_ORDER, key=app_coverage.get)
    bars = ax.barh(np.arange(len(order)), [app_coverage[a] for a in order],
                   color=[APP_COLORS[a] for a in order], height=.56, zorder=3)
    ax.set_yticks(np.arange(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    ax.set_xticks([0, .25, .5, .75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
    style_axes(ax, "x")
    for bar, app in zip(bars, order):
        ax.text(app_coverage[app] + .015, bar.get_y()+bar.get_height()/2, f"{app_coverage[app]:.1%}", va="center", fontsize=8)

    ax = panel(fig, (0.505, 0.12, 0.455, 0.285), "Topic matches by app", "A single review can contribute to multiple topic counts")
    sums = {app: int(low.loc[low["app"] == app, list(f"theme_{theme}" for theme in THEMES)].sum().sum()) for app in APP_ORDER}
    order = sorted(APP_ORDER, key=sums.get)
    bars = ax.barh(np.arange(len(order)), [sums[a] for a in order],
                   color=[APP_COLORS[a] for a in order], height=.56, zorder=3)
    ax.set_yticks(np.arange(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlim(0, max(sums.values()) * 1.25)
    style_axes(ax, "x")
    for bar, app in zip(bars, order):
        ax.text(sums[app] + 3, bar.get_y()+bar.get_height()/2, f"{sums[app]:,}", va="center", fontsize=8)
    add_footer_note(fig, "Flags overlap and search source-provided English translations; these do not establish causal drivers of ratings.")
    return save(fig, "03_customer_pain_points.png")


def build_explorer(df: pd.DataFrame) -> Path:
    fig = canvas("04", "Review Explorer", "Compare the source language label, then inspect example translated review text.", ["APP  All", "LABEL  All", "RATING  All"])
    labels = ["Objective", "Subjective"]
    grouped = df.groupby("subjectivity")
    mean = grouped["rating"].mean().reindex(labels)
    low_share = grouped["low_star"].mean().reindex(labels)
    counts = grouped.size().reindex(labels)
    subjective_share = float(df["subjectivity"].eq("Subjective").mean())
    kpi(fig, .04, "Reviews in sample", f"{len(df):,}", "filterable records", TEAL)
    kpi(fig, .28, "Average rating", f'{df["rating"].mean():.2f} / 5', "all labels", BLUE)
    kpi(fig, .52, "Subjective share", f"{subjective_share:.1%}", "source-assigned label", PURPLE)
    kpi(fig, .76, "1–2 star share", f'{df["low_star"].mean():.1%}', "across all labels", CORAL)

    ax = panel(fig, (0.04, 0.445, 0.29, 0.275), "Average rating", "By source-assigned label")
    bars = ax.bar(labels, mean.values, color=[BLUE, PURPLE], width=.58, zorder=3)
    ax.set_ylim(0, 5)
    ax.set_yticks(range(0, 6))
    style_axes(ax, "y")
    for bar, value, count in zip(bars, mean.values, counts.values):
        ax.text(bar.get_x()+bar.get_width()/2, value+.12, f"{value:.2f}\nn={count:,}", ha="center", fontsize=8)

    ax = panel(fig, (0.355, 0.445, 0.29, 0.275), "Low-star share", "1–2 star reviews within each label")
    bars = ax.bar(labels, low_share.values, color=[BLUE, PURPLE], width=.58, zorder=3)
    ax.set_ylim(0, max(.8, float(low_share.max()) * 1.22))
    ax.set_yticks([0, .2, .4, .6, .8], ["0%", "20%", "40%", "60%", "80%"])
    style_axes(ax, "y")
    for bar, value in zip(bars, low_share.values):
        ax.text(bar.get_x()+bar.get_width()/2, value+.025, f"{value:.1%}", ha="center", fontsize=8)

    ax = panel(fig, (0.67, 0.445, 0.29, 0.275), "Star mix by label", "Within-label percentage")
    mix = (
        df.groupby(["subjectivity", "rating"]).size().unstack(fill_value=0)
        .reindex(index=labels, columns=[1, 2, 3, 4, 5], fill_value=0)
    )
    draw_rating_mix(ax, mix, labels, denominator="label")

    ax = panel(fig, (0.04, 0.12, 0.92, 0.285), "Example low-star feedback", "Sample rows from the published dataset; no review date is available")
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    examples = (
        df.loc[df["low_star"] & df["review_english"].str.strip().ne("")]
        .sort_values(["rating", "source_record_number"], ascending=[True, True])
        .head(4)
    )
    y_positions = [0.82, 0.61, 0.40, 0.19]
    for (_, row), y in zip(examples.iterrows(), y_positions):
        rating = int(row["rating"])
        ax.text(.02, y, f"{rating}-star", transform=ax.transAxes, color=RATING_COLORS[rating], fontsize=8.5, fontweight="bold", va="center")
        ax.text(.12, y, str(row["app"]), transform=ax.transAxes, color=NAVY, fontsize=8.2, fontweight="bold", va="center")
        review = " ".join(str(row["review_english"]).split())
        if len(review) > 170:
            review = review[:167].rsplit(" ", 1)[0] + "…"
        ax.text(.25, y, textwrap.fill(review, 135), transform=ax.transAxes, color=INK, fontsize=7.8, va="center", linespacing=1.2)
        ax.plot([.02, .98], [y-.095, y-.095], transform=ax.transAxes, color=BORDER, linewidth=.6)
    add_footer_note(fig, "Subjectivity describes review language, not positive or negative sentiment.")
    return save(fig, "04_review_explorer.png")


def save(fig, filename: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / filename
    fig.savefig(target, dpi=130, bbox_inches=None, pad_inches=0.08)
    plt.close(fig)
    return target


def main() -> None:
    if not DATA.exists():
        raise FileNotFoundError(f"Cleaned data file not found: {DATA}")
    setup_style()
    df = pd.read_csv(DATA)
    df, calcs, low, rating_mix = base_calcs(df)
    outputs = [
        build_executive(df, calcs["app_stats"], rating_mix),
        build_scorecards(df, calcs["app_stats"], rating_mix),
        build_topics(df, low, calcs["app_stats"]),
        build_explorer(df),
    ]
    for path in outputs:
        print(f"{path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

