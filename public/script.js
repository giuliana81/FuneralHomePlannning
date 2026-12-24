/* Ever Guide Version 1: everything here runs client-side, without a server. */
(() => {
  "use strict";
  const $ = (s) => document.querySelector(s),
    $$ = (s) => [...document.querySelectorAll(s)];
  const prefix = "everguide-v1:";
  const get = (k) => {
    try {
      return localStorage.getItem(prefix + k);
    } catch (e) {
      return null;
    }
  };
  const set = (k, v) => {
    try {
      localStorage.setItem(prefix + k, v);
    } catch (e) {
      /* private browsing may disable storage */
    }
  };
  const remove = (k) => {
    try {
      localStorage.removeItem(prefix + k);
    } catch (e) {}
  };
  const money = (n) =>
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
    }).format(n);
  const menu = $(".menu-toggle");
  const primaryNav = $("#primary-nav");
  const footerInfo = $(".site-footer .footer-grid");
  if (footerInfo) {
    const group = footerInfo.querySelector("div:last-child");
    if (group)
      [
        ["find.html", "Find funeral homes"],
        ["next.html", "What to do after a death"],
        ["arrange.html", "Build a funeral plan"],
        ["creators.html", "Meet the creators"],
        ["account.html", "Saved plans"],
      ].forEach(([href, label]) => {
        const a = document.createElement("a");
        a.href = href;
        a.textContent = label;
        group.appendChild(a);
      });
  }
  if (menu) {
    menu.addEventListener("click", () => {
      const open = menu.getAttribute("aria-expanded") !== "true";
      menu.setAttribute("aria-expanded", String(open));
      $("#primary-nav").classList.toggle("is-open", open);
    });
  }
  const resourceSearch = $("#resource-search");
  if (resourceSearch) {
    const cards = $$(".resource-card");
    const filter = () => {
      const q = resourceSearch.value.toLowerCase().trim();
      let shown = 0;
      cards.forEach((c) => {
        const match = c.textContent.toLowerCase().includes(q);
        c.hidden = !match;
        if (match) shown++;
      });
      $("#search-count").textContent =
        shown + " of " + cards.length + " resources shown";
    };
    resourceSearch.addEventListener("input", filter);
    filter();
  }
  const glossary = $("#glossary-search");
  if (glossary) {
    glossary.addEventListener("input", () => {
      $$(".term-card").forEach(
        (c) =>
          (c.hidden = !c.textContent
            .toLowerCase()
            .includes(glossary.value.toLowerCase().trim())),
      );
    });
  }
  $$("[data-guide]").forEach((input) => {
    const key = "guide:" + input.dataset.guide + ":" + input.dataset.index;
    input.checked = get(key) === "1";
    input.addEventListener("change", () => set(key, input.checked ? "1" : "0"));
  });
  $$("[data-clear-guide]").forEach((b) =>
    b.addEventListener("click", () => {
      if (!confirm("Clear the selections for this guide?")) return;
      $$('[data-guide="' + b.dataset.clearGuide + '"]').forEach((input) => {
        input.checked = false;
        remove("guide:" + input.dataset.guide + ":" + input.dataset.index);
      });
    }),
  );
  const plan = $$("[data-plan]");
  if (plan.length) {
    const update = () => {
      const count = plan.filter((p) => p.checked).length;
      $("#plan-progress").textContent =
        count + " of " + plan.length + " tasks completed";
      $("#progress-fill").style.width = (count / plan.length) * 100 + "%";
    };
    plan.forEach((input) => {
      input.checked = get("plan:" + input.dataset.plan) === "1";
      input.addEventListener("change", () => {
        set("plan:" + input.dataset.plan, input.checked ? "1" : "0");
        update();
      });
    });
    update();
    $("#reset-plan").addEventListener("click", () => {
      if (!confirm("Clear all your checklist selections?")) return;
      plan.forEach((i) => {
        i.checked = false;
        remove("plan:" + i.dataset.plan);
      });
      update();
    });
    $("#print-plan").addEventListener("click", () => window.print());
  }
  const costs = $$("[data-cost]");
  if (costs.length) {
    const limit = $("#budget-limit");
    const all = [...costs, limit];
    const safe = (v) => Math.min(10000000, Math.max(0, Number(v) || 0));
    const update = () => {
      const total = costs.reduce((sum, i) => sum + safe(i.value), 0);
      const cap = safe(limit.value);
      $("#budget-total").textContent = money(total);
      $("#budget-difference").textContent =
        cap === 0
          ? "Enter a budget to see your remaining amount."
          : total <= cap
            ? money(cap - total) + " remaining in your budget."
            : money(total - cap) + " above your budget.";
    };
    all.forEach((i) => {
      const key = i.dataset.cost || "limit";
      i.value = get("cost:" + key) ?? "0";
      i.addEventListener("input", () => {
        set("cost:" + key, i.value);
        update();
      });
    });
    update();
    $("#reset-budget").addEventListener("click", () => {
      if (!confirm("Clear all your budget amounts?")) return;
      all.forEach((i) => {
        i.value = "0";
        remove("cost:" + (i.dataset.cost || "limit"));
      });
      update();
    });
    $("#print-budget").addEventListener("click", () => window.print());
  }
})();
