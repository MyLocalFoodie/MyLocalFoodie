# Modals — Template README

This package includes a production‑ready, reusable modal component for a Flask/Jinja + Tailwind CSS stack. 
The template lives at `templates/modal_base.html` and provides a Jinja macro for composing accessible, animated dialogs.

---

## Features at a Glance
- **Reusable Jinja macro**: `{% from 'modal_base.html' import modal %}`
- **Two size APIs**: pass `size="sm|md|lg|xl"` **or** set `data_size='...'` (emits `data-size` on the root)
- **Default look**: `bg-white`, `border-slate-200`, `shadow-xl/30`, rounded corners
- **Vertically centered** when open; page scroll is preserved
- **Accessible**: `role="dialog"`, `aria-modal`, title association, focus trap, ESC to close, outside-click to close
- **CSP‑friendly**: inline script uses `nonce="{{ csp_nonce() }}"`
- **Slots**: body slot via `caller()` and an optional **footer slot** via `footer_html`

---

## File Layout
```
/templates/
  base.html              # your app layout (example)
  modal_base.html        # component (macro + JS)
/static/
  css/app.css            # Tailwind output
  js/                    # (optional) externalized modal JS if you move it out of the template
```

---

## Tailwind Requirements
Ensure Tailwind is configured to scan your templates and scripts:
```js
// tailwind.config.js (excerpt)
module.exports = {
  content: [
    './templates/**/*.html',
    './static/**/*.{js,ts}',
  ],
  darkMode: 'class',
  theme: { extend: {} },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
    require('@tailwindcss/aspect-ratio'),
    require('@tailwindcss/container-queries'),
    require('@tailwindcss/line-clamp'),
  ],
}
```

---

## Using the Macro
Import the macro and call it with an id, optional title, size (argument or data attribute), and an optional custom footer.

```jinja
{% from 'modal_base.html' import modal %}

<!-- Trigger -->
<button data-modal-target="account-modal">Open Account</button>

<!-- With argument size (md default) -->
{% call modal('account-modal', title='Account', size='lg') %}
  <p>Account settings go here…</p>
{% endcall %}

<!-- With data attribute size (panel responds via data-variants) -->
{% set actions %}
  <button class="rounded-lg bg-slate-900 px-4 py-2 text-white hover:bg-slate-800" data-modal-close>Save</button>
  <button class="rounded-lg border border-slate-300 px-4 py-2 text-slate-900 hover:bg-slate-50" data-modal-close>Cancel</button>
{% endset %}

{% call modal('billing-modal', title='Billing', data_size='xl', footer_html=actions) %}
  <p>Billing content…</p>
{% endcall %}
```

### Arguments
| Name | Type | Default | Notes |
| --- | --- | --- | --- |
| `id` | `str` | — | DOM id used by triggers and JS helpers |
| `title` | `str\|None` | `None` | If provided, linked via `aria-labelledby` |
| `size` | `'sm'\|'md'\|'lg'\|'xl'\|None` | `None` | Applies max‑width via class mapping |
| `data_size` | `'sm'\|'md'\|'lg'\|'xl'\|None` | `None` | Emits `data-size` on the root; panel uses `data-[size=...]` variants |
| `labelledby` | `str\|None` | `None` | Override computed title id |
| `describedby` | `str\|None` | `None` | Optional extra description id |
| `show_footer` | `bool` | `True` | Toggle footer rendering |
| `close_label` | `str` | `"Close"` | Text for the default primary close button |
| `panel_classes` | `str` | `""` | Extra classes merged into the panel |
| `body_classes` | `str` | `""` | Extra classes merged into the body wrapper |
| `footer_html` | `Markup\|str\|None` | `None` | **Footer slot** content; when set, replaces default buttons |

**Size presets**
- `sm → max-w-sm`
- `md → max-w-lg`
- `lg → max-w-2xl`
- `xl → max-w-4xl`

