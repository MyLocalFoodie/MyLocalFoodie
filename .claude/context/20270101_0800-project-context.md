# Project context, 1 January 2027

- **Design refresh (owner's decisions):** light stone menu, purple for things you can press or have selected, amber only for warnings, white page. Inter for text and Source Serif 4 for headings. Onboarding keeps its own layout.
- **Step 1, this change:** one shared menu and header (`templates/components/_app_menu.html`, `_app_header.html`, `static/css/app_shell.css`, `static/js/ui/app_shell.js`) replace four copies. Phones get a bottom bar.
- **Step 2:** `/recipes` is now the search page itself, with cards and one Filters button at every screen size (owner does not want rows of filter buttons) (`templates/recipe/recipe_search/search.html`, `static/css/recipes.css`). Its search sends costs only to people who can edit the recipe.
- **Recipe photos:** added and removed on the edit page and in the Recipe Coster, kept in a private Cloudflare R2 bucket and shown through the app (`app/services/photos/photos_services.py`). Pages offer them only once the four `R2_` settings are set on Render, which the owner still has to do. Not yet tried against real R2.
- **Step 3, home dashboard:** `templates/home.html` now uses the shared layout and shows only real information (`app/services/dashboard/`, `/api/v1/dashboard`): to-dos, who's working today, notices, the viewer's next seven days and new venue recipes. Each follows the rules of the service it comes from. The old page's figures were invented.
- **Dashboard parts with no data behind them:** takings, costs against target, invoices, timesheets, inbox and specials from the mock-up. The app stores none of these, so they're left out until it does. Calendar events have an API but no page to add them.
- **Recipe Coster:** phone layout fixed, one logo, and "generated revenue" is now "gross profit", which is what it works out.
- **Step 4, sign-in, password and error pages:** all use `templates/base/simple.html` and `static/css/simple_page.css`. It has no menu and loads nothing from other sites, so it works signed out or when something is broken. `static/img/404.png` and `500.png` are no longer used.
- **Step 5, every remaining page except onboarding:** shared pieces are in `static/css/app_shell.css` and `templates/components/_tiles.html`. Made-up content was removed: the staff dashboard's shifts and timesheet, the menu planner's buttons, and the language and email settings. Ordering, Reporting and Menu Planner now say they aren't ready.
- **Resource pages nobody has written** are marked "Not written yet" and not linked (`resource_written()` in `resources_routes.py`). Adding the page's template is enough to link it.
- **Next:** the dashboard parts that have no data yet. Takings first was suggested, not yet agreed.
- **Logo:** `logo-on-light.png` has a deeper green and yellow so it shows on stone; `logo-on-dark.png` has the original colours.
- Everything else is as in `docs/status.md`.
