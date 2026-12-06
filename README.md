# Ride-Hailing Customer Voice

An exploratory customer review analysis of Gojek, Grab, and Maxim using **1,338 real Google Play reviews** from the published SubRide v2 dataset. The project includes raw and cleaned CSVs, a filterable Streamlit dashboard, statistical comparisons, and an Excel workbook with source, cleaned data, analysis tables, and charts.

## Project questions

- How do rating distributions differ across the three apps?
- Which apps have higher 1–2 star and 4–5 star review shares?
- How much of each app's sample is represented by the available reviews?
- How do human-labeled subjective and objective reviews relate to star ratings?
- Which topics are mentioned in lower-rated English translations?

## Data workflow

```mermaid
flowchart LR
    A[SubRide v2 dataset on Mendeley Data] --> B[Download source ZIP]
    B --> C[Export consolidated source table]
    C --> D[Raw CSV with original source fields]
    D --> E[Validate rating, label, and required text]
    E --> F[Cleaned CSV with source row ID]
    F --> G[App and rating analysis]
    F --> H[Review-label comparison]
    F --> I[Exploratory keyword flags]
    G --> J[Excel workbook, charts, and Streamlit dashboard]
    H --> J
    I --> J
```

## Analysis workflow

```mermaid
flowchart TD
    A[1,338 published reviews] --> B[Compare 1 to 5 star distributions]
    B --> C[Calculate average rating and rating shares]
    C --> D[Add 95% intervals for sample proportions and means]
    D --> E[Compare app rating patterns with rank and contingency tests]
    A --> F[Search English translations with documented keyword rules]
    F --> G[Compare theme rates within low-rated reviews by app]
    E --> H[Interpret effect sizes and self-selection limits]
    G --> H
```

## Dataset

