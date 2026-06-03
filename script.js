const navToggle = document.querySelector(".nav-toggle");
const navMenu = document.querySelector("#nav-menu");
const searchInput = document.querySelector("#publication-search");
const publicationTable = document.querySelector(".publication-table");
const yearNode = document.querySelector("#year");
const portrait = document.querySelector(".portrait");
const portraitFallback = document.querySelector(".portrait-fallback");

document.querySelectorAll('a[target="_blank"]').forEach((link) => {
  const rel = new Set((link.getAttribute("rel") || "").split(/\s+/).filter(Boolean));
  rel.add("noopener");
  rel.add("noreferrer");
  link.setAttribute("rel", Array.from(rel).join(" "));
});

if (yearNode) {
  yearNode.textContent = new Date().getFullYear();
}

if (navToggle && navMenu) {
  navToggle.addEventListener("click", () => {
    const isOpen = navMenu.classList.toggle("open");
    navToggle.setAttribute("aria-expanded", String(isOpen));
  });

  navMenu.addEventListener("click", (event) => {
    if (event.target instanceof HTMLAnchorElement) {
      navMenu.classList.remove("open");
      navToggle.setAttribute("aria-expanded", "false");
    }
  });
}

if (portrait && portraitFallback) {
  portrait.addEventListener("error", () => {
    portrait.style.display = "none";
    portraitFallback.style.display = "grid";
  });
}

function activeRows() {
  if (!publicationTable) {
    return [];
  }
  return Array.from(publicationTable.querySelectorAll("tbody tr"));
}

if (searchInput) {
  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    activeRows().forEach((row) => {
      const rowText = row.textContent.toLowerCase();
      row.hidden = query.length > 0 && !rowText.includes(query);
    });
  });
}

if (publicationTable) {
  const sortButtons = publicationTable.querySelectorAll("thead button[data-sort-key]");
  let sortState = { key: "", direction: "ascending" };

  sortButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const key = button.dataset.sortKey;
      const sortType = button.dataset.sortType || "text";
      const direction =
        sortState.key === key && sortState.direction === "ascending" ? "descending" : "ascending";
      const multiplier = direction === "ascending" ? 1 : -1;
      const tbody = publicationTable.querySelector("tbody");

      if (!key || !tbody) {
        return;
      }

      const rows = activeRows();
      rows.sort((left, right) => {
        const leftCell = left.querySelector(`[data-col="${key}"]`);
        const rightCell = right.querySelector(`[data-col="${key}"]`);
        const leftValue = leftCell ? leftCell.dataset.value || leftCell.textContent || "" : "";
        const rightValue = rightCell ? rightCell.dataset.value || rightCell.textContent || "" : "";

        if (sortType === "number") {
          const leftNumber = Number.parseFloat(leftValue) || 0;
          const rightNumber = Number.parseFloat(rightValue) || 0;
          return (leftNumber - rightNumber) * multiplier;
        }

        return (
          leftValue.localeCompare(rightValue, undefined, {
            numeric: true,
            sensitivity: "base",
          }) * multiplier
        );
      });

      sortButtons.forEach((item) => item.removeAttribute("aria-sort"));
      button.setAttribute("aria-sort", direction);
      sortState = { key, direction };
      rows.forEach((row) => tbody.appendChild(row));
    });
  });
}
