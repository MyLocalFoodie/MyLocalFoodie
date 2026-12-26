// File: /static/js/catalogue.js
document.addEventListener("DOMContentLoaded", () => {
  // Predefined meat catalogue data
  const meatCatalogue = [
    {
      name: "Boneless Rib Roast, Roast-Ready",
      category: "RIB",
    },
    {
      name: "Boneless Chuck Short Ribs",
      category: "CHUCK",
    },
    {
      name: "Boneless Chuck Eye Steak",
      category: "CHUCK",
    },
    {
      name: "Bone-In Tenderloin Steak",
      category: "SHORTLOIN",
    },
    {
      name: "Bone-In Strip Loin",
      category: "SHORTLOIN",
    },
    {
      name: "Bone-In Ribeye Steak",
      category: "RIB",
    },
    // Add more items as needed
  ];

  // Element selectors
  const catalogueGrid = document.getElementById("catalogue-grid");

  // Render the catalogue
  const renderCatalogue = (data) => {
    // Clear existing content
    catalogueGrid.innerHTML = "";

    // Render cards
    data.forEach((item) => {
      const card = document.createElement("div");
      card.className = "bg-white shadow-md p-4";

      card.innerHTML = `
        <h3 class="mt-2 font-semibold">${item.name}</h3>
        <p class="text-gray-500">${item.category}</p>
      `;

      catalogueGrid.appendChild(card);
    });
  };

  // Initialize filters
  const initializeFilters = () => {
    const checkboxes = document.querySelectorAll("#leftPanel input[type='checkbox']");
    checkboxes.forEach((checkbox) =>
      checkbox.addEventListener("change", () => applyFilters())
    );
  };

  // Apply filters
  const applyFilters = () => {
    const activeCategories = [];
    const checkboxes = document.querySelectorAll("#leftPanel input[type='checkbox']");
    checkboxes.forEach((checkbox) => {
      if (checkbox.checked) {
        activeCategories.push(checkbox.value);
      }
    });

    // Filter catalogue
    const filteredData = meatCatalogue.filter((item) =>
      activeCategories.length ? activeCategories.includes(item.category) : true
    );

    renderCatalogue(filteredData);
  };

  // Initialize the page
  const init = () => {
    renderCatalogue(meatCatalogue); // Render all items initially
    initializeFilters(); // Set up filter events
  };

  init();
});
