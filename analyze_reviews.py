"""Analyze app ratings, review labels, and exploratory complaint themes."""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "data" / "processed" / "ride_hailing_reviews.csv"
RAW_FILE = PROJECT_DIR / "data" / "raw" / "subride_reviews_raw.csv"
OUTPUT_DIR = PROJECT_DIR / "outputs"
APP_ORDER = ["Gojek", "Grab", "Maxim"]
APP_COLORS = {"Gojek": "#168C78", "Grab": "#3979A8", "Maxim": "#D99B2B"}
RATING_COLORS = {1: "#B94743", 2: "#DB805A", 3: "#E3C75B", 4: "#72A99A", 5: "#347A6B"}
THEMES = {
    "Driver experience": ["driver", "rider", "rude", "polite", "attitude"],
    "Waiting and trip issues": ["wait", "waiting", "late", "delay", "pickup", "pick up", "cancel"],
    "Fare and payment": ["price", "cost", "fare", "charge", "payment", "pay", "expensive", "fee"],
    "App and technology": ["app", "application", "error", "crash", "gps", "map", "interface"],
    "Customer support": ["support", "help", "contact", "complaint", "response"],
}


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Return the two-sided 95% Wilson score interval for a proportion."""
    if total == 0:
        return float("nan"), float("nan")
    proportion = successes / total
    denominator = 1 + z**2 / total
    center = (proportion + z**2 / (2 * total)) / denominator
    margin = z * np.sqrt(proportion * (1 - proportion) / total + z**2 / (4 * total**2)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def bootstrap_mean_interval(values: np.ndarray, rng: np.random.Generator, samples: int = 3000) -> tuple[float, float]:
    """Return a percentile bootstrap interval for the sample mean."""
    if len(values) == 0:
        return float("nan"), float("nan")
    draws = rng.choice(values, size=(samples, len(values)), replace=True).mean(axis=1)
    lower, upper = np.quantile(draws, [0.025, 0.975])
    return float(lower), float(upper)


def prepare_analysis_data(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["rating"] = pd.to_numeric(result["rating"], errors="coerce")
    result["low_rating"] = result["rating"].le(2)
    result["high_rating"] = result["rating"].ge(4)
    result["is_subjective"] = result["subjectivity"].eq("Subjective")
    return result


def summarize_apps(df: pd.DataFrame, bootstrap_samples: int = 3000, seed: int = 2025) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []
    app_order = [app for app in APP_ORDER if app in set(df["app"])]
    app_order += [app for app in sorted(df["app"].dropna().unique()) if app not in app_order]
    for app in app_order:
        group = df[df["app"].eq(app)]
        total = len(group)
        low_count = int(group["low_rating"].sum())
        high_count = int(group["high_rating"].sum())
        low_lo, low_hi = wilson_interval(low_count, total)
        mean_lo, mean_hi = bootstrap_mean_interval(group["rating"].to_numpy(), rng, bootstrap_samples)
        rows.append({
            "app": app,
            "reviews": total,
            "sample_share": total / len(df) if len(df) else np.nan,
            "average_rating": group["rating"].mean(),
            "median_rating": group["rating"].median(),
            "rating_standard_deviation": group["rating"].std(ddof=1),
            "mean_rating_ci_95_low": mean_lo,
            "mean_rating_ci_95_high": mean_hi,
            "low_rating_reviews": low_count,
            "low_rating_share": low_count / total if total else np.nan,
            "low_rating_ci_95_low": low_lo,
            "low_rating_ci_95_high": low_hi,
            "high_rating_reviews": high_count,
            "high_rating_share": high_count / total if total else np.nan,
            "high_minus_low_share": (high_count - low_count) / total if total else np.nan,
            "subjective_review_share": group["is_subjective"].mean(),
        })
    return pd.DataFrame(rows)


def rating_mix_by_app(df: pd.DataFrame) -> pd.DataFrame:
    counts = pd.crosstab(df["app"], df["rating"]).reindex(columns=[1, 2, 3, 4, 5], fill_value=0)
    counts = counts.reindex([app for app in APP_ORDER if app in counts.index] + [app for app in counts.index if app not in APP_ORDER])
    rows = []
    for app, values in counts.iterrows():
        total = int(values.sum())
        for rating in [1, 2, 3, 4, 5]:
            rows.append({
                "app": app,
                "rating": rating,
                "reviews": int(values[rating]),
                "share_within_app": float(values[rating] / total) if total else np.nan,
            })
    return pd.DataFrame(rows)


def subjectivity_by_app(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for app in [app for app in APP_ORDER if app in set(df["app"])] + [app for app in sorted(df["app"].unique()) if app not in APP_ORDER]:
        group = df[df["app"].eq(app)]
        for label in ["Objective", "Subjective"]:
            count = int(group["subjectivity"].eq(label).sum())
            rows.append({"app": app, "subjectivity": label, "reviews": count,
                         "share_within_app": count / len(group) if len(group) else np.nan})
    return pd.DataFrame(rows)


def subjectivity_low_rating_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for app in [app for app in APP_ORDER if app in set(df["app"])] + [app for app in sorted(df["app"].unique()) if app not in APP_ORDER]:
        for label in ["Objective", "Subjective"]:
            group = df[df["app"].eq(app) & df["subjectivity"].eq(label)]
            low_count = int(group["low_rating"].sum())
            high_count = int(group["high_rating"].sum())
            rows.append({
                "app": app,
                "subjectivity": label,
                "reviews": len(group),
                "low_rating_reviews": low_count,
                "low_rating_share": low_count / len(group) if len(group) else np.nan,
                "high_rating_reviews": high_count,
                "high_rating_share": high_count / len(group) if len(group) else np.nan,
            })
    return pd.DataFrame(rows)


def _theme_pattern(terms: list[str]) -> re.Pattern[str]:
    alternatives = [re.escape(term).replace(r"\ ", r"\s+") for term in terms]
    return re.compile(r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)", re.IGNORECASE)


def summarize_low_rating_themes(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    low_rated = df[df["low_rating"]].copy()
    overall_rows: list[dict[str, object]] = []
    app_rows: list[dict[str, object]] = []
    app_order = [app for app in APP_ORDER if app in set(df["app"])]
    app_order += [app for app in sorted(df["app"].dropna().unique()) if app not in app_order]
    for theme, terms in THEMES.items():
        pattern = _theme_pattern(terms)
        overall_mentions = low_rated["review_english"].fillna("").map(lambda value: bool(pattern.search(value)))
        overall_rows.append({
            "theme": theme,
            "reviews_mentioning_theme": int(overall_mentions.sum()),
            "low_rating_review_denominator": len(low_rated),
            "share_of_low_rating_reviews": float(overall_mentions.mean()) if len(low_rated) else np.nan,
            "keyword_terms": ", ".join(terms),
        })
        for app in app_order:
            app_low = low_rated[low_rated["app"].eq(app)]
            mentions = app_low["review_english"].fillna("").map(lambda value: bool(pattern.search(value)))
            app_rows.append({
                "app": app,
                "theme": theme,
                "reviews_mentioning_theme": int(mentions.sum()),
                "low_rating_review_denominator": len(app_low),
                "share_of_low_rating_reviews": float(mentions.mean()) if len(app_low) else np.nan,
                "keyword_terms": ", ".join(terms),
            })
    overall = pd.DataFrame(overall_rows).sort_values("reviews_mentioning_theme", ascending=False)
    by_app = pd.DataFrame(app_rows)
    return overall, by_app


def _holm_adjust(p_values: list[float]) -> list[float]:
    order = np.argsort(p_values)
    adjusted_sorted: list[float] = []
    running_max = 0.0
    count = len(p_values)
    for rank, original_index in enumerate(order):
        adjusted = min(1.0, (count - rank) * p_values[int(original_index)])
        running_max = max(running_max, adjusted)
        adjusted_sorted.append(running_max)
    adjusted_original = [0.0] * count
    for rank, original_index in enumerate(order):
        adjusted_original[int(original_index)] = adjusted_sorted[rank]
    return adjusted_original


def statistical_comparisons(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return exploratory tests; self-selected reviews do not support population inference."""
    test_rows: list[dict[str, object]] = []
    pair_rows: list[dict[str, object]] = []
    apps = [app for app in APP_ORDER if app in set(df["app"])]
    apps += [app for app in sorted(df["app"].dropna().unique()) if app not in apps]

    if len(apps) >= 2:
        rating_table = pd.crosstab(df["app"], df["rating"]).reindex(index=apps, columns=[1, 2, 3, 4, 5], fill_value=0)
        chi2, p_value, degrees, expected = stats.chi2_contingency(rating_table, correction=False)
        denominator = len(df) * min(rating_table.shape[0] - 1, rating_table.shape[1] - 1)
        cramers_v = float(np.sqrt(chi2 / denominator)) if denominator else np.nan
        test_rows.append({
            "comparison": "App and five-star rating distribution",
            "method": "Pearson chi-square test of independence",
            "n": len(df), "statistic": float(chi2), "degrees_of_freedom": int(degrees),
            "p_value": float(p_value), "effect_size_name": "Cramer's V", "effect_size": cramers_v,
            "diagnostic": f"Minimum expected cell count: {expected.min():.1f}",
        })

        rating_groups = [df.loc[df["app"].eq(app), "rating"].to_numpy() for app in apps]
        rating_groups = [group for group in rating_groups if len(group)]
        if len(rating_groups) >= 2:
            result = stats.kruskal(*rating_groups)
            k = len(rating_groups)
            epsilon_squared = max(0.0, float((result.statistic - k + 1) / (len(df) - k))) if len(df) > k else np.nan
            test_rows.append({
                "comparison": "Ordinal rating distribution across apps",
                "method": "Kruskal-Wallis rank-sum test",
                "n": len(df), "statistic": float(result.statistic), "degrees_of_freedom": k - 1,
                "p_value": float(result.pvalue), "effect_size_name": "Epsilon-squared",
                "effect_size": epsilon_squared, "diagnostic": "Two-sided omnibus comparison of rating ranks.",
            })

        for index, app_a in enumerate(apps):
            for app_b in apps[index + 1:]:
                values_a = df.loc[df["app"].eq(app_a), "rating"].to_numpy()
                values_b = df.loc[df["app"].eq(app_b), "rating"].to_numpy()
                result = stats.mannwhitneyu(values_a, values_b, alternative="two-sided", method="auto")
                effect = 2 * result.statistic / (len(values_a) * len(values_b)) - 1
                pair_rows.append({
                    "app_a": app_a, "app_b": app_b, "n_app_a": len(values_a), "n_app_b": len(values_b),
                    "mann_whitney_u": float(result.statistic), "p_value": float(result.pvalue),
                    "rank_biserial_correlation": float(effect),
                })
        if pair_rows:
            adjusted = _holm_adjust([row["p_value"] for row in pair_rows])
            for row, p_adjusted in zip(pair_rows, adjusted):
                row["p_value_holm"] = p_adjusted

    if df["subjectivity"].nunique() == 2 and df["low_rating"].nunique() == 2:
        label_table = pd.crosstab(df["subjectivity"], df["low_rating"]).reindex(
            index=["Objective", "Subjective"], columns=[False, True], fill_value=0
        )
        chi2, p_value, degrees, expected = stats.chi2_contingency(label_table, correction=True)
        phi = float(np.sqrt(chi2 / len(df))) if len(df) else np.nan
        objective_share = float(label_table.loc["Objective", True] / label_table.loc["Objective"].sum())
        subjective_share = float(label_table.loc["Subjective", True] / label_table.loc["Subjective"].sum())
        test_rows.append({
            "comparison": "Subjectivity label and low rating (1–2 stars)",
            "method": "Continuity-corrected chi-square test of independence",
            "n": len(df), "statistic": float(chi2), "degrees_of_freedom": int(degrees),
            "p_value": float(p_value), "effect_size_name": "Phi coefficient", "effect_size": phi,
            "diagnostic": (
                f"Low-rating share: objective {objective_share:.1%}; subjective {subjective_share:.1%}; "
                f"difference {subjective_share - objective_share:+.1%} pts. "
                f"Minimum expected cell count: {expected.min():.1f}."
            ),
        })

    tests = pd.DataFrame(test_rows)
    pairwise = pd.DataFrame(pair_rows)
    return tests, pairwise


