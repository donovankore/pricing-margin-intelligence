# Pricing & Margin Intelligence

An auditable commercial-analytics case study for a synthetic industrial distributor. The project turns order-line data into a review queue for discount leakage, customer and product profitability, price-volume-mix movement, and a controlled margin-recovery scenario.

## Decision question

Where is commercial discounting eroding contribution margin, and which accounts or product families should a finance and revenue-operations team review first?

## What is included

- A deterministic generator for 48,000 synthetic order lines across 24 months.
- Documented price, discount, cost, freight, and contribution-margin definitions.
- Guardrail testing by customer segment.
- Product, customer, region, and channel profitability summaries.
- A price-volume-mix bridge comparing 2025 with 2024.
- A conservative recovery scenario applied only to the excess discount above the stated guardrail.
- Automated integrity tests and a static executive dashboard.

## Reproduce the analysis

```bash
python3 src/build_analysis.py
python3 -m unittest discover -s tests -v
```

Open `dashboard/index.html` after running the pipeline.

## Analytical boundaries

All organizations, customers, transactions, prices, costs, and results are synthetic. The opportunity scenario is not realized savings and does not model demand elasticity, competitive response, customer churn, taxes, returns, or working-capital effects. The output is a prioritization device for commercial review, not an automated pricing decision.

## Repository structure

```text
src/build_analysis.py        deterministic generator and analysis
tests/test_pipeline.py       integrity and calculation tests
data/processed/order_lines.csv
outputs/summary.json         headline results and grouped metrics
outputs/review_queue.csv     accounts ranked for analyst review
dashboard/index.html         executive decision view
```

