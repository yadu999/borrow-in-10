# Borrow in 10

**Status: Under construction**

A mobile-first Django app for borrowing useful household things from neighbours in one apartment building.

## Local setup (Mac)

```sh
cd borrowin10
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The default local invite code is `GREENHOUSE10`. A new resident can join with any unused flat number. The demo seed adds Asha (2A), Kabir (2B), Mina (3A), and Dev (4C), with sample items on their shelves.

The app uses SQLite locally. Set `DATABASE_URL` in `.env` to a PostgreSQL connection string to use PostgreSQL; the required psycopg driver is included.

## Staged delivery

1. Building join, shared mobile shell, and demo data.
2. Lending shelf and neighbour discovery.
3. Requests, in-app inbox, countdown, and atomic acceptance.
4. Handover, return, blocks, and reports.
5. Web push, rate limits, and UI polish.

## Configuration and safety

Copy `.env.example` to `.env` and keep `.env` private. The secret key, debug setting, allowed hosts, building invite code, and push credentials are environment driven. Django CSRF middleware is enabled. Residents and data are scoped by building in later flows. Flat numbers are intended to be revealed only to the matched borrowing pair.

For a public deployment, set a long random `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, a production `DJANGO_ALLOWED_HOSTS`, and serve behind HTTPS. Secure cookies and HTTPS redirects turn on when debug is false. HSTS defaults to one year in production mode; set `DJANGO_HSTS_SECONDS=0` if TLS is not ready. Rate limits use Django's local memory cache by default; configure a shared cache such as Redis for multi-worker deployments.

Web push uses VAPID keys. Run `python manage.py generate_vapid_keys`, then paste the displayed values into `.env`. On iPhone, add the site to the Home Screen and open it from there before enabling alerts. The in-app request inbox polls for new requests every 10 seconds and remains available when neighbours are away.

## Checking with two browsers

Run `python manage.py runserver` and open `http://127.0.0.1:8000/` in two separate browser profiles. Join as different flat numbers using `GREENHOUSE10`. Add an item in the first profile; it appears in the second. Request it in the second, accept in the first, then mark the handover and confirm the return in the respective accounts. Flat numbers appear in both accounts only after acceptance.

For push testing, set VAPID keys in `.env`, then enable alerts in the lender profile. Push requires HTTPS outside localhost. iPhone requires an installed Home Screen web app and a direct user gesture to enable notifications.
