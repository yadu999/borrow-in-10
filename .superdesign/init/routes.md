# Routes

| URL | Django view | Template | Purpose |
|---|---|---|---|
| `/` | `community.views.home` | `templates/community/home.html` | Building browse, own shelf, incoming/outgoing request lists |
| `/join/` | `community.views.join` | `templates/community/join.html` | Building invite, display name, flat number |
| `/items/<id>/request/` | `create_request` | Redirect to home | Request an item |
| `/requests/<id>/status/` | `request_status` | `templates/community/request_status.html` | HTMX status/countdown fragment |
| `/requests/<id>/accept/` | `accept_request` | Redirect to home | First successful lender acceptance |
| `/requests/<id>/handover/` | `confirm_handover` | Redirect to home | Borrower marks receipt |
| `/requests/<id>/return/` | `confirm_return` | Redirect to home | Lender confirms return |
| `/shelf/add/` | `add_item` | Redirect to home | Add a lendable item |
| `/shelf/<id>/toggle/` | `toggle_item` | Redirect to home | Toggle availability |
| `/push/subscribe/` | `subscribe_push` | JSON | Register browser push |

URL configuration: `borrowin10/urls.py` includes `community/urls.py` at root.
