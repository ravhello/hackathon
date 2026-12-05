"""Explore stock-aware recommendations with a fictional sports catalog."""

from datetime import timedelta
from html import escape

import streamlit as st

from yournextpurchase import Product, Recommender, profiles, synthetic_world


AWARD = (
    "https://www.linkedin.com/posts/"
    "eleven-strategy_hackathon-dsba-datascience-activity-7297184662018252801-eHD1"
)
CARTS = "ynp_carts"

STYLE = """
<style>
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { max-width: 1160px; padding-top: 2rem; }
.ynp-hero {
    display: grid; grid-template-columns: minmax(0, 1fr) 220px; gap: 1.5rem;
    align-items: end; padding: 1.65rem 2rem; border-radius: 14px;
    background: linear-gradient(110deg, #133a2c, #204f3c); color: #f7fbf5;
}
.ynp-hero h1 {
    margin: 0; padding: 0; color: #f7fbf5; font-family: Georgia, serif;
    font-size: clamp(2.4rem, 5.1vw, 4.65rem); font-weight: 500;
    line-height: 1.04; letter-spacing: -.055em;
}
.ynp-hero p { margin: .65rem 0 0; color: #e0eee4; font-size: 1.03rem; }
.ynp-hero .ynp-kicker {
    margin: 0 0 .45rem; color: #b7d7c3; font-size: .73rem;
    font-weight: 700; letter-spacing: .095em; text-transform: uppercase;
}
.ynp-award { border-left: 1px solid #6a9681; padding-left: 1rem; }
.ynp-award a { color: #f0f8e9; font-weight: 700; text-decoration: underline; }
.ynp-award p { margin-top: .2rem; color: #cce3d3; font-size: .83rem; }
.ynp-stock {
    padding: .55rem .8rem; border: 1px solid #d5e0d6; border-radius: 9px;
    background: #eaf2e9; color: #294d3a; font-size: .88rem; line-height: 1.4;
}
.ynp-stock strong { display: block; font-size: .99rem; }
.ynp-pick-name {
    margin: 0; padding: 0 0 .38rem;
    font-family: Georgia, serif; font-weight: 500; font-size: 1.44rem;
    line-height: 1.15; color: #183527;
}
.ynp-pick-meta {
    display: flex; justify-content: space-between; align-items: center;
    gap: .45rem; margin-bottom: .65rem;
}
.ynp-sport {
    display: inline-block; padding: .17rem .42rem; border-radius: 4px;
    background: #eaf2e9; color: #244934; font-size: .72rem;
    font-weight: 700; letter-spacing: .045em; text-transform: uppercase;
}
.ynp-price { color: #214434; font-size: .92rem; font-weight: 740; }
.ynp-reason { min-height: 2.4rem; margin: 0; color: #405348; font-size: .88rem; }
.ynp-cart-header { font-weight: 700; }
[data-testid="stVerticalBlockBorderWrapper"] { border-color: #d7e3d8; }
@media (max-width: 620px) {
    .ynp-hero { grid-template-columns: 1fr; gap: 1rem; padding: 1.25rem 1rem; }
    .ynp-hero h1 { font-size: 2.52rem; }
    .ynp-award { padding-left: .7rem; }
    .ynp-reason { min-height: auto; }
}
</style>
"""


def update_cart(shopper, product_id=None, operation="add"):
    carts = st.session_state[CARTS]
    cart = carts.get(shopper, ())
    if operation == "clear":
        carts[shopper] = ()
    elif operation == "remove":
        carts[shopper] = tuple(item for item in cart if item != product_id)
    elif product_id not in cart:
        carts[shopper] = (*cart, product_id)


def product_card(product: Product, reason: str, shopper):
    with st.container(border=True):
        st.markdown(
            '<div class="ynp-pick-meta"><span class="ynp-sport">'
            + escape(product.sport)
            + '</span><span class="ynp-price">€'
            + f"{product.price:.2f}"
            + '</span></div><h3 class="ynp-pick-name">'
            + escape(product.name)
            + '</h3><p class="ynp-reason">'
            + escape(reason)
            + "</p>",
            unsafe_allow_html=True,
        )
        st.button(
            f"Add {product.name}",
            key=f"ynp_add_{product.id}",
            on_click=update_cart,
            args=(shopper, product.id),
            use_container_width=True,
        )


