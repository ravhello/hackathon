"""Deterministic, inventory-aware sports retail recommendation demo."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import permutations
from statistics import mean

PRODUCTS = {
    "Running": (
        ("Pace Road Shoes", 92), ("Tempo Socks", 14), ("Hydration Belt", 34),
        ("Reflective Vest", 29), ("Trail Running Shoes", 110), ("Running Cap", 19),
    ),
    "Cycling": (
        ("Road Helmet", 68), ("Insulated Bottle", 16), ("Mini Bike Pump", 24),
        ("Padded Gloves", 22), ("Rear Safety Light", 35), ("Saddle Bag", 26),
    ),
    "Hiking": (
        ("Summit Daypack", 64), ("Trekking Poles", 48), ("Trail Gaiters", 26),
        ("Water Filter", 38), ("Merino Hiking Socks", 20), ("Pack Rain Cover", 15),
    ),
    "Fitness": (
        ("Training Mat", 42), ("Resistance Bands", 24), ("Foam Roller", 30),
        ("Training Towel", 12), ("Adjustable Jump Rope", 17), ("Grip Pads", 13),
    ),
    "Swimming": (
        ("Lane Swim Goggles", 28), ("Silicone Swim Cap", 12), ("Kickboard", 23),
        ("Microfiber Towel", 25), ("Training Fins", 36), ("Mesh Gear Bag", 18),
    ),
    "Tennis": (
        ("Court Racket", 86), ("Practice Balls", 11), ("Tennis Overgrip", 10),
        ("Court Shoes", 74), ("Wristbands", 13), ("Racket Cover", 18),
    ),
}
START = date(2025, 2, 1)


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    sport: str
    price: int


@dataclass(frozen=True)
class Basket:
    shopper: str
    day: date
    items: tuple[str, ...]


@dataclass(frozen=True)
class Pick:
    product: Product
    reason: str


def in_stock(product_id: str, day: date) -> bool:
    """Replay a small seasonal stock rotation using the fictional SKU number."""
    return ((day - START).days + 3 * int(product_id[1:])) % 11 != 0


def synthetic_world(seed: int = 42) -> tuple[dict[str, Product], list[Basket], date]:
    rng = random.Random(seed)
    catalog = {}
    groups = {}
    for sport, assortment in PRODUCTS.items():
        group = []
        for name, price in assortment:
            sku = f"P{len(catalog) + 1:02d}"
            catalog[sku] = Product(sku, name, sport, price)
            group.append(sku)
        groups[sport] = tuple(group)

    baskets = []
    for sport, primary_group in groups.items():
        for number in range(1, 21):
            shopper = f"{sport} {number:02d}"
            secondary_group = rng.choice([group for group in groups.values() if group != primary_group])
            days = rng.sample(range(21), 9) + rng.sample(range(21, 28), 2)
            for offset in sorted(days):
                day = START + timedelta(days=offset)
                group = primary_group if rng.random() < 0.83 else secondary_group
                available = [sku for sku in group if in_stock(sku, day)]
                first = rng.choices(available, weights=[6 - group.index(sku) for sku in available])[0]
                items = [first]
                companion = group[group.index(first) ^ 1]
                if companion in available and rng.random() < 0.54:
                    items.append(companion)
                baskets.append(Basket(shopper, day, tuple(items)))
    return catalog, sorted(baskets, key=lambda basket: (basket.day, basket.shopper)), START + timedelta(days=21)


def profiles(baskets: list[Basket]) -> list[str]:
    return sorted({basket.shopper for basket in baskets})


class Recommender:
    """Rank available products using popularity, profile history and co-purchases."""

    def __init__(self, catalog: dict[str, Product], baskets: list[Basket]):
        self.catalog = catalog
        self.popularity: Counter[str] = Counter()
        self.by_shopper: dict[str, list[Basket]] = defaultdict(list)
        self.pairs: Counter[tuple[str, str]] = Counter()
        for basket in baskets:
            self.popularity.update(basket.items)
            self.by_shopper[basket.shopper].append(basket)
            self.pairs.update(permutations(dict.fromkeys(basket.items), 2))

    def available(self, product_id: str, day: date) -> bool:
        return product_id in self.catalog and in_stock(product_id, day)

    def history(self, shopper: str | None) -> list[Basket]:
        return list(self.by_shopper.get(shopper, ())) if shopper else []

    def recommend(
        self, shopper: str | None, day: date, basket=(), k: int = 5, *, personalized: bool = True
    ) -> list[Pick]:
        cart = set(basket)
        history = self.history(shopper) if personalized else []
        item_counts = Counter(sku for order in history for sku in order.items)
        sport_counts = Counter(self.catalog[sku].sport for sku in item_counts.elements())
        item_total = max(1, item_counts.total())
        popularity_peak = max(self.popularity.values(), default=1)
        ranked = []
        for sku, product in self.catalog.items():
            if sku in cart or not self.available(sku, day):
                continue
            popularity = self.popularity[sku] / popularity_peak
            affinity = sport_counts[product.sport] / item_total
            repeat = item_counts[sku] / item_total
            complement = max(
                (self.pairs[anchor, sku] / max(1, self.popularity[anchor]) for anchor in cart),
                default=0.0,
            ) if personalized else 0.0
            score = popularity + 2.0 * affinity + 0.8 * repeat + 4.0 * complement
            reason = "Popular with shoppers"
            if complement:
                reason = "Frequently bought with your basket"
            elif affinity:
                reason = f"Matches your {product.sport.lower()} history"
            ranked.append((-score, sku, Pick(product, reason)))
        return [pick for _, _, pick in sorted(ranked)[:max(0, k)]]


def benchmark(seeds: tuple[int, ...] = (42, 43, 44), k: int = 5) -> dict:
    """Evaluate the first held-out basket per profile against the same candidate set."""
    runs = []
    for seed in seeds:
        catalog, baskets, cutoff = synthetic_world(seed)
        recommender = Recommender(catalog, [basket for basket in baskets if basket.day < cutoff])
        queries = {}
        for basket in baskets:
            if basket.day >= cutoff:
                queries.setdefault(basket.shopper, basket)

        run = {"seed": seed, "train_end_exclusive": cutoff.isoformat(), "queries": len(queries)}
        for label, personalized in (("popularity", False), ("personalized", True)):
            ranks = []
            for shopper, basket in queries.items():
                picks = recommender.recommend(shopper, basket.day, k=k, personalized=personalized)
                rank = next((i for i, pick in enumerate(picks, 1) if pick.product.id in basket.items), 0)
                ranks.append(rank)
            run[label] = {
                "hit_rate": mean(rank != 0 for rank in ranks),
                "mrr": mean(1 / rank if rank else 0.0 for rank in ranks),
            }
        runs.append(run)

    averages = {
        label: {metric: mean(run[label][metric] for run in runs) for metric in ("hit_rate", "mrr")}
        for label in ("popularity", "personalized")
    }
    return {"k": k, "runs": runs, "mean": averages}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the synthetic chronological holdout.")
    parser.add_argument("--seeds", nargs="+", type=int, default=[42, 43, 44])
    args = parser.parse_args()
    print(json.dumps(benchmark(tuple(args.seeds)), indent=2))