- **Source:** [SubRide: Subjectivity Detection in Ride-Hailing App Reviews, version 2](https://data.mendeley.com/datasets/3gsbkm8p8r/2)
- **Authors:** Violeta Arifin, Yuriashi Adelia Putri, and Richard Wiputra
- **DOI:** [10.17632/3gsbkm8p8r.2](https://doi.org/10.17632/3gsbkm8p8r.2)
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Collection window:** November 2024 to March 2025, as described by the dataset authors
- **Reviews:** 1,338 consolidated records across Gojek, Grab, and Maxim
- **Fields:** app, 1–5 star score, original Indonesian text, provided English translation, and human-assigned subjectivity label

The research authors collected and labeled these reviews. This project uses their published dataset; it does **not** scrape Google Play. The source has no date for each individual review, so the project does not create a time trend.

## Main findings in this dataset

| App | Reviews | Share of sample | Average rating | 1–2 star share | 4–5 star share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gojek | 755 | 56.4% | 2.30 | 62.6% | 27.5% |
| Grab | 315 | 23.5% | 2.54 | 55.9% | 31.7% |
| Maxim | 268 | 20.0% | 3.09 | 42.9% | 48.9% |

Across all apps, the average rating is **2.52/5**. **57.1%** of reviews are 1–2 stars and **32.8%** are 4–5 stars. Gojek contributes 56.4% of the sample, so the number of reviews is not balanced by app. The share-based comparisons make that difference visible.

The two largest keyword flags among 1–2 star reviews are **Driver experience** (296 of 764, 38.7%) and **App and technology** (289 of 764, 37.8%). Reviews can match more than one topic. These are exploratory text flags, not manually validated complaint categories.

The sample's low-rating share is 65.3% among reviews labeled Objective and 53.9% among reviews labeled Subjective. The subjectivity label describes the review's language, not whether its sentiment is positive or negative.

## Visualizations

### Rating distributions

![Star rating mix by app](outputs/rating_mix_by_app.png)

![Average rating by app with bootstrap intervals](outputs/average_rating_by_app.png)

![Low-rating share by app with Wilson intervals](outputs/low_rating_share_by_app.png)

### Review topics and labels

![Keyword flags among low-rated reviews by app](outputs/low_rating_theme_heatmap.png)

![Subjectivity label share by app](outputs/subjectivity_by_app.png)

## Statistical comparisons

The analysis includes a chi-square comparison of app by star-rating category, a Kruskal–Wallis comparison of ordinal ratings, Holm-adjusted pairwise Mann–Whitney comparisons, and an association check between subjectivity and low rating. It reports effect sizes alongside p-values. The omnibus rating tests identify differences within this dataset, while the small effect sizes show that statistical separation should not be confused with a large practical difference.

Reviews are self-selected Google Play feedback, not a random sample of all customers. Confidence intervals describe sampling variation under a simplified model, and p-values do not make the review sample representative. Use the results to describe this dataset, not to claim that one app is better for every customer.

## Raw and cleaned data

- [`data/raw/subride_reviews_raw.csv`](data/raw/subride_reviews_raw.csv) keeps the five source fields from the consolidated published CSV.
- [`data/processed/ride_hailing_reviews.csv`](data/processed/ride_hailing_reviews.csv) contains normalized columns, numeric ratings, readable subjectivity labels, and a `source_record_number` to trace each cleaned record to its row in the raw CSV.
- Current reconciliation: 1,338 raw rows, 1,338 cleaned rows, 0 excluded rows, and no blank source fields, invalid scores, invalid labels, or exact duplicate rows.
- The downloaded ZIP archive is created locally by the download script and is not committed to Git.

## Excel workbook

The Excel workbook includes a chart dashboard, app rating analysis, a dedicated statistical tests sheet, theme rates by app, subjectivity comparisons, an audit and data dictionary, and separate raw and cleaned data sheets.

[`outputs/ride_hailing_review_analytics_2026-12-06/ride_hailing_customer_voice.xlsx`](outputs/ride_hailing_review_analytics_2026-12-06/ride_hailing_customer_voice.xlsx)

## Power BI report

The project includes a four-page editable Power BI report with a TMDL semantic model, an embedded copy of the cleaned review data, a consistent color theme, and organized DAX measures for rating mix, app comparison, review-language labels, and exploratory customer themes.

- [Open the Power BI project](outputs/powerbi/RideHailingCustomerExperience.pbip)
- [Power BI setup, page guide, and measure definitions](outputs/powerbi/POWER_BI_README.md)
- [Four PNG dashboard previews](outputs/powerbi/previews/)
- [Project builder script](build_powerbi_project.py)

The four pages are **Executive Snapshot**, **App Scorecards**, **Customer Pain Points**, and **Review Explorer**. Theme measures intentionally retain overlapping keyword matches, and the sample has no review-level dates. Power BI Desktop was not installed in the build environment, so this PBIP project has not been opened or visually rendered there; see the Power BI guide before opening it locally.

## Project structure

```text
data/
├── raw/
│   ├── SubRide_v2.zip                 # Downloaded locally; ignored by Git
│   └── subride_reviews_raw.csv         # Published source fields
└── processed/
    └── ride_hailing_reviews.csv        # Cleaned, traceable analysis data

outputs/
├── ride_hailing_review_analytics_2026-12-06/
│   └── ride_hailing_customer_voice.xlsx
├── powerbi/
│   ├── RideHailingCustomerExperience.pbip
│   ├── RideHailingCustomerExperience.Report/
│   ├── RideHailingCustomerExperience.SemanticModel/
│   └── POWER_BI_README.md
├── app_summary.csv
├── data_quality_audit.csv
├── low_rating_themes.csv
├── low_rating_themes_by_app.csv
├── pairwise_app_tests.csv
├── statistical_tests.csv
├── subjectivity_low_rating.csv
└── charts and other supporting CSV summaries
```

## Run locally

```bash
python -m venv .venv
```

Activate the environment, then run:

```bash
pip install -r requirements.txt
python download_data.py
python prepare_data.py
python analyze_reviews.py
python build_workbook.py
streamlit run app.py
```

`prepare_data.py` extracts both the raw source CSV and cleaned CSV from the downloaded archive. `analyze_reviews.py` regenerates the summary CSVs, statistical comparisons, audit table, and static charts. `build_workbook.py` creates the Excel dashboard, analysis sheets, and raw/cleaned data sheets. The Streamlit dashboard provides app, rating, and subjectivity filters and lets you download the filtered review rows.

## Method and limitations

- Low rating means 1–2 stars. High rating means 4–5 stars. Rating is ordinal; the average is included as a compact summary, not as a complete representation of the rating distribution.
- Average-rating intervals use a percentile bootstrap. Low-rating share intervals use the Wilson score method.
- App-level rating distributions use a chi-square test and Cramer's V. Rating ranks use Kruskal–Wallis and pairwise Mann–Whitney tests with Holm adjustment.
- Topic flags search the source-provided English translations with documented keyword lists. Flags can overlap and may miss wording or context. They are not sentiment analysis or manual topic coding.
- The data does not include individual review dates, customer IDs, trip values, or order records. The project cannot measure trends, retention, revenue, or repeat purchase behavior.

## Outputs

- `data/raw/subride_reviews_raw.csv` — raw source records
- `data/processed/ride_hailing_reviews.csv` — cleaned review records
- `outputs/app_summary.csv` — sample sizes, rating measures, and confidence intervals by app
- `outputs/rating_mix_by_app.csv` — counts and within-app shares for each rating
- `outputs/low_rating_themes_by_app.csv` — keyword-match rates among each app's 1–2 star reviews
- `outputs/subjectivity_low_rating.csv` — low/high rating shares by app and language label
- `outputs/statistical_tests.csv` and `outputs/pairwise_app_tests.csv` — exploratory tests and effect sizes
- `outputs/data_quality_audit.csv` — source-to-cleaned reconciliation and field checks

## Citation

Arifin, Violeta; Putri, Yuriashi Adelia; Wiputra, Richard (2025), “SubRide: Subjectivity Detection in Ride-Hailing App Reviews”, Mendeley Data, V2, DOI: [10.17632/3gsbkm8p8r.2](https://doi.org/10.17632/3gsbkm8p8r.2).

