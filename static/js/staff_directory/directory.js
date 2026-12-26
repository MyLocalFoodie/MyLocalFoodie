// Filters the staff directory table as you type.
document.addEventListener("DOMContentLoaded", () => {
  const search = document.getElementById("staff-search");
  const rows = Array.from(document.querySelectorAll("#staff-rows tr"));
  const empty = document.getElementById("staff-empty");

  search.addEventListener("input", () => {
    const query = search.value.trim().toLowerCase();
    rows.forEach((row) => {
      row.hidden = !row.textContent.toLowerCase().includes(query);
    });
    empty.hidden = rows.some((row) => !row.hidden);
  });
});
