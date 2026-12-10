from __future__ import annotations

import csv
import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"
SEED = 20261210
ORDER_LINES = 48_000


@dataclass(frozen=True)
class Product:
    sku: str
    category: str
    list_price: float
    unit_cost: float


CATEGORIES = {
    "Automation": (520.0, 0.58),
    "Safety": (96.0, 0.49),
    "Maintenance": (185.0, 0.54),
    "Electrical": (310.0, 0.57),
}
SEGMENTS = ["Enterprise", "Mid-market", "SMB"]
SEGMENT_WEIGHTS = [0.28, 0.42, 0.30]
GUARDRAILS = {"Enterprise": 0.14, "Mid-market": 0.10, "SMB": 0.07}
REGIONS = ["Northeast", "South", "Midwest", "West"]
CHANNELS = ["Direct", "Partner", "Digital"]
CHANNEL_WEIGHTS = [0.53, 0.29, 0.18]


def month_sequence() -> list[tuple[int, int]]:
    return [(year, month) for year in (2024, 2025) for month in range(1, 13)]


def build_products() -> list[Product]:
    products: list[Product] = []
    for category_index, (category, (base_price, cost_ratio)) in enumerate(CATEGORIES.items()):
        for item in range(1, 9):
            multiplier = 0.62 + item * 0.105
            price = round(base_price * multiplier, 2)
            cost = round(price * (cost_ratio + (item % 3 - 1) * 0.012), 2)
            products.append(
                Product(
                    sku=f"{category[:2].upper()}-{category_index + 1}{item:02d}",
                    category=category,
                    list_price=price,
                    unit_cost=cost,
                )
            )
    return products


def build_customers(rng: random.Random) -> list[dict[str, str]]:
    customers = []
    for index in range(1, 241):
        segment = rng.choices(SEGMENTS, SEGMENT_WEIGHTS, k=1)[0]
        region = rng.choice(REGIONS)
        customers.append(
            {
                "customer_id": f"C{index:04d}",
                "customer_name": f"Account {index:04d}",
                "segment": segment,
                "region": region,
            }
        )
    return customers


def generate_rows() -> list[dict[str, object]]:
    rng = random.Random(SEED)
    products = build_products()
    customers = build_customers(rng)
    months = month_sequence()
    rows: list[dict[str, object]] = []

    for line_number in range(1, ORDER_LINES + 1):
        year, month = months[(line_number - 1) % len(months)]
        customer = rng.choice(customers)
        product = rng.choice(products)
        channel = rng.choices(CHANNELS, CHANNEL_WEIGHTS, k=1)[0]
        quantity_base = {"Enterprise": 18, "Mid-market": 9, "SMB": 4}[customer["segment"]]
        quantity = max(1, int(rng.lognormvariate(math.log(quantity_base), 0.55)))

        annual_price = 1.0 if year == 2024 else 1.038
        seasonal_price = 1 + (month - 6.5) * 0.0008
        list_price = round(product.list_price * annual_price * seasonal_price, 2)

        segment_discount = {"Enterprise": 0.105, "Mid-market": 0.072, "SMB": 0.038}[customer["segment"]]
        channel_discount = {"Direct": 0.012, "Partner": 0.035, "Digital": -0.006}[channel]
        discount = segment_discount + channel_discount + rng.gauss(0, 0.032)

        exception = rng.random() < 0.15
        if exception:
            discount += rng.uniform(0.035, 0.09)
        if year == 2025 and month >= 7 and channel in ("Direct", "Partner") and rng.random() < 0.22:
            discount += rng.uniform(0.025, 0.065)
            exception = True
        discount = round(min(0.31, max(0, discount)), 4)

        realized_price = round(list_price * (1 - discount), 2)
        inflation = 1.0 if year == 2024 else 1.024
        unit_cost = round(product.unit_cost * inflation * (1 + rng.gauss(0, 0.008)), 2)
        freight_rate = {"Northeast": 0.021, "South": 0.025, "Midwest": 0.019, "West": 0.031}[customer["region"]]
        freight = round(realized_price * quantity * freight_rate, 2)
        revenue = round(realized_price * quantity, 2)
        product_cost = round(unit_cost * quantity, 2)
        contribution = round(revenue - product_cost - freight, 2)
        contribution_margin = contribution / revenue if revenue else 0
        guardrail = GUARDRAILS[customer["segment"]]
        excess_discount = max(0, discount - guardrail)
        gross_leakage = round(excess_discount * list_price * quantity, 2)
        recoverable = round(gross_leakage * 0.55, 2)

        rows.append(
            {
                "order_line_id": f"OL{line_number:06d}",
                "order_date": date(year, month, 1).isoformat(),
                **customer,
                "channel": channel,
                "sku": product.sku,
                "category": product.category,
                "quantity": quantity,
                "list_price": list_price,
                "discount_rate": discount,
                "realized_price": realized_price,
                "unit_cost": unit_cost,
                "freight": freight,
                "revenue": revenue,
                "contribution": contribution,
                "contribution_margin": round(contribution_margin, 6),
                "guardrail": guardrail,
                "below_guardrail": int(discount > guardrail),
                "exception": int(exception),
                "gross_leakage": gross_leakage,
                "recoverable_opportunity": recoverable,
            }
        )
    return rows