When `data_size` is provided, the root gets `data-size="..."` and the panel applies: 
`data-[size=sm]:max-w-sm`, `data-[size=md]:max-w-lg`, `data-[size=lg]:max-w-2xl`, `data-[size=xl]:max-w-4xl`.

---

## Triggers and Programmatic Control
Open/close the modal in two ways:

1. **Data attribute triggers** (no extra JS required):
   ```html
   <button data-modal-target="account-modal">Open</button>
   <button data-modal-close>Close</button>
   ```
   - Any element with `data-modal-target="<id>"` opens the matching modal.
   - Any element inside a modal with `data-modal-close` closes that modal.

2. **JS helpers** (exposed on `window.modal`):
   ```html
   <script nonce="{{ csp_nonce() }}">
     modal.open('account-modal');
     // modal.close('account-modal');
   </script>
   ```

---

## Accessibility Notes
- Sets `role="dialog"` and `aria-modal="true"`.
- Provide a meaningful `title` whenever possible; bound to `aria-labelledby`.
- **Focus trap** keeps keyboard focus within the modal; `Esc` closes it.
- **Outside click** closes the modal.

For a **non‑dismissable** (static) modal, disable the outside‑click and `Esc` behaviors by removing those handlers in the script (or adding a guard).

---

## Customization
- **Header**: Default header shows a title and close icon. For a custom header, fork `modal_base.html` or extend via `panel_classes` and your own markup.
- **Footer slot**: Provide any HTML via `footer_html` to replace the default footer. Anything with `data-modal-close` will close the modal.
- **Static modal**: Remove the `keydown` (`Escape`) and wrapper `mousedown` handlers.
- **Animations**: The panel animates with `opacity`, `translate-y`, and `scale`. Adjust toggled classes in the script to change easing/duration/effects.
- **Dark mode**: Defaults to a light surface. Add `.dark` overrides or swap in your design tokens if you theme via CSS variables.

---

## Troubleshooting
- **Nothing happens on click** → Confirm the trigger’s `data-modal-target` matches the modal `id`.
- **Tailwind classes not applying** → Verify `tailwind.config.js` `content` globs include `templates/**/*.html` and any JS files.
- **Focus doesn’t move into modal** → Ensure no `autofocus` element outside steals focus; check console for JS errors.
- **Long content** → Wrapper uses `overflow-y-auto`; ensure no parent has conflicting `overflow`.

---

## Testing Checklist
- [ ] Screen reader announces the title when opening the modal
- [ ] `Tab` cycles within modal; `Shift+Tab` reverses correctly
- [ ] `Esc` closes (unless intentionally disabled)
- [ ] Clicking outside the panel closes (unless disabled)
- [ ] Triggers open the correct modal by id
- [ ] Footer actions behave as expected
- [ ] Visual check across sizes: `sm`, `md`, `lg`, `xl`

---

## Example Snippets
```jinja
{% from 'modal_base.html' import modal %}

<!-- Simple: default footer, md size -->
{% call modal('demo', title='Demo') %}
  <p>Hello world</p>
{% endcall %}

<!-- Custom footer + xl via data attribute -->
{% set footer %}
  <button class="rounded-lg bg-emerald-600 px-4 py-2 text-white hover:bg-emerald-500">Confirm</button>
  <button class="rounded-lg border border-slate-300 px-4 py-2 text-slate-900 hover:bg-slate-50" data-modal-close>Cancel</button>
{% endset %}
{% call modal('confirm', title='Please confirm', data_size='xl', footer_html=footer) %}
  <p>Are you sure?</p>
{% endcall %}
```

---

## Versioning & Maintenance
- Keep `modal_base.html` with other shared components.
- If moving the script to `/static/js/modal.js`, remove the inline `<script>` and import your local file with the proper nonce or via:
  ```html
  <script src="/static/js/modal.js" nonce="{{ csp_nonce() }}"></script>
  ```
- When upgrading Tailwind, re‑verify `data-[attr=value]:class` variant support.
