# YourNextPurchase

An inventory-aware recommendation system for a sporting goods shop. It uses purchase history to rank products, suggests frequently co-purchased items when the basket changes, and filters out unavailable products before displaying results.

**2025 DSBA Data Science Hackathon winner.** YourNextPurchase was built by one of two winning teams at the February 2025 hackathon organized by Eleven Strategy for the joint ESSEC Business School and CentraleSupélec program. [Organizer announcement](https://www.linkedin.com/posts/eleven-strategy_hackathon-dsba-datascience-activity-7297184662018252801-eHD1)

[![YourNextPurchase storefront replay showing popularity, purchase history, basket suggestions and stock changes](docs/media/recommendation-replay.gif)](https://insightfully.it/en/projects/#yournextpurchase)

[Try the interactive showcase on Insightfully](https://insightfully.it/en/projects/#yournextpurchase) · [Watch the MP4](docs/media/recommendation-replay.mp4)

The animation captures the same storefront component as the interactive showcase. It follows four scenarios exported from the Python ranking engine. Popular items greet a new shopper. Running history puts road shoes first. Adding the shoes makes socks the top suggestion. When the socks go out of stock, a reflective vest takes their place.

## Run the demo

Python 3.12 is the tested runtime. From the repository directory, optionally create and activate a virtual environment, then run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

1. Try **New shopper** to see the in-stock popularity fallback.
2. Select **Running 01** on **22 February 2025**. Add **Pace Road Shoes** to the basket. **Tempo Socks** moves to the top because the two products frequently appear together in the training baskets.
3. Switch to **28 February 2025**. The socks are out of stock on that date and leave the recommendations.

The local app uses 36 generated products and 120 fictional shopper profiles. It runs without a login, external dataset, or pretrained checkpoint.

## Ranking and evaluation

```mermaid
flowchart LR
    A[Past purchases] --> B[Item popularity and shopper history]
    A --> C[Basket co-purchases]
    D[Selected day and basket] --> E[Eligibility filter]
    B --> F[Score and sort]
    C --> F
    E --> F
    F --> G[Top picks with reasons]
```

Every strategy starts with the same inventory-eligible products and excludes items already in the basket. The personalized score combines normalized popularity, sport affinity, repeat purchases, and the strongest conditional co-purchase frequency from the selected basket. With no history and an empty basket, it falls back to popularity. Ties are resolved by product ID.

### Chronological holdout on synthetic data

For each of three seeds, the evaluator builds its statistics from baskets before 22 February 2025. It predicts the first later basket for each shopper, giving **360 queries** in total. Both rankers see the same inventory on that day and start with an empty basket. Hit rate counts queries with at least one purchased item in the first five results. MRR averages the reciprocal rank of the first matching item, with zero for misses.

| Ranker | Hit rate @ 5 | MRR @ 5 |
| :--- | ---: | ---: |
| In-stock popularity | 28.3% | 0.134 |
| In-stock personalized ranking | 83.6% | 0.511 |

![Benchmark chart comparing popularity and purchase-history ranking over three synthetic seeds](docs/media/benchmark.svg)

The synthetic generator gives each shopper recurring sport preferences. These numbers verify behavior on that simulation. The benchmark measures next-basket retrieval with an empty basket. Basket recommendations and changes in availability are covered by behavior tests.

```bash
python yournextpurchase.py --seeds 42 43 44
python -m unittest discover -s tests -v
```

[Per-seed benchmark output](docs/benchmark.json)

## Original hackathon prototype

The team’s first Streamlit marketplace combined hybrid LightFM ranking, popularity fallback, stock checks and basket co-purchase suggestions. The project also explored PCA with nearest neighbors, online tree ensembles with River, and field-aware models with PyTorch and Vowpal Wabbit.

| Source | Contents |
| :--- | :--- |
| [streamlit/](streamlit/) | Original marketplace and the LightFM implementation |
| [preprocessing/](preprocessing/) | Historical data cleaning and feature engineering notebooks |
| [non time based models/](non%20time%20based%20models/) | LightFM, River and nearest-neighbor experiments |
| [time based models/](time%20based%20models/) | Trending products and temporal model experiments |
| [yournextpurchase.py](yournextpurchase.py) and [app.py](app.py) | Runnable synthetic showcase and evaluator |

The legacy source is retained for reference. Its original data and fitted model binaries are excluded from the current checkout because redistribution terms are undocumented. The new benchmark evaluates the lightweight showcase ranker. It does not report results for the original experiments.

## Replay source and media

The storefront is in [docs/showcase](docs/showcase/). To run it independently, start a local server with `python -m http.server 8751 --bind 127.0.0.1` from the repository directory and open [the local replay](http://127.0.0.1:8751/docs/showcase/).

```bash
python tools/export_showcase.py          # Refresh the four scenarios from the recommender
python tools/export_showcase.py --check  # Check that the committed scenarios match
```

To capture new GIF and MP4 files, install the optional media dependencies and FFmpeg. Use Node.js to install the local capture utility and start the capture server:

```bash
python -m pip install -r requirements-media.txt
npm install --no-save --package-lock=false --ignore-scripts html-to-image@1.11.13
python tools/serve_showcase.py showcase-frames.json
```

Open [the capture page](http://127.0.0.1:8752/tools/capture_showcase.html) and select **Capture four frames**. Then run `python tools/render_media.py --frames showcase-frames.json`. To regenerate the benchmark chart and report alone, omit the `--frames` argument.

The synthetic catalog uses illustrative product photography generated for this demo. The local storefront uses [Manrope under the SIL Open Font License](docs/showcase/OFL-Manrope.txt).