def aggregate(rows: list[dict[str, object]], key: str) -> list[dict[str, object]]:
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for row in rows:
        value = str(row[key])
        bucket = buckets[value]
        bucket["lines"] += 1
        for metric in ("revenue", "contribution", "gross_leakage", "recoverable_opportunity"):
            bucket[metric] += float(row[metric])
        bucket["below_guardrail_lines"] += int(row["below_guardrail"])
    result = []
    for label, values in buckets.items():
        revenue = values["revenue"]
        result.append(
            {
                "label": label,
                "lines": int(values["lines"]),
                "revenue": round(revenue, 2),
                "contribution": round(values["contribution"], 2),
                "margin_rate": round(values["contribution"] / revenue, 6),
                "below_guardrail_rate": round(values["below_guardrail_lines"] / values["lines"], 6),
                "gross_leakage": round(values["gross_leakage"], 2),
                "recoverable_opportunity": round(values["recoverable_opportunity"], 2),
            }
        )
    return sorted(result, key=lambda item: item["recoverable_opportunity"], reverse=True)


def price_volume_mix(rows: list[dict[str, object]]) -> dict[str, float]:
    by_year_sku: dict[tuple[int, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for row in rows:
        year = int(str(row["order_date"])[:4])
        bucket = by_year_sku[(year, str(row["sku"]))]
        bucket["quantity"] += int(row["quantity"])
        bucket["revenue"] += float(row["revenue"])

    price_effect = 0.0
    total_quantity_2024 = sum(bucket["quantity"] for (year, _), bucket in by_year_sku.items() if year == 2024)
    total_quantity_2025 = sum(bucket["quantity"] for (year, _), bucket in by_year_sku.items() if year == 2025)
    revenue_2024 = sum(bucket["revenue"] for (year, _), bucket in by_year_sku.items() if year == 2024)
    revenue_2025 = sum(bucket["revenue"] for (year, _), bucket in by_year_sku.items() if year == 2025)
    average_price_2024 = revenue_2024 / total_quantity_2024
    for product in build_products():
        prior = by_year_sku[(2024, product.sku)]
        current = by_year_sku[(2025, product.sku)]
        q0, q1 = prior["quantity"], current["quantity"]
        p0 = prior["revenue"] / q0 if q0 else 0
        p1 = current["revenue"] / q1 if q1 else 0
        price_effect += (p1 - p0) * q1
    volume_effect = (total_quantity_2025 - total_quantity_2024) * average_price_2024
    change = revenue_2025 - revenue_2024
    mix_effect = change - price_effect - volume_effect
    return {
        "revenue_2024": round(revenue_2024, 2),
        "revenue_2025": round(revenue_2025, 2),
        "change": round(change, 2),
        "price_effect": round(price_effect, 2),
        "volume_effect": round(volume_effect, 2),
        "mix_effect": round(mix_effect, 2),
    }


def build_summary(rows: list[dict[str, object]]) -> dict[str, object]:
    revenue = sum(float(row["revenue"]) for row in rows)
    contribution = sum(float(row["contribution"]) for row in rows)
    opportunity = sum(float(row["recoverable_opportunity"]) for row in rows)
    guardrail_revenue = sum(float(row["revenue"]) for row in rows if int(row["below_guardrail"]))
    latest = [row for row in rows if str(row["order_date"]) >= "2025-10-01"]
    latest_revenue = sum(float(row["revenue"]) for row in latest)
    latest_contribution = sum(float(row["contribution"]) for row in latest)

    customer_groups = aggregate(rows, "customer_id")
    review_queue = sorted(
        [item for item in customer_groups if item["lines"] >= 80],
        key=lambda item: (item["recoverable_opportunity"], -item["margin_rate"]),
        reverse=True,
    )[:20]

    return {
        "metadata": {
            "synthetic": True,
            "seed": SEED,
            "generated_order_lines": len(rows),
            "period_start": min(str(row["order_date"]) for row in rows),
            "period_end": max(str(row["order_date"]) for row in rows),
        },
        "headline": {
            "revenue": round(revenue, 2),
            "contribution": round(contribution, 2),
            "contribution_margin": round(contribution / revenue, 6),
            "revenue_below_guardrail": round(guardrail_revenue, 2),
            "revenue_below_guardrail_share": round(guardrail_revenue / revenue, 6),
            "recoverable_opportunity": round(opportunity, 2),
            "latest_quarter_margin": round(latest_contribution / latest_revenue, 6),
        },
        "price_volume_mix": price_volume_mix(rows),
        "by_category": aggregate(rows, "category"),
        "by_segment": aggregate(rows, "segment"),
        "by_region": aggregate(rows, "region"),
        "by_channel": aggregate(rows, "channel"),
        "review_queue": review_queue,
    }


def write_outputs(rows: list[dict[str, object]], summary: dict[str, object]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    order_path = DATA_DIR / "order_lines.csv"
    with order_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (OUTPUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    queue = summary["review_queue"]
    with (OUTPUT_DIR / "review_queue.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(queue[0].keys()))
        writer.writeheader()
        writer.writerows(queue)


def main() -> None:
    rows = generate_rows()
    summary = build_summary(rows)
    write_outputs(rows, summary)
    headline = summary["headline"]
    print(f"Generated {len(rows):,} order lines")
    print(f"Revenue: ${headline['revenue']:,.0f}")
    print(f"Contribution margin: {headline['contribution_margin']:.1%}")
    print(f"Recoverable scenario: ${headline['recoverable_opportunity']:,.0f}")


if __name__ == "__main__":
    main()

