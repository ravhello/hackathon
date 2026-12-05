(() => {
  "use strict";

  const labels = {
    it: {
      name: "YourNextPurchase", context: "Negozio sportivo · demo guidata", play: "Guarda il replay",
      pause: "Metti in pausa", ranking: "Consigliati per te", profile: "Profilo", guest: "Nuovo cliente",
      runner: "Profilo corsa", inventory: "Disponibilità", available: "articoli in stock",
      basket: "Carrello", empty: "Il carrello è vuoto", add: "Aggiungi al carrello",
      nextDate: "Passa al 28 febbraio", close: "Ricomincia", missing: "Esaurito",
      inStock: "Disponibile", error: "Il replay non è disponibile. Puoi provare l’app dalla repo.",
      steps: ["Popolarità", "Storico acquisti", "Carrello", "Cambio scorte"],
      notes: [
        "Senza uno storico, il sistema ordina gli articoli disponibili per popolarità.",
        "Lo storico di corsa porta in cima le scarpe da strada, davanti ai prodotti più popolari.",
        "Con le scarpe nel carrello, i calzini salgono al primo posto. I due articoli compaiono spesso insieme negli acquisti.",
        "I calzini sono esauriti. Il sistema li esclude e propone il gilet, ancora disponibile.",
      ],
      reasons: ["Tra i più acquistati", "Coerente con lo storico di corsa", "Acquistato spesso con le scarpe"],
      products: {
        P01: "Scarpe da corsa su strada", P02: "Calzini da corsa", P03: "Cintura porta borraccia",
        P04: "Gilet riflettente", P05: "Scarpe da trail", P19: "Tappetino fitness",
        P25: "Occhialini da nuoto", P32: "Palline da allenamento",
      },
      sports: { Running: "Corsa", Fitness: "Fitness", Swimming: "Nuoto", Tennis: "Tennis" },
    },
    en: {
      name: "YourNextPurchase", context: "Sports shop · guided demo", play: "Play the replay",
      pause: "Pause replay", ranking: "Recommended for you", profile: "Shopper", guest: "New shopper",
      runner: "Running profile", inventory: "Availability", available: "products in stock",
      basket: "Basket", empty: "Your basket is empty", add: "Add to basket",
      nextDate: "Switch to February 28", close: "Start again", missing: "Out of stock",
      inStock: "In stock", error: "The replay is unavailable. You can try the app from the repository.",
      steps: ["Popularity", "Purchase history", "Basket", "Stock changes"],
      notes: [
        "With no purchase history, the system ranks in-stock products by popularity.",
        "The shopper’s running history moves road-running shoes to the top of the list.",
        "With the shoes in the basket, socks move to first place. Shoppers often buy the two products together.",
        "The socks are out of stock. The system leaves them out and recommends a reflective vest that is available.",
      ],
      reasons: ["Popular with shoppers", "Matches your running history", "Often bought with the shoes"],
      products: {},
      sports: {},
    },
    fr: {
      name: "YourNextPurchase", context: "Boutique de sport · démo guidée", play: "Lancer la démo",
      pause: "Mettre en pause", ranking: "Recommandés pour vous", profile: "Profil", guest: "Nouveau client",
      runner: "Profil course à pied", inventory: "Disponibilité", available: "articles en stock",
      basket: "Panier", empty: "Votre panier est vide", add: "Ajouter au panier",
      nextDate: "Passer au 28 février", close: "Recommencer", missing: "Rupture de stock",
      inStock: "En stock", error: "La démo est indisponible. Vous pouvez essayer l’application depuis le dépôt.",
      steps: ["Popularité", "Historique d’achat", "Panier", "Évolution du stock"],
      notes: [
        "Sans historique d’achat, le système classe les articles en stock par popularité.",
        "L’historique de course à pied place les chaussures de route en tête du classement.",
        "Avec les chaussures dans le panier, les chaussettes prennent la première place. Ces deux articles sont souvent achetés ensemble.",
        "Les chaussettes sont en rupture de stock. Le système les écarte et propose un gilet réfléchissant disponible.",
      ],
      reasons: ["Parmi les plus achetés", "Adapté à votre historique de course", "Souvent acheté avec les chaussures"],
      products: {
        P01: "Chaussures de course sur route", P02: "Chaussettes de course", P03: "Ceinture porte-gourde",
        P04: "Gilet réfléchissant", P05: "Chaussures de trail", P19: "Tapis de fitness",
        P25: "Lunettes de natation", P32: "Balles d’entraînement",
      },
      sports: { Running: "Course", Fitness: "Fitness", Swimming: "Natation", Tennis: "Tennis" },
    },
  };

  const cells = {P01: [0, 0], P02: [1, 0], P03: [2, 0], P04: [0, 1], P05: [1, 1], P19: [2, 1], P32: [0, 2], P25: [1, 2]};
  const escape = value => String(value).replace(/[&<>"']/g, character =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character])
  );

  function mountDemo(mount, demo) {
    const locale = document.documentElement.lang.slice(0, 2);
    const copy = labels[locale] || labels.en;
    const currency = new Intl.NumberFormat(locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
    const dates = new Intl.DateTimeFormat(locale, { month: "short", day: "numeric", timeZone: "UTC" });
    const { stages, products } = demo;
    const name = product => escape(copy.products[product.id] || product.name);
    const money = product => escape(currency.format(product.price));
    mount.innerHTML = [
      '<div class="ynp-shell">',
      '<header class="ynp-bar"><div class="ynp-wordmark">',
      '<span class="ynp-shop-icon" aria-hidden="true"></span><div><strong>' + copy.name + '</strong><span>' + copy.context + '</span></div></div>',
      '<button class="ynp-play" type="button" aria-pressed="false"></button></header>',
      '<ol class="ynp-steps">',
      ...copy.steps.map((label, index) => '<li><button type="button" data-ynp-step="' + index + '"><span aria-hidden="true">' + (index + 1) + '</span>' + label + '</button></li>'),
      '</ol>',
      '<div class="ynp-content"></div>',
      '<span class="ynp-sr" role="status"></span>',
      '</div>',
    ].join("");

    const panel = mount.querySelector(".ynp-content");
    const steps = [...mount.querySelectorAll("[data-ynp-step]")];
    const play = mount.querySelector(".ynp-play");
    const status = mount.querySelector("[role=status]");
    let active = 0;
    let timer = null;

    function image(product, extra = "") {
      const [x, y] = cells[product.id] || [2, 2];
      return '<div class="ynp-photo ' + extra + '" aria-hidden="true"><div class="ynp-sprite ynp-cell-' + x + '-' + y + '"></div></div>';
    }

    function reason(pick) {
      if (pick.reason.startsWith("Frequently")) return copy.reasons[2];
      if (pick.reason.startsWith("Matches")) return copy.reasons[1];
      return copy.reasons[0];
    }

    function render(index, announce = false) {
      active = index;
      const stage = stages[index];
      const firstProduct = products[stage.picks[0].id];
      const eligible = stage.in_stock_count + " / " + Object.keys(products).length;
      const profile = stage.profile ? copy.runner : copy.guest;
      const date = dates.format(new Date(stage.day + "T00:00:00Z"));

      for (const [stepIndex, button] of steps.entries()) {
        if (stepIndex === index) button.setAttribute("aria-current", "step");
        else button.removeAttribute("aria-current");
      }

      const cards = stage.picks.map((pick, rank) => {
        const product = products[pick.id];
        const control = index === 1 && rank === 0
          ? '<button type="button" class="ynp-add" data-ynp-next>' + copy.add + '</button>'
          : '';
        return [
          '<li class="ynp-card"><div class="ynp-card-visual">',
          image(product),
          '<span class="ynp-rank"><span class="ynp-sr">#</span>' + (rank + 1) + '</span>',
          '</div><div class="ynp-card-body"><div class="ynp-card-meta"><span>',
          escape(copy.sports[product.sport] || product.sport), '</span><strong>', money(product), '</strong></div>',
          '<strong class="ynp-product">', name(product), '</strong>',
          '<div class="ynp-reason">', reason(pick), '</div>',
          '<span class="ynp-available">', copy.inStock, '</span>', control, '</div></li>',
        ].join("");
      }).join("");

      const basketBody = stage.cart.length ? stage.cart.map(id => {
        const product = products[id];
        return '<div class="ynp-item">' + image(product, "ynp-thumb") + '<span>' + name(product) + '</span><strong>' + money(product) + '</strong></div>';
      }).join("") : '<p class="ynp-empty">' + copy.empty + '</p>';
      const missing = stage.missing.map(id => '<div class="ynp-stock-alert"><strong>' + copy.missing + '</strong><span>' + name(products[id]) + '</span></div>').join("");
      const secondary = index === 2 ? copy.nextDate : index === 3 ? copy.close : "";
      panel.innerHTML = [
        '<div class="ynp-layout"><section class="ynp-list"><div class="ynp-list-head"><h3>', copy.ranking, '</h3></div>',
        '<ol class="ynp-cards">', cards, '</ol></section>',
        '<aside class="ynp-context"><dl class="ynp-details">',
        '<div><dt>', copy.profile, '</dt><dd>', profile, '</dd></div>',
        '<div><dt>', copy.inventory, '</dt><dd><time datetime="', escape(stage.day), '">', escape(date), '</time></dd></div>',
        '</dl><div class="ynp-inventory"><span aria-hidden="true"></span>', eligible, ' ', copy.available, '</div>',
        '<div class="ynp-basket"><div class="ynp-basket-head"><h3>', copy.basket, '</h3><span>', stage.cart.length, '</span></div>',
        basketBody, '</div>', missing,
        secondary ? '<button type="button" class="ynp-next" data-ynp-next>' + secondary + '</button>' : '',
        '</aside></div>',
        '<div class="ynp-update"><span class="ynp-update-mark" aria-hidden="true">→</span><p><strong>', copy.steps[index], '</strong> ', copy.notes[index], '</p></div>',
      ].join("");

      if (announce) status.textContent = copy.steps[index] + ". " + copy.notes[index] + " " + (copy.products[firstProduct.id] || firstProduct.name) + ".";
    }

    function updatePlay() {
      const playing = timer !== null;
      play.setAttribute("aria-pressed", String(playing));
      play.innerHTML = '<span class="ynp-play-glyph" aria-hidden="true"></span>' + (playing ? copy.pause : copy.play);
    }

    function pause() {
      clearTimeout(timer);
      timer = null;
      updatePlay();
    }

    function advance() {
      timer = setTimeout(() => {
        if (active === stages.length - 1) {
          pause();
          return;
        }
        render(active + 1);
        advance();
      }, active === 0 ? 2300 : 3200);
    }

    play.addEventListener("click", () => {
      if (timer !== null) {
        pause();
        return;
      }
      if (active === stages.length - 1) render(0);
      advance();
      updatePlay();
    });

    steps.forEach((button, index) => {
      button.addEventListener("click", () => {
        pause();
        render(index, true);
      });
    });

    panel.addEventListener("click", event => {
      if (!event.target.closest("[data-ynp-next]")) return;
      pause();
      const next = (active + 1) % stages.length;
      render(next, true);
      steps[next].focus({ preventScroll: true });
    });

    render(0);
    updatePlay();
  }

  for (const mount of document.querySelectorAll("[data-ynp-demo][data-ynp-src]")) {
    fetch(mount.dataset.ynpSrc)
      .then(response => {
        if (!response.ok) throw new Error("Missing recommendation scenarios");
        return response.json();
      })
      .then(demo => mountDemo(mount, demo))
      .catch(() => {
        if (mount.textContent.trim()) return;
        const locale = document.documentElement.lang.slice(0, 2);
        mount.textContent = (labels[locale] || labels.en).error;
      });
  }
})();