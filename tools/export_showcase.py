"""Export the recommendation replay used by the static portfolio showcase."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "showcase" / "scenarios.json"
sys.path.insert(0, str(ROOT))

from yournextpurchase import Recommender, synthetic_world


def build_showcase():
    catalog, baskets, cutoff = synthetic_world()
    model = Recommender(catalog, [basket for basket in baskets if basket.day < cutoff])
    ids_by_name = {product.name: product.id for product in catalog.values()}
    shoes = ids_by_name["Pace Road Shoes"]
    socks = ids_by_name["Tempo Socks"]
    replay = (
        (None, cutoff, ()),
        ("Running 01", cutoff, ()),
        ("Running 01", cutoff, (shoes,)),
        ("Running 01", cutoff + timedelta(days=6), (shoes,)),
    )
    stages = []
    for profile, day, cart in replay:
        available = {sku for sku in catalog if model.available(sku, day)}
        previous_picks = stages[-1]["picks"] if stages else ()
        picks = [
            {"id": pick.product.id, "reason": pick.reason}
            for pick in model.recommend(profile, day, basket=cart, k=3)
        ]
        if len(picks) != 3 or any(sku not in available for sku in cart):
            raise ValueError(f"Replay requires three picks and an in-stock basket on {day}")
        if any(pick["id"] not in available or pick["id"] in cart for pick in picks):
            raise ValueError(f"Replay contains an ineligible recommendation on {day}")
        stages.append({
            "day": day.isoformat(),
            "profile": profile,
            "cart": list(cart),
            "missing": [pick["id"] for pick in previous_picks if pick["id"] not in available],
            "picks": picks,
            "in_stock_count": len(available),
        })

    anonymous, personalized, with_cart, stock_change = stages
    if anonymous["picks"][0]["id"] == shoes or personalized["picks"][0]["id"] != shoes:
        raise ValueError("The profile must move Pace Road Shoes to the top")
    if with_cart["picks"][0] != {"id": socks, "reason": "Frequently bought with your basket"}:
        raise ValueError("The basket must move Tempo Socks to the top as a co-purchase")
    if stock_change["missing"] != [socks]:
        raise ValueError("The stock change must remove Tempo Socks from the displayed picks")
    return {
        "products": {sku: asdict(product) for sku, product in catalog.items()},
        "stages": stages,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the checked-in JSON")
    args = parser.parse_args()
    data = (json.dumps(build_showcase(), indent=2) + "\n").encode("utf-8")
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != data:
            parser.exit(1, "Showcase scenarios are stale. Run python tools/export_showcase.py.\n")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(data)
    print(OUTPUT.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
