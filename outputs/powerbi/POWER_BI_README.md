# Power BI Assets — Ride-Hailing Customer Voice

This public folder includes three static aggregate dashboard previews and the DAX measures reference. The source Power BI project embedded row-level review text, so the PBIP model and Review Explorer page are omitted from this public release.

## Included previews

| Page | PNG |
| --- | --- |
| Executive Snapshot | [01_executive_snapshot.png](previews/01_executive_snapshot.png) |
| App Scorecards | [02_app_scorecards.png](previews/02_app_scorecards.png) |
| Customer Pain Points | [03_customer_pain_points.png](previews/03_customer_pain_points.png) |

These are static previews generated from the cleaned dataset; they are not screenshots exported from Power BI Desktop. The Review Explorer preview is omitted because it displays individual review text.

## DAX measures

The standalone [Measures.tmdl](Measures.tmdl) file documents the measures used for rating mix, app comparison, review-language labels, and exploratory topics. It is provided as a reference and depends on the local model's Reviews table.

## Data and interpretation

The source is the published [SubRide v2 dataset](https://data.mendeley.com/datasets/3gsbkm8p8r/2), not synthetic data and not a live scrape. The dataset authors collected the reviews between November 2024 and March 2025. Individual review dates are unavailable. The reviews are self-selected feedback with unequal app sample sizes; findings describe this sample only.

The local build scripts can regenerate the report from the published dataset after downloading it. Review-level files and the embedded Power BI model are intentionally not included in this public repository because the review text can contain identifying details.
