/* Additional Version 1.1 experiences. No account or server data is collected. */
(() => {
  // Tagged HTML keeps multi-line templates formatted and easy to edit.
  const html = (parts, ...values) =>
    parts.reduce(
      (result, part, index) => result + part + (values[index] ?? ""),
      "",
    );
  const page = document.body.dataset.page;
  const nav = [
    ["index.html", "Home"],
    ["resources.html", "Learn"],
    ["next.html", "What’s next?"],
    ["find.html", "Find homes"],
    ["arrange.html", "Build a plan"],
    ["planner.html", "Checklist"],
    ["budget.html", "Budget"],
    ["creators.html", "Creators"],
    ["account.html", "Saved"],
  ];
  const sections = {
    arrange: html`<div class="page-heading">
        <span class="eyebrow">YOUR PERSONALIZED FAREWELL</span>
        <h1>Plan a meaningful goodbye.</h1>
        <p class="lead">
          Like planning a gathering, choose the details that feel right.
          Everything is optional, and you can change your mind.
        </p>
      </div>
      <div class="notice">
        Version 1.1 preview: choices are examples, not a funeral home’s real
        inventory, prices, or confirmed availability. Your draft stays in this
        browser.
      </div>
      <form id="arrangement-form">
        <div class="choice-grid">
          <section class="choice-panel">
            <span class="eyebrow">01 / THE BASICS</span>
            <h2>Who are you planning for?</h2>
            <label
              >Planning for<select name="planningFor">
                <option value="">Choose one</option>
                <option>My loved one</option>
                <option>Myself (preplanning)</option>
                <option>Someone else</option>
              </select></label
            ><label
              >Preferred name for this plan<input
                name="planName"
                maxlength="80"
                placeholder="e.g., Mom’s celebration of life" /></label
            ><label
              >Contact name (optional)<input
                name="contactName"
                maxlength="80"
                autocomplete="name"
            /></label>
            <p class="small">
              Please don’t enter medical, identification, or financial account
              numbers.
            </p>
          </section>
          <section class="choice-panel">
            <span class="eyebrow">02 / THE SERVICE</span>
            <h2>Choose the gathering</h2>
            <label
              >Service style<select name="service">
                <option value="">Undecided</option>
                <option>Traditional funeral</option>
                <option>Memorial service</option>
                <option>Celebration of life</option>
                <option>Graveside service</option>
                <option>Direct cremation</option>
                <option>Religious or cultural ceremony</option>
              </select></label
            ><label
              >Preferred venue<select name="venue">
                <option value="">Undecided</option>
                <option>Funeral home chapel</option>
                <option>Place of worship</option>
                <option>Graveside</option>
                <option>Outdoor or community venue</option>
                <option>Family home</option>
              </select></label
            >
          </section>
          <section class="choice-panel">
            <span class="eyebrow">03 / RESTING & REMEMBRANCE</span>
            <h2>Burial and memorial choices</h2>
            <label
              >Disposition<select name="disposition">
                <option value="">Undecided</option>
                <option>Traditional burial</option>
                <option>Cremation</option>
                <option>Green or natural burial</option>
                <option>Entombment</option>
                <option>Other / discuss with director</option>
              </select></label
            ><label
              >Casket preference<select name="casket">
                <option value="">Not chosen</option>
                <option>Wood casket</option>
                <option>Metal casket</option>
                <option>Eco-friendly casket</option>
                <option>Simple or rental casket</option>
                <option>Not applicable</option>
              </select></label
            ><label
              >Urn preference<select name="urn">
                <option value="">Not chosen</option>
                <option>Traditional urn</option>
                <option>Biodegradable urn</option>
                <option>Keepsake urn</option>
                <option>Not applicable</option>
              </select></label
            >
          </section>
          <section class="choice-panel">
            <span class="eyebrow">04 / YOUR TEAM</span>
            <h2>Who will help?</h2>
            <label
              >Funeral home (optional)<input
                name="home"
                maxlength="100"
                placeholder="Enter a funeral home name" /></label
            ><label
              >Preferred funeral director (optional)<input
                name="director"
                maxlength="100"
                placeholder="Enter a director’s name"
            /></label>
            <p class="small">
              No funeral homes or directors are connected to this prototype.
              Entering a name does not make a booking.
            </p>
            <a href="find.html">Explore the Metro Detroit search</a>
          </section>
          <section class="choice-panel wide">
            <span class="eyebrow">05 / THE PERSONAL TOUCHES</span>
            <h2>Make it theirs</h2>
            <div class="option-grid">
              ${[
                "Flowers",
                "Music or live performance",
                "Photo slideshow",
                "Printed programs",
                "Obituary",
                "Memory table",
                "Reception or repast",
                "Religious or cultural traditions",
                "Livestream",
                "Transportation",
                "Guestbook",
                "Personalized keepsakes",
              ]
                .map(
                  (x) =>
                    `<label class="option-pill"><input type="checkbox" name="extras" value="${x}"> ${x}</label>`,
                )
                .join("")}
            </div>
            <label
              >Other ideas or preferences<textarea
                name="notes"
                rows="4"
                maxlength="700"
                placeholder="Colors, favorite songs, meaningful details..."
              ></textarea>
            </label>
          </section>
        </div>
        <div class="actions">
          <button class="button" type="submit">Save this draft</button
          ><button
            class="button button-outline"
            type="button"
            id="print-arrangement"
          >
            Print summary</button
          ><button
            class="button button-outline"
            type="button"
            id="clear-arrangement"
          >
            Start over
          </button>
        </div>
        <p class="small" role="status" id="arrangement-status"></p>
      </form>`,
    find: html`<div class="page-heading">
        <span class="eyebrow">METRO DETROIT DIRECTORY</span>
        <h1>Find a funeral home.</h1>
        <p class="lead">
          Start with your ZIP code, then review local options and ask providers
          directly about the services that matter to you.
        </p>
      </div>
      <div class="notice">
        Search preview: selected preferences and ZIP code are sent to Google Maps when you update the map. These are search terms, not verified provider filters. Confirm services, pricing, accessibility, and availability directly with each funeral home.
      </div>
      <form id="home-search" class="choice-panel">
        <h2>Start your search</h2>
        <div class="option-grid">
          <label
            >Metro Detroit ZIP code<input
              id="directory-zip"
              inputmode="numeric"
              pattern="[0-9]{5}"
              maxlength="5"
              required
              placeholder="48226" /></label
          ><label
            >Service needed<select id="directory-service">
              <option value="">All services</option>
              <option>Burial</option>
              <option>Cremation</option>
              <option>Direct cremation</option>
              <option>Traditional funeral</option>
              <option>Direct burial</option>
              <option>Green burial</option>
              <option>Celebration of life</option>
              <option>Memorial service</option>
              <option>Religious funeral service</option>
            </select></label
          ><label
            >Religious or cultural needs<select id="directory-tradition">
              <option value="">Any tradition</option>
              <option>Christian</option>
              <option>Muslim</option>
              <option>Jewish</option>
              <option>Hindu</option>
              <option>Buddhist</option>
              <option>Nonreligious</option>
              <option>Other</option>
            </select></label>
          <label>Provider type<select id="directory-type">
            <option value="">Any provider</option>
            <option value="funeral home">Funeral home</option>
            <option value="cremation provider">Cremation provider</option>
            <option value="cemetery">Cemetery</option>
            <option value="memorial chapel">Memorial chapel</option>
            <option value="green burial cemetery">Green burial cemetery</option>
          </select></label>
          <label>Accessibility or language<select id="directory-access">
            <option value="">Any accommodation</option>
            <option value="wheelchair accessible">Wheelchair access</option>
            <option value="accessible parking">Accessible parking</option>
            <option value="hearing accessibility">Hearing accommodations</option>
            <option value="Spanish speaking">Spanish-speaking staff</option>
            <option value="Arabic speaking">Arabic-speaking staff</option>
            <option value="multilingual staff">Multilingual staff</option>
          </select></label>
          <label>Special arrangements<select id="directory-special">
            <option value="">Any arrangements</option>
            <option value="veteran funeral services">Veteran services</option>
            <option value="preplanning">Preplanning</option>
            <option value="out of state transportation">Out-of-state transportation</option>
            <option value="home funeral">Home funeral support</option>
            <option value="livestream memorial">Livestreaming</option>
            <option value="family owned funeral home">Family-owned provider</option>
          </select></label>
          <label>Cost considerations<select id="directory-cost">
            <option value="">Any pricing</option>
            <option value="affordable">Affordable options</option>
            <option value="payment plans">Payment plans</option>
            <option value="general price list">General Price List</option>
          </select></label>
          <label>Availability<select id="directory-availability">
            <option value="">Any availability</option>
            <option value="24 hour funeral service">24-hour assistance</option>
            <option value="weekend appointments">Weekend appointments</option>
          </select></label>
        </div>
        <p class="small">Leave any field blank if you prefer not to share that preference with Google Maps.</p>
        <button class="button" type="submit">Update map</button>
        <button class="button button-outline" type="reset">Clear filters</button>
      </form>
      <section class="section">
        <span class="eyebrow">COMPARE WITH CONFIDENCE</span>
        <h2>Questions to ask each provider</h2>
        <div class="choice-grid">
          <article class="choice-panel">
            <h3>Services</h3>
            <p>
              Do you offer the burial or cremation type we prefer? Can you
              accommodate our faith and cultural practices?
            </p>
          </article>
          <article class="choice-panel">
            <h3>Pricing</h3>
            <p>
              Can we receive your current itemized General Price List and an
              estimate for our choices?
            </p>
          </article>
          <article class="choice-panel">
            <h3>People & accessibility</h3>
            <p>
              Which funeral director would work with us? Is the venue
              accessible, and what dates are available?
            </p>
          </article>
          <article class="choice-panel">
            <h3>Make a shortlist</h3>
            <p>
              Keep track of places you want to contact. This device-only
              shortlist is not a reservation.
            </p>
            <label
              >Funeral home name<input
                id="saved-home-name"
                maxlength="100"
                placeholder="Name of funeral home" /></label
            ><button class="button" id="save-home" type="button">
              Save to my list
            </button>
            <p class="small" id="save-home-status" role="status"></p>
          </article>
        </div>
      </section>`,
    next: html`<div class="page-heading">
        <span class="eyebrow">A PLACE TO START</span>
        <h1>Where to Begin</h1>
        <p class="lead">
          When someone dies, the first steps depend on what happened and where
          they were. Choose the situation closest to yours.
        </p>
      </div>
      <div class="notice">
        <strong
          >If anyone may still be alive, is unresponsive, or there is immediate
          danger, call 911 now.</strong
        >
        These guides are educational starting points and cannot determine
        whether a death has occurred. Follow emergency personnel, hospice,
        hospital, and medical examiner instructions.
      </div>
      <div class="choice-grid" id="scenario-list">
        ${[
          ["hospice", "An expected death under hospice care"],
          ["hospital", "Death in a hospital or care facility"],
          ["unexpected", "An unexpected death at home"],
          ["violence", "A shooting, stabbing, accident, or suspected crime"],
          [
            "infant",
            "The unexpected death of an infant, including suspected SIDS",
          ],
          ["away", "A death away from home"],
        ]
          .map(
            ([id, label]) =>
              `<button class="scenario-button" data-scenario="${id}" type="button">${label}</button>`,
          )
          .join("")}
      </div>
      <div id="scenario-result" class="choice-panel" aria-live="polite">
        <h2>Choose a situation above</h2>
        <p>We’ll show a general sequence of next steps.</p>
      </div>
      <section class="section">
        <span class="eyebrow">FROM FIRST CALL TO FAREWELL</span>
        <h2>What generally happens next?</h2>
        <ol class="timeline-list">
          <li>
            Confirm the situation with the appropriate professional or emergency
            service.
          </li>
          <li>
            Ask who is responsible for the death certificate and any medical
            examiner review.
          </li>
          <li>
            Contact the funeral home or cremation provider when authorized.
          </li>
          <li>Discuss transport, disposition, religious needs, and timing.</li>
          <li>Review itemized pricing and make arrangements.</li>
          <li>Plan the service, burial or cremation, and gathering.</li>
          <li>
            Obtain certified records and handle later notifications and estate
            matters.
          </li>
        </ol>
        <a class="button" href="arrange.html"
          >Start designing the arrangements</a
        >
      </section>`,
    creators: html`<div class="page-heading">
        <span class="eyebrow">THE PEOPLE BEHIND HereAfter</span>
        <h1>Meet the creators.</h1>
        <p class="lead">
          Two perspectives, one shared purpose: make information and choices
          easier to navigate when families need them most.
        </p>
      </div>
      <div class="choice-grid">
        <article class="creator-card">
          <div class="creator-photo" role="img" aria-label="Creator portrait placeholder">Portrait coming soon</div>
          <span class="eyebrow">FOUNDER</span>
          <h2>Renee Hillman</h2>
          <p>
            Renee brings a funeral-industry perspective and mortuary science
            education to the vision for HereAfter. Her understanding of death
            care helps shape resources centered on what families need to know.
          </p>
        </article>
        <article class="creator-card">
          <div class="creator-photo" role="img" aria-label="Creator portrait placeholder">Portrait coming soon</div>
          <span class="eyebrow">CO-FOUNDER</span>
          <h2>Giuliana Gardner</h2>
          <p>
            Giuliana brings a technology and software-development perspective to
            HereAfter, helping turn complex funeral-planning decisions into
            approachable digital tools.
          </p>
        </article>
      </div>
      <section class="section narrow">
        <h2>Why we started</h2>
        <p>
          HereAfter grew from a shared conversation about how confusing funeral
          decisions can feel. Together, we imagined a place where families could
          learn, compare options, and plan thoughtfully without needing to know
          the language of the funeral industry beforehand.
        </p>
        <p>
          Our long-term vision includes a connected planning experience for
          funeral homes and families. This first version begins with education,
          practical tools, and room to explore.
        </p>
      </section>`,
    account: html`<div class="page-heading">
        <span class="eyebrow">YOUR SPACE</span>
        <h1>Saved plans & places.</h1>
        <p class="lead">Pick up where you left off on this device.</p>
      </div>
      <div class="notice">
        Version 1.1 does not have real login accounts. Saved drafts and shortlist
        entries stay in this browser only. They do not sync between devices or
        send information to HereAfter or funeral homes.
      </div>
      <div class="choice-grid">
        <article class="choice-panel">
          <h2>Your arrangement draft</h2>
          <div id="draft-preview">No saved draft yet.</div>
          <a class="button" href="arrange.html">Open arrangement builder</a>
        </article>
        <article class="choice-panel">
          <h2>Funeral home shortlist</h2>
          <ul id="saved-homes">
            <li>No saved funeral homes yet.</li>
          </ul>
          <a class="button button-outline" href="find.html"
            >Find funeral homes</a
          ><button class="button button-outline" id="clear-homes" type="button">
            Clear shortlist
          </button>
        </article>
      </div>
      <section class="section">
        <h2>Coming in a future version</h2>
        <p>
          Secure sign-in, cross-device saved plans, real funeral home profiles,
          verified director and product choices, and the in-person funeral home
          kiosk experience.
        </p>
      </section>`,
  };
  const current = {
    arrange: "arrange.html",
    find: "find.html",
    next: "next.html",
    creators: "creators.html",
    account: "account.html",
  }[page];
  document.body.innerHTML = html`<a class="skip-link" href="#main"
      >Skip to content</a
    >
    <header class="site-header">
      <div class="wrap header-inner">
        <a class="brand" href="index.html"
          ><span class="hereafter-brand-icon" aria-hidden="true"></span><span class="brand-text"
            >HereAfter<small>FUNERAL EDUCATION & PLANNING</small></span
          ></a
        ><button
          class="menu-toggle"
          id="addon-menu"
          type="button"
          aria-expanded="false"
          aria-controls="primary-nav"
        >
          ☰ <span class="sr-only">Toggle navigation</span>
        </button>
        <nav class="nav-links" id="primary-nav" aria-label="Main navigation">
          ${nav
            .map(
              ([url, label]) =>
                `<a href="${url}" ${url === current ? 'aria-current="page"' : ""}>${label}</a>`,
            )
            .join("")}
        </nav>
      </div>
    </header>
    <main id="main" class="wrap section">${sections[page] || ""}</main>
    <footer class="site-footer">
      <div class="wrap footer-grid">
        <div>
          <strong>HereAfter</strong>
          <p>Clarity for life's hardest decisions.</p>
          <p class="muted">Independent educational resource · Version 1.1</p>
        </div>
        <div>
          <strong>Explore</strong><a href="next.html">What to do next</a
          ><a href="find.html">Funeral home search</a
          ><a href="arrange.html">Build a funeral plan</a>
        </div>
        <div>
          <strong>Information</strong><a href="contact.html">Contact Us</a><a href="about.html">Our mission</a
          ><a href="creators.html">Meet the creators</a
          ><a href="privacy.html">Privacy & limitations</a>
        </div>
      </div>
      <div class="wrap footer-bottom">
        © 2026 HereAfter. Information is educational, not legal, financial,
        medical, or funeral-director advice. State and provider requirements
        differ.
      </div>
    </footer>`;
  if (page === "next") {
    document.querySelector(".page-heading h1").textContent = "Where to Begin";
    document.querySelector(".page-heading .lead").textContent =
      "A step-by-step guide to what happens after a loved one passes, from the first moments through funeral arrangements.";
  }
  if (page === "find") {
    document.querySelector(".notice").textContent =
      "Search preview: ZIP code and selected preferences are sent to Google Maps when you update the map. These are search terms, not verified provider filters. Confirm services, pricing, accessibility, and availability directly with each funeral home.";
  }
  document.getElementById("addon-menu").addEventListener("click", (e) => {
    const b = e.currentTarget;
    const open = b.getAttribute("aria-expanded") !== "true";
    b.setAttribute("aria-expanded", String(open));
    document.getElementById("primary-nav").classList.toggle("is-open", open);
  });
  const key = "everguide-v1:arrangement";
  const safeRead = (k, fallback) => {
    try {
      return JSON.parse(localStorage.getItem(k)) ?? fallback;
    } catch {
      return fallback;
    }
  };
  const safeWrite = (k, v) => {
    try {
      localStorage.setItem(k, JSON.stringify(v));
      return true;
    } catch {
      return false;
    }
  };
  const form = document.getElementById("arrangement-form");
  if (form) {
    const prior = safeRead(key, {});
    for (const el of form.elements) {
      if (!el.name) continue;
      if (el.type === "checkbox")
        el.checked = (prior.extras || []).includes(el.value);
      else if (typeof prior[el.name] === "string") el.value = prior[el.name];
    }
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(form).entries());
      data.extras = [...form.querySelectorAll('[name="extras"]:checked')].map(
        (e) => e.value,
      );
      document.getElementById("arrangement-status").textContent = safeWrite(
        key,
        data,
      )
        ? "Your draft was saved on this device. Find it under My Planning Space → Saved."
        : "This browser could not save the draft.";
    });
    document
      .getElementById("print-arrangement")
      .addEventListener("click", () => window.print());
    document
      .getElementById("clear-arrangement")
      .addEventListener("click", () => {
        if (!confirm("Clear your draft on this device?")) return;
        form.reset();
        localStorage.removeItem(key);
        document.getElementById("arrangement-status").textContent =
          "Draft cleared.";
      });
  }
  const search = document.getElementById("home-search");
  if (search) {
    const panel = document.createElement("section");
    panel.className = "embedded-map-section";
    panel.innerHTML = html`
      <div class="map-heading">
        <div>
          <span class="eyebrow">EXPLORE THE AREA</span>
          <h2>Funeral homes near you</h2>
        </div>
        <a
          id="open-full-map"
          class="button button-outline"
          href="https://www.google.com/maps/search/?api=1&query=funeral+homes+Detroit+Michigan"
          target="_blank"
          rel="noopener noreferrer"
          >View on Google Maps</a
        >
      </div>
      <iframe
        id="funeral-map"
        class="funeral-map"
        title="Google Maps search for funeral homes around Detroit"
        loading="lazy"
        referrerpolicy="no-referrer-when-downgrade"
        src="https://maps.google.com/maps?q=funeral%20homes%20Detroit%20Michigan&output=embed"
      >
      </iframe>
      <p id="map-caption" class="small" role="status">
        Showing a general Detroit-area map. Enter your ZIP code above to update
        the search.
      </p>
    `;
    search.after(panel);
    search.querySelector(".button").textContent = "Update map";
    search.addEventListener("submit", (e) => {
      e.preventDefault();
      const zip = document.getElementById("directory-zip").value;
      if (!/^\d{5}$/.test(zip)) return;
      const read = (id) => document.getElementById("directory-" + id).value;
      const term = [
        read("type") || "funeral homes",
        read("service"),
        read("tradition"),
        read("access"),
        read("special"),
        read("cost"),
        read("availability"),
        "near",
        zip,
        "Michigan",
      ]
        .filter(Boolean)
        .join(" ");
      document.getElementById("funeral-map").src =
        "https://maps.google.com/maps?q=" +
        encodeURIComponent(term) +
        "&output=embed";
      document.getElementById("open-full-map").href =
        "https://www.google.com/maps/search/?api=1&query=" +
        encodeURIComponent(term);
      document.getElementById("map-caption").textContent =
        "Search terms: " + term + ". Results are not verified. Contact providers to confirm preferences, costs, and availability.";
    });
    search.addEventListener("reset", () => {
      document.getElementById("funeral-map").src =
        "https://maps.google.com/maps?q=funeral%20homes%20Detroit%20Michigan&output=embed";
      document.getElementById("open-full-map").href =
        "https://www.google.com/maps/search/?api=1&query=funeral+homes+Detroit+Michigan";
      document.getElementById("map-caption").textContent =
        "Filters cleared. Showing a general Detroit-area map.";
    });
  }
  const add = document.getElementById("save-home");
  if (add)
    add.addEventListener("click", () => {
      const input = document.getElementById("saved-home-name");
      const name = input.value.trim();
      if (!name) {
        document.getElementById("save-home-status").textContent =
          "Enter a funeral home name first.";
        return;
      }
      const homes = safeRead("everguide-v1:homes", []);
      if (!homes.includes(name)) homes.push(name);
      document.getElementById("save-home-status").textContent = safeWrite(
        "everguide-v1:homes",
        homes,
      )
        ? "Saved to this device."
        : "Could not save in this browser.";
      input.value = "";
    });
  const scenarios = {
    hospice: [
      "Call the hospice nurse or agency using the number in the care plan.",
      "Follow the hospice team’s directions for confirmation, documentation, and contacting the selected funeral provider.",
      "Notify close family and discuss next arrangements when ready.",
    ],
    hospital: [
      "Ask the hospital or facility team about their death notification process and paperwork.",
      "Ask whether there is any medical examiner review or release required.",
      "Contact your chosen funeral home when the facility confirms the next step.",
    ],
    unexpected: [
      "Call 911 if the person is unresponsive or you do not know whether they are alive.",
      "Follow dispatcher and responding personnel instructions; do not assume a death has occurred.",
      "Ask officials who will determine the cause of death and when a funeral provider may be contacted.",
    ],
    violence: [
      "Call 911 and get to safety; do not touch weapons or disturb a possible scene.",
      "Follow law enforcement and medical examiner directions. Do not move the body or items unless instructed for lifesaving care.",
      "Wait for official release information before arranging transportation.",
    ],
    infant: [
      "Call 911 immediately for an unresponsive infant and follow CPR or other dispatcher instructions.",
      "Do not assume the cause is SIDS; only qualified investigators and clinicians can determine a cause.",
      "Follow emergency responders and medical examiner guidance, then seek support and discuss funeral arrangements when permitted.",
    ],
    away: [
      "Contact local emergency services or the hospital where the death occurred.",
      "Ask local officials about registration, transport, and any investigation or release requirements.",
      "Talk with a funeral home experienced in transfers between jurisdictions.",
    ],
  };
  document.querySelectorAll("[data-scenario]").forEach((b) =>
    b.addEventListener("click", () => {
      document
        .querySelectorAll("[data-scenario]")
        .forEach((x) => x.classList.toggle("selected", x === b));
      document.getElementById("scenario-result").innerHTML =
        "<h2>First steps</h2><ol>" +
        scenarios[b.dataset.scenario]
          .map((x) => "<li>" + x + "</li>")
          .join("") +
        '</ol><p class="small">This is general guidance, not an individualized legal or medical determination.</p>';
    }),
  );
  const draft = document.getElementById("draft-preview");
  if (draft) {
    const d = safeRead(key, {});
    const entries = Object.entries(d).filter(([k, v]) => k !== "extras" && v);
    draft.innerHTML = entries.length
      ? '<dl class="saved-summary">' +
        entries
          .map(
            ([k, v]) =>
              "<dt>" +
              k.replace(/([A-Z])/g, " $1") +
              "</dt><dd>" +
              escapeHtml(v) +
              "</dd>",
          )
          .join("") +
        "</dl>"
      : "<p>No saved draft yet.</p>";
    if (d.extras?.length)
      draft.innerHTML +=
        "<p><strong>Personal touches:</strong> " +
        d.extras.map(escapeHtml).join(", ") +
        "</p>";
  }
  const list = document.getElementById("saved-homes");
  if (list) {
    const render = () => {
      const h = safeRead("everguide-v1:homes", []);
      list.innerHTML = h.length
        ? h.map((x) => "<li>" + escapeHtml(x) + "</li>").join("")
        : "<li>No saved funeral homes yet.</li>";
    };
    render();
    document.getElementById("clear-homes").addEventListener("click", () => {
      if (confirm("Clear your saved funeral home names?")) {
        localStorage.removeItem("everguide-v1:homes");
        render();
      }
    });
  }
  function escapeHtml(s) {
    return String(s).replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  }
})();