def data_quality_audit(df: pd.DataFrame) -> pd.DataFrame:
    raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False) if RAW_FILE.exists() else pd.DataFrame()
    audit = [
        {"check": "Published source records", "value": len(raw), "detail": "Rows in the consolidated source CSV."},
        {"check": "Cleaned records", "value": len(df), "detail": "Rows retained after required-field and range checks."},
        {"check": "Records excluded", "value": len(raw) - len(df), "detail": "Source records not present in the cleaned table."},
        {"check": "Exact duplicate source rows", "value": int(raw.duplicated().sum()) if len(raw) else np.nan,
         "detail": "Exact row duplicates in the raw source export."},
        {"check": "Duplicate cleaned record numbers", "value": int(df["source_record_number"].duplicated().sum()),
         "detail": "Expected to be zero; IDs preserve source row order."},
        {"check": "Invalid ratings in cleaned data", "value": int((~df["rating"].isin([1, 2, 3, 4, 5])).sum()),
         "detail": "Expected rating range is 1–5."},
        {"check": "Blank cleaned app or review fields", "value": int(df[["app", "review_original", "review_english", "subjectivity"]].isna().sum().sum()),
         "detail": "Required cleaned text and label fields should be populated."},
    ]
    if len(raw):
        for field in raw.columns:
            audit.append({
                "check": f"Blank raw {field} values",
                "value": int(raw[field].astype(str).str.strip().eq("").sum()),
                "detail": "Blank check on the source field before cleaning.",
            })
    return pd.DataFrame(audit)


