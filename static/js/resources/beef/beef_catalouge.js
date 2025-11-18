// File: /static/js/catalogue.js
document.addEventListener("DOMContentLoaded", () => {
  // Predefined meat catalogue data
  const meatCatalogue = [
    {
      name: "Boneless Rib Roast, Roast-Ready",
      category: "RIB",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0011-110-beef_rib_roast_ready_boneless-4k-1.0000000.jpg",
    },
    {
      name: "Boneless Chuck Short Ribs",
      category: "CHUCK",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0048-130A-beef_chuck_short_ribs_boneless-4k-1.0000000.jpg",
    },
    {
      name: "Boneless Chuck Eye Steak",
      category: "CHUCK",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0340-CT116D-beef_chuck_chuck_eyeroll_steaks_best_steak-4k-1.0000000.jpg",
    },
    {
      name: "Bone-In Tenderloin Steak",
      category: "SHORTLOIN",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0280-ct1188-tenderloin_steaks_bone_in_3x_grad-4k-1.0000000.jpg",
    },
    {
      name: "Bone-In Strip Loin",
      category: "SHORTLOIN",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0094-175-strip_loin_bone_in_whole-4k-1.0000000.jpg",
    },
    {
      name: "Bone-In Ribeye Steak",
      category: "RIB",
      image:
        "https://s3-us-west-2.amazonaws.com/chefsteps-meatspace-videos/thumbnails/0338-CT1103-beef_rib_rib_steak_bone_in_best_steak-4k-1.0000000.jpg",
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
        <img src="${item.image}" alt="${item.name}" width="300" height="300" />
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
        const label = document.querySelector(`label[for="${checkbox.id}"]`);
        if (label) activeCategories.push(label.textContent.trim().toUpperCase());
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
