# Project context, 1 January 2027

- **Design refresh (owner's decisions):** light stone menu, purple for things you can press or have selected, amber only for warnings, white page. Inter for text and Source Serif 4 for headings. Onboarding keeps its own layout.
- **Step 1, this change:** one shared menu and header (`templates/components/_app_menu.html`, `_app_header.html`, `static/css/app_shell.css`, `static/js/ui/app_shell.js`) replace four copies. Phones get a bottom bar.
- **Step 2:** `/recipes` is now the search page itself, with cards and one Filters button at every screen size (owner does not want rows of filter buttons) (`templates/recipe/recipe_search/search.html`, `static/css/recipes.css`). Its search sends costs only to people who can edit the recipe.
- **Recipe photos:** cards show `img_url`, but nothing in the app saves a photo yet. Where to store them is still to be decided.
- **Next:** home dashboard, then the remaining pages.
- **Not in the new look yet:** sign-in, password and error pages, which have their own layouts.
- **Logo:** `logo-on-light.png` has a deeper green and yellow so it shows on stone; `logo-on-dark.png` has the original colours.
- Everything else is as in `docs/status.md`.