def _save_plot(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=190, facecolor="white", bbox_inches="tight")
    plt.close()


def plot_rating_mix(mix: pd.DataFrame) -> None:
    pivot = mix.pivot(index="app", columns="rating", values="share_within_app").fillna(0)
    order = [app for app in APP_ORDER if app in pivot.index]
    pivot = pivot.reindex(order).reindex(columns=[1, 2, 3, 4, 5], fill_value=0)
    ax = pivot.plot(kind="barh", stacked=True, figsize=(8, 4.8),
                    color=[RATING_COLORS[rating] for rating in pivot.columns], width=0.7)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of reviews within app")
    ax.set_ylabel("")
    ax.set_title("Star rating mix by app")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
    ax.grid(axis="x", color="#E6E9EC", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(title="Stars", ncol=5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.36))
    _save_plot(OUTPUT_DIR / "rating_mix_by_app.png")


def plot_average_rating(app_summary: pd.DataFrame) -> None:
    chart = app_summary.sort_values("average_rating")
    y = np.arange(len(chart))
    means = chart["average_rating"].to_numpy()
    lower = means - chart["mean_rating_ci_95_low"].to_numpy()
    upper = chart["mean_rating_ci_95_high"].to_numpy() - means
    colors = [APP_COLORS.get(app, "#73889A") for app in chart["app"]]
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    for i, (mean, color) in enumerate(zip(means, colors)):
        ax.errorbar(mean, i, xerr=[[lower[i]], [upper[i]]], fmt="o", capsize=4,
                    markersize=8, color=color, ecolor=color, linewidth=2)
        ax.annotate(f"{mean:.2f} (n={int(chart.iloc[i]['reviews'])})", (mean, i),
                    xytext=(0, 10 if i == 0 else -15), textcoords="offset points",
                    ha="center", va="bottom" if i == 0 else "top",
                    fontsize=9, color="#273746")
    ax.set_yticks(y, chart["app"])
    ax.set_xlim(0, 5)
    ax.set_xlabel("Average rating (1–5), with 95% bootstrap interval")
    ax.set_title("Average review rating by app")
    ax.grid(axis="x", color="#E6E9EC", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    _save_plot(OUTPUT_DIR / "average_rating_by_app.png")


def plot_low_rating_share(app_summary: pd.DataFrame) -> None:
    chart = app_summary.sort_values("low_rating_share")
    y = np.arange(len(chart))
    share = chart["low_rating_share"].to_numpy()
    lower = share - chart["low_rating_ci_95_low"].to_numpy()
    upper = chart["low_rating_ci_95_high"].to_numpy() - share
    colors = [APP_COLORS.get(app, "#73889A") for app in chart["app"]]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for i, (value, color) in enumerate(zip(share, colors)):
        ax.errorbar(value, i, xerr=[[lower[i]], [upper[i]]], fmt="o", capsize=4,
                    markersize=8, color=color, ecolor=color, linewidth=2)
        ax.annotate(f"{value:.1%} (n={int(chart.iloc[i]['reviews'])})", (value, i),
                    xytext=(0, 10 if i == 0 else -15), textcoords="offset points",
                    ha="center", va="bottom" if i == 0 else "top",
                    fontsize=9, color="#273746")
    ax.set_yticks(y, chart["app"])
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
    ax.set_xlabel("Share of 1–2 star reviews, with 95% Wilson interval")
    ax.set_title("Low-rating share by app")
    ax.grid(axis="x", color="#E6E9EC", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    _save_plot(OUTPUT_DIR / "low_rating_share_by_app.png")


def plot_subjectivity(subjectivity_mix: pd.DataFrame) -> None:
    pivot = subjectivity_mix.pivot(index="app", columns="subjectivity", values="share_within_app").fillna(0)
    pivot = pivot.reindex([app for app in APP_ORDER if app in pivot.index]).reindex(columns=["Objective", "Subjective"], fill_value=0)
    ax = pivot.plot(kind="barh", stacked=True, figsize=(8, 4.4),
                    color={"Objective": "#E7BC66", "Subjective": "#387F70"}, width=0.7)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of reviews within app")
    ax.set_ylabel("")
    ax.set_title("Human-labeled subjectivity by app")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
    ax.grid(axis="x", color="#E6E9EC", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.31), ncol=2)
    _save_plot(OUTPUT_DIR / "subjectivity_by_app.png")


def plot_low_rating_themes_by_app(theme_by_app: pd.DataFrame, df: pd.DataFrame) -> None:
    matrix = theme_by_app.pivot(index="theme", columns="app", values="share_of_low_rating_reviews")
    apps = [app for app in APP_ORDER if app in matrix.columns]
    matrix = matrix.reindex(columns=apps)
    row_order = matrix.mean(axis=1).sort_values(ascending=False).index
    matrix = matrix.reindex(row_order)
    fig, ax = plt.subplots(figsize=(8.3, 5.2))
    values = matrix.to_numpy(dtype=float)
    image = ax.imshow(values, cmap="YlOrRd", vmin=0, vmax=1, aspect="auto")
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            if not np.isnan(values[row, col]):
                text_color = "white" if values[row, col] > 0.56 else "#273746"
                ax.text(col, row, f"{values[row, col]:.0%}", ha="center", va="center", color=text_color, fontsize=9)
    low_counts = df[df["low_rating"]].groupby("app").size()
    ax.set_xticks(np.arange(len(apps)), [f"{app}\n(n={int(low_counts.get(app, 0))})" for app in apps])
    ax.set_yticks(np.arange(len(matrix.index)), matrix.index)
    ax.set_title("Keyword flags among 1–2 star reviews by app")
    colorbar = fig.colorbar(image, ax=ax, pad=0.03)
    colorbar.set_label("Share of low-rated reviews with a keyword match")
    colorbar.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "low_rating_theme_heatmap.png", dpi=190, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    if not INPUT_FILE.exists():
        raise SystemExit("Prepared data missing. Run `python prepare_data.py` first.")
    df = pd.read_csv(INPUT_FILE)
    if df.empty:
        raise SystemExit("No review rows found in the prepared data.")
    df = prepare_analysis_data(df)

    app_summary = summarize_apps(df)
    rating_mix = rating_mix_by_app(df)
    subjectivity_mix = subjectivity_by_app(df)
    label_rating = subjectivity_low_rating_summary(df)
    themes, themes_by_app = summarize_low_rating_themes(df)
    tests, pairwise_tests = statistical_comparisons(df)
    audit = data_quality_audit(df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    app_summary.to_csv(OUTPUT_DIR / "app_summary.csv", index=False)
    rating_mix.to_csv(OUTPUT_DIR / "rating_mix_by_app.csv", index=False)
    subjectivity_mix.to_csv(OUTPUT_DIR / "subjectivity_by_app.csv", index=False)
    label_rating.to_csv(OUTPUT_DIR / "subjectivity_low_rating.csv", index=False)
    themes.to_csv(OUTPUT_DIR / "low_rating_themes.csv", index=False)
    themes_by_app.to_csv(OUTPUT_DIR / "low_rating_themes_by_app.csv", index=False)
    tests.to_csv(OUTPUT_DIR / "statistical_tests.csv", index=False)
    pairwise_tests.to_csv(OUTPUT_DIR / "pairwise_app_tests.csv", index=False)
    audit.to_csv(OUTPUT_DIR / "data_quality_audit.csv", index=False)

    plot_rating_mix(rating_mix)
    plot_average_rating(app_summary)
    plot_low_rating_share(app_summary)
    plot_subjectivity(subjectivity_mix)
    plot_low_rating_themes_by_app(themes_by_app, df)

    print(f"Reviews analyzed: {len(df):,}")
    print(f"Overall average rating: {df['rating'].mean():.2f} / 5")
    print(f"1–2 star review share: {df['low_rating'].mean():.1%}")
    print(f"4–5 star review share: {df['high_rating'].mean():.1%}")
    print("\nApp summary:")
    print(app_summary[["app", "reviews", "average_rating", "low_rating_share", "high_rating_share", "subjective_review_share"]]
          .to_string(index=False, formatters={
              "average_rating": "{:.2f}".format,
              "low_rating_share": "{:.1%}".format,
              "high_rating_share": "{:.1%}".format,
              "subjective_review_share": "{:.1%}".format,
          }))
    print("\nExploratory tests:")
    print(tests[["comparison", "method", "statistic", "p_value", "effect_size_name", "effect_size"]]
          .to_string(index=False, formatters={"statistic": "{:.3f}".format, "p_value": "{:.4g}".format, "effect_size": "{:.3f}".format}))
    print(f"\nOutput files: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
