# Page dependency trees

## `/` — Signed in home

- `templates/community/home.html`
  - `templates/base.html`
  - `templates/community/request_status.html`
    - `templates/community/matched_actions.html`
  - `static/css/app.css`
  - `static/js/app.js`
  - `static/icons/borrow-in-10.svg`

Home sections: masthead/profile, building identity and greeting, available neighbour items, borrower request status/countdown, lender inbox with accept/decline, own lending shelf, safety actions, push button. A fixed bottom navigation links to Find, Requests, and My shelf; the active item follows scroll position.

## `/join/` — Join a building

- `templates/community/join.html`
  - `templates/base.html`
  - `static/css/app.css`
  - Inline SVG brand and house illustrations.

## `/requests/<id>/status/` — Request status fragment

- `templates/community/request_status.html`
  - `templates/community/matched_actions.html`
  - `static/css/app.css`
  - `static/js/app.js` countdown update.
