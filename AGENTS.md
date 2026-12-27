# Agent notes

- Keep the app server-rendered with Django templates and HTMX. Do not add React.
- Keep the mobile layout comfortable at 390px and preserve the Borrow in 10 palette and Bricolage Grotesque type.
- Use inline or static SVG icons, never emoji. Keep controls at least 44px tall, keyboard focus visible, and honor reduced-motion preferences.
- Scope every resident-facing query to the signed-in resident's building. Do not show flat numbers until a request is matched.
- Keep CSRF protection on all state-changing views. Put secrets in `.env`; never commit `.env`.
- Use database transactions and row locks for request acceptance. Verify cross-database behavior when adding a PostgreSQL backend.
- Send push only to the item's lender, and keep the in-app inbox polling as the no-permission fallback.
- Keep row locks in a consistent item-then-request order when changing loan acceptance.
- After each requested stage, run the project tests and provide two-browser manual check steps.
