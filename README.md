# Ride-Hailing Customer Voice Analysis

An exploratory analysis of **1,338 published Google Play reviews** for Gojek, Grab, and Maxim from the SubRide v2 dataset. The project compares rating patterns, review-language labels, and recurring themes in low-rated reviews.

> **Privacy note:** The source review text can include identifiable details. This public repository contains aggregate analysis, code, and summary visuals; it omits row-level review text, the raw and cleaned review exports, the Excel workbook, the embedded Power BI model, and the Review Explorer preview.

## Questions explored

- How do star-rating distributions compare across the three apps?
- What share of each app's reviews are low-rated (1–2 stars) or high-rated (4–5 stars)?
- How do the dataset's subjective/objective labels relate to ratings?
- Which topics appear most often in low-rated English translations?

## Dataset and limits

- **Source:** [SubRide v2: Subjectivity Detection in Ride-Hailing App Reviews](https://data.mendeley.com/datasets/3gsbkm8p8r/2)
- **Authors:** Violeta Arifin, Yuriashi Adelia Putri, and Richard Wiputra
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Collection window:** November 2024 to March 2025, as reported by the dataset authors
- The authors collected and labeled the reviews. This project does not scrape Google Play or contain review-level dates.

The reviews are self-selected feedback, and sample sizes differ by app. Findings describe this dataset and should not be treated as representative ratings for all customers.

## Aggregate findings

| App | Reviews | Share of sample | Average rating | 1–2 star share | 4–5 star share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gojek | 755 | 56.4% | 2.30 | 62.6% | 27.5% |
| Grab | 315 | 23.5% | 2.54 | 55.9% | 31.7% |
| Maxim | 268 | 20.0% | 3.09 | 42.9% | 48.9% |

Across all apps, the average rating is **2.52/5**. Driver experience and app/technology are the most common exploratory keyword groups among low-rated reviews. Topic matches can overlap, so counts do not add to a unique-review total.

## Workflow

```mermaid
flowchart LR
    A[Published SubRide v2 dataset] --> B[Validate and clean locally]
    B --> C[Compare app ratings and review labels]
    C --> D[Calculate statistical summaries]
    B --> E[Flag exploratory themes]
    D --> F[Aggregate CSVs and charts]
    E --> F
```

## Visual previews

### Executive Snapshot
![Executive Snapshot](outputs/powerbi/previews/01_executive_snapshot.png)

### App Scorecards
![App Scorecards](outputs/powerbi/previews/02_app_scorecards.png)

### Customer Pain Points
![Customer Pain Points](outputs/powerbi/previews/03_customer_pain_points.png)

The review-text explorer is not part of this public release.

## Repository contents

- Python scripts for data preparation, analysis, chart generation, workbook generation, and the local Streamlit app
- Aggregate CSV outputs and static charts under `outputs/`
- Three aggregate Power BI-style PNG previews
- Standalone DAX measures reference at [Measures.tmdl](outputs/powerbi/Measures.tmdl)

The complete row-level Power BI model and workbook are not published because they embed review text. The PNG previews are static renderings, not Power BI Desktop screenshots.

## Run locally

Install dependencies, download the published dataset, and generate the local outputs:

```bash
pip install -r requirements.txt
python download_data.py
python prepare_data.py
python analyze_reviews.py
python build_workbook.py
python build_powerbi_previews.py
streamlit run app.py
```

The download and processing scripts create row-level files locally. Review the source data before sharing any derivative exports.

## Statistical methods

The analysis includes a chi-square comparison of app by rating category, Kruskal–Wallis and pairwise Mann–Whitney tests, Holm adjustment, effect sizes, and confidence intervals for proportions and means. Statistical tests describe differences within this self-selected sample; they do not remove its sampling limitations.