def show_basket(cart, catalog, shopper):
    heading, actions = st.columns([3, 1])
    with heading:
        st.subheader(f"Basket ({len(cart)})")
    with actions:
        if cart:
            st.button("Clear basket", on_click=update_cart, args=(shopper, None, "clear"))
    if not cart:
        st.caption("Your basket is empty. Add a recommendation to see what the model suggests next.")
        return
    with st.container(border=True):
        for product_id in cart:
            product = catalog[product_id]
            name, price, removal = st.columns([3, 1, 2], vertical_alignment="center")
            name.write(product.name)
            price.write(f"€{product.price:.2f}")
            removal.button(
                f"Remove {product.name}",
                key=f"ynp_remove_{product_id}",
                on_click=update_cart,
                args=(shopper, product_id, "remove"),
            )
        total = sum(catalog[product_id].price for product_id in cart)
        st.markdown(f"**Total · €{total:.2f}**")


def main():
    st.set_page_config(page_title="YourNextPurchase", layout="wide")
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown(
        f"""
        <section class="ynp-hero">
          <div>
            <p class="ynp-kicker">Synthetic sports retail demo</p>
            <h1>YourNextPurchase</h1>
            <p>Discover gear based on past purchases, today's stock and what's already in the basket.</p>
          </div>
          <div class="ynp-award">
            <a href="{AWARD}">2025 DSBA Hackathon</a>
            <p>One of two winning teams · Eleven Strategy</p>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    catalog, baskets, cutoff = synthetic_world()
    training = [basket for basket in baskets if basket.day < cutoff]
    model = Recommender(catalog, training)
    new_shopper = "New shopper"
    shoppers = [new_shopper, *profiles(training)]
    default_shopper = shoppers.index("Running 01") if "Running 01" in shoppers else 0
    profile, date_filter, inventory = st.columns([1.2, 1, .9], vertical_alignment="bottom")
    with profile:
        selected_profile = st.selectbox(
            "Shopper profile",
            shoppers,
            index=default_shopper,
            key="ynp_shopper",
        )
    shopper = None if selected_profile == new_shopper else selected_profile
    with date_filter:
        selected_day = st.date_input(
            "Stock date",
            value=cutoff,
            min_value=cutoff,
            max_value=cutoff + timedelta(days=6),
            format="YYYY-MM-DD",
            key="ynp_stock_date",
        )
    available = {product_id for product_id in catalog if model.available(product_id, selected_day)}
    with inventory:
        st.markdown(
            f'<div class="ynp-stock"><strong>{len(available)} of {len(catalog)} products in stock</strong>'
            "Availability changes with the selected date.</div>",
            unsafe_allow_html=True,
        )

    carts = st.session_state.setdefault(CARTS, {})
    previous_cart = carts.get(shopper, ())
    cart = tuple(product_id for product_id in previous_cart if product_id in available)
    carts[shopper] = cart
    removed = len(previous_cart) - len(cart)
    if removed:
        item_label = "item" if removed == 1 else "items"
        st.warning(f"Removed {removed} out-of-stock {item_label} from your basket for this date.")

    st.subheader("Top picks")
    if shopper is None:
        st.caption("New shopper · Popular in-stock products fill in until the basket gives the model a signal.")
    else:
        count = len(model.history(shopper))
        st.caption(f"{shopper} · Using {count} past baskets from the synthetic training data.")
    picks = model.recommend(shopper, selected_day, basket=cart, k=3)
    if picks:
        for column, pick in zip(st.columns(3), picks):
            with column:
                product_card(pick.product, pick.reason, shopper)
    else:
        st.info("There are no more in-stock recommendations for this basket. Try another date or clear the basket.")

    show_basket(cart, catalog, shopper)


if __name__ == "__main__":
    main()
