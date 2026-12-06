"""Interactive dashboard for the SubRide ride-hailing review sample."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from analyze_reviews import (
    APP_COLORS,
    rating_mix_by_app,
    statistical_comparisons,
    subjectivity_low_rating_summary,
    summarize_apps,
    summarize_low_rating_themes,
)

PROJECT_DIR = Path(__file__).resolve().parent
DATA_FILE = PROJECT_DIR / "data" / "processed" / "ride_hailing_reviews.csv"
APP_ORDER = ["Gojek", "Grab", "Maxim"]
RATING_COLORS = {1: "#B94743", 2: "#DB805A", 3: "#E3C75B", 4: "#72A99A", 5: "#347A6B"}

st.set_page_config(page_title="Ride-Hailing Customer Voice", layout="wide")
st.title("Ride-Hailing Customer Voice")
st.caption("Ratings, review language, and customer experience signals from the SubRide v2 sample.")

if not DATA_FILE.exists():
    st.info("Prepared data is missing. Run `python download_data.py` and `python prepare_data.py` first.")
    st.stop()

df = pd.read_csv(DATA_FILE)
df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
df["low_rating"] = df["rating"].le(2)
df["high_rating"] = df["rating"].ge(4)
df["is_subjective"] = df["subjectivity"].eq("Subjective")

st.sidebar.header("Review filters")
selected_apps = st.sidebar.multiselect("App", APP_ORDER, default=APP_ORDER)
selected_ratings = st.sidebar.multiselect("Star rating", [1, 2, 3, 4, 5], default=[1, 2, 3, 4, 5])
selected_labels = st.sidebar.multiselect("Subjectivity label", ["Objective", "Subjective"], default=["Objective", "Subjective"])
view = df[
    df["app"].isin(selected_apps)
    & df["rating"].isin(selected_ratings)
    & df["subjectivity"].isin(selected_labels)
].copy()

st.caption("Reviews were collected from Google Play between November 2024 and March 2025. The dataset has no date for each review, so this dashboard does not show time trends.")
if view.empty:
    st.warning("No reviews match the selected filters.")
    st.stop()

view["low_rating"] = view["rating"].le(2)
view["high_rating"] = view["rating"].ge(4)
view["is_subjective"] = view["subjectivity"].eq("Subjective")
summary = summarize_apps(view, bootstrap_samples=1200)
rating_mix = rating_mix_by_app(view)
label_rating = subjectivity_low_rating_summary(view)
theme_summary, theme_by_app = summarize_low_rating_themes(view)

metrics = st.columns(4)
metrics[0].metric("Reviews in view", f"{len(view):,}")
metrics[1].metric("Average rating", f"{view['rating'].mean():.2f} / 5")
metrics[2].metric("1–2 star share", f"{view['low_rating'].mean():.1%}")
metrics[3].metric("4–5 star share", f"{view['high_rating'].mean():.1%}")

overview, themes_tab, labels_tab, reviews_tab = st.tabs(["Overview", "Issue themes", "Rating and labels", "Reviews"])

with overview:
    left, right = st.columns(2)
    with left:
        mix_chart = px.bar(
            rating_mix,
            x="share_within_app",
            y="app",
            color="rating",
            orientation="h",
            barmode="stack",
            category_orders={"app": [app for app in APP_ORDER if app in set(view["app"])], "rating": [1, 2, 3, 4, 5]},
            color_discrete_map=RATING_COLORS,
            title="Star-rating distribution by app",
            labels={"app": "App", "share_within_app": "Share of reviews", "rating": "Stars"},
            hover_data={"reviews": True, "share_within_app": ":.1%"},
        )
        mix_chart.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=True, gridcolor="#E6E9EC")
        mix_chart.update_yaxes(title=None)
        mix_chart.update_layout(legend_title_text="Stars", legend=dict(orientation="h", y=-0.2), height=390)
        st.plotly_chart(mix_chart, use_container_width=True)

    with right:
        summary["mean_error_plus"] = summary["mean_rating_ci_95_high"] - summary["average_rating"]
        summary["mean_error_minus"] = summary["average_rating"] - summary["mean_rating_ci_95_low"]
        mean_chart = px.scatter(
            summary,
            x="average_rating",
            y="app",
            color="app",
            color_discrete_map=APP_COLORS,
            error_x="mean_error_plus",
            error_x_minus="mean_error_minus",
            category_orders={"app": list(reversed([app for app in APP_ORDER if app in set(view["app"])]))},
            title="Average rating with 95% bootstrap interval",
            labels={"app": "App", "average_rating": "Average rating (1–5)"},
            hover_data={"reviews": True, "mean_rating_ci_95_low": ":.2f", "mean_rating_ci_95_high": ":.2f"},
        )
        mean_chart.update_xaxes(range=[0, 5], dtick=1, showgrid=True, gridcolor="#E6E9EC")
        mean_chart.update_yaxes(title=None)
        mean_chart.update_layout(showlegend=False, height=390)
        st.plotly_chart(mean_chart, use_container_width=True)

    st.dataframe(
        summary[["app", "reviews", "sample_share", "average_rating", "median_rating", "low_rating_share", "low_rating_ci_95_low", "low_rating_ci_95_high", "high_rating_share", "high_minus_low_share"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "sample_share": st.column_config.NumberColumn("Share of sample", format="percent"),
            "average_rating": st.column_config.NumberColumn("Average rating", format="%.2f"),
            "median_rating": st.column_config.NumberColumn("Median rating", format="%.0f"),
            "low_rating_share": st.column_config.NumberColumn("1–2 star share", format="percent"),
            "low_rating_ci_95_low": st.column_config.NumberColumn("Low-share CI, lower", format="percent"),
            "low_rating_ci_95_high": st.column_config.NumberColumn("Low-share CI, upper", format="percent"),
            "high_rating_share": st.column_config.NumberColumn("4–5 star share", format="percent"),
            "high_minus_low_share": st.column_config.NumberColumn("4–5 share minus 1–2 share", format="percent"),
        },
    )

with themes_tab:
    st.caption("Each topic is an exploratory keyword flag in the provided English translation. A review can match multiple topics; the flags are not manually coded issue labels.")
    if int(view["low_rating"].sum()) == 0:
        st.info("The current filters contain no 1–2 star reviews, so low-rating themes are not available.")
    else:
        theme_pivot = theme_by_app.pivot(index="theme", columns="app", values="share_of_low_rating_reviews")
        theme_pivot = theme_pivot.reindex(columns=[app for app in APP_ORDER if app in theme_pivot.columns])
        heatmap = px.imshow(
            theme_pivot,
            text_auto=".0%",
            zmin=0,
            zmax=1,
            color_continuous_scale="YlOrRd",
            aspect="auto",
            title="Share of 1–2 star reviews with a topic keyword",
            labels={"x": "App", "y": "Exploratory topic", "color": "Share"},
        )
        heatmap.update_layout(height=410)
        st.plotly_chart(heatmap, use_container_width=True)
        left, right = st.columns(2)
        with left:
            chart = px.bar(
                theme_summary.sort_values("share_of_low_rating_reviews"),
                x="share_of_low_rating_reviews",
                y="theme",
                orientation="h",
                color_discrete_sequence=["#3979A8"],
                title="Topic mentions across all low-rated reviews",
                labels={"share_of_low_rating_reviews": "Share of 1–2 star reviews", "theme": "Exploratory topic"},
                hover_data={"reviews_mentioning_theme": True, "low_rating_review_denominator": True},
            )
            chart.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=True, gridcolor="#E6E9EC")
            chart.update_layout(height=370)
            st.plotly_chart(chart, use_container_width=True)
        with right:
            st.dataframe(
                theme_by_app[["app", "theme", "reviews_mentioning_theme", "low_rating_review_denominator", "share_of_low_rating_reviews", "keyword_terms"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "share_of_low_rating_reviews": st.column_config.NumberColumn("Share of low ratings", format="percent"),
                    "keyword_terms": st.column_config.TextColumn("Matched keywords", width="large"),
                },
            )

with labels_tab:
    st.caption("Subjective/objective is the dataset's human-assigned language label. It is not a positive/negative sentiment label.")
    chart = px.bar(
        label_rating,
        x="app",
        y="low_rating_share",
        color="subjectivity",
        barmode="group",
        category_orders={"app": [app for app in APP_ORDER if app in set(view["app"])], "subjectivity": ["Objective", "Subjective"]},
        color_discrete_map={"Objective": "#D9A84E", "Subjective": "#3979A8"},
        title="1–2 star share by subjectivity label",
        labels={"app": "App", "low_rating_share": "Share rated 1–2 stars", "subjectivity": "Label"},
        hover_data={"reviews": True, "low_rating_reviews": True},
    )
    chart.update_yaxes(tickformat=".0%", range=[0, 1], showgrid=True, gridcolor="#E6E9EC")
    chart.update_layout(height=420)
    st.plotly_chart(chart, use_container_width=True)

    if len(selected_apps) == len(APP_ORDER) and len(selected_ratings) == 5 and len(selected_labels) == 2:
        full_tests, pairwise = statistical_comparisons(df)
        st.subheader("Exploratory statistical comparisons")
        st.dataframe(full_tests, use_container_width=True, hide_index=True)
        st.dataframe(pairwise, use_container_width=True, hide_index=True)
        st.caption("Tests describe associations in this self-selected review sample. Small p-values do not make these results representative of all customers; effect sizes are included alongside p-values.")

with reviews_tab:
    st.caption("The source provides both Indonesian review text and an English translation. The first 300 matching rows are shown; download the filtered view for the full set.")
    st.download_button(
        "Download filtered reviews as CSV",
        view[["source_record_number", "app", "rating", "review_original", "review_english", "subjectivity"]].to_csv(index=False).encode("utf-8-sig"),
        file_name="filtered_ride_hailing_reviews.csv",
        mime="text/csv",
    )
    st.dataframe(
        view[["source_record_number", "app", "rating", "subjectivity", "review_original", "review_english"]].head(300),
        use_container_width=True,
        hide_index=True,
        column_config={
            "review_original": st.column_config.TextColumn("Original Indonesian review", width="large"),
            "review_english": st.column_config.TextColumn("Provided English translation", width="large"),
        },
    )

with st.expander("Source and interpretation notes"):
    st.markdown(
        """
        - Source: [SubRide v2 on Mendeley Data](https://data.mendeley.com/datasets/3gsbkm8p8r/2), licensed under CC BY 4.0.
        - The research authors collected the Google Play reviews. This project analyzes their published dataset and does not scrape Google Play.
        - Ratings are treated as an ordinal customer feedback measure. Low rating means 1–2 stars; high rating means 4–5 stars.
        - The sample contains no per-review date, customer identifier, trip value, or order data. It cannot support trend, retention, or revenue analysis.
        - App review counts are imbalanced, and review authors self-select. Avoid interpreting these figures as population estimates.
        """
    )
