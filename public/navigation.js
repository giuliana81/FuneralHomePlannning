(() => {
  const nav = document.getElementById("primary-nav");
  if (!nav) return;
  nav.innerHTML = `
          <a href="index.html">Home</a>
          <div class="nav-group">
            <button class="nav-trigger" type="button" aria-expanded="false">Learn <span aria-hidden="true">▾</span></button>
            <div class="nav-dropdown">
              <a href="resources.html">Resources</a>
              <a href="next.html">Where to Begin</a>
              <a href="compass.html">EverGuide Compass</a>
              <a href="education.html">Education Library</a>
            </div>
          </div>
          <div class="nav-group">
            <button class="nav-trigger" type="button" aria-expanded="false">Plan <span aria-hidden="true">▾</span></button>
            <div class="nav-dropdown">
              <a href="budget.html">Budget</a>
              <a href="preplan.html">Pre-Plan</a>
              <a href="arrange.html">Build a Plan</a>
            </div>
          </div>
          <a href="find.html">Find Funeral Homes</a>
          <div class="nav-group">
            <button class="nav-trigger" type="button" aria-expanded="false">About <span aria-hidden="true">▾</span></button>
            <div class="nav-dropdown">
              <a href="about.html">Our Mission</a>
              <a href="creators.html">Creators</a>
            </div>
          </div>
          <div class="nav-group">
            <button class="nav-trigger" type="button" aria-expanded="false">My Planning Space <span aria-hidden="true">▾</span></button>
            <div class="nav-dropdown">
              <a href="planner.html">Checklist</a>
              <a href="workspace.html">Family Circle &amp; Dashboard</a>
              <a href="workspace.html#legacy">Legacy</a>
              <a href="workspace.html#settings">Professional workspace</a>
              <a href="saved-local.html">Saved on this browser</a>
            </div>
          </div>
          <a href="contact.html">Contact Us</a>
          <a class="nav-login" href="login.html">Log In</a>
  `;
  const groups = [...nav.querySelectorAll(".nav-group")];
  const close = (group) => {
    group.classList.remove("is-expanded");
    group.querySelector("button").setAttribute("aria-expanded", "false");
  };
  const open = (group) => {
    groups.filter((item) => item !== group).forEach(close);
    group.classList.add("is-expanded");
    group.querySelector("button").setAttribute("aria-expanded", "true");
  };
  groups.forEach((group) => {
    const button = group.querySelector("button");
    button.addEventListener("click", () => {
      if (group.classList.contains("is-expanded")) close(group);
      else open(group);
    });
    group.addEventListener("mouseenter", () => {
      if (matchMedia("(hover: hover) and (min-width: 761px)").matches) open(group);
    });
    group.addEventListener("mouseleave", () => {
      if (matchMedia("(hover: hover) and (min-width: 761px)").matches && !group.contains(document.activeElement)) close(group);
    });
    group.addEventListener("focusout", (event) => {
      if (!group.contains(event.relatedTarget)) close(group);
    });
  });
  document.addEventListener("click", (event) => {
    if (!nav.contains(event.target)) groups.forEach(close);
  });
  nav.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      const group = event.target.closest(".nav-group");
      groups.forEach(close);
      if (group) group.querySelector("button").focus();
    }
  });
  const current = location.pathname.split("/").pop() || "index.html";
  nav.querySelectorAll("a").forEach((link) => {
    if (link.getAttribute("href") === current) link.setAttribute("aria-current", "page");
  });
})();
