# Borrow in 10

A mobile-first Django app for borrowing useful household things from neighbours in one apartment building.

Residents can join with a building invite code, share a prefilled invite link, search and filter the shared shelf, list and edit items, request a loan, and coordinate handover and return. A request expires after ten minutes. Accepting one request matches the pair and closes the other pending requests for that item. Flat numbers are shown only to that matched pair. Blocks hide each other's listings and requests, residents can report concerns, and accounts can sign out securely.

## Local setup

On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

On macOS or Linux:

```sh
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

## Tests

Run the Django test suite with `python manage.py test` after activating the virtual environment. It covers joining and invite links, building boundaries, shelf search and edits, request matching and expiry, handover and return, blocks and reports, push subscriptions, sign-out, and demo data.

## Configuration and safety

Copy `.env.example` to `.env` and keep `.env` private. The secret key, debug setting, allowed hosts, building invite code, and push credentials are environment driven. Django CSRF middleware is enabled. Resident facing queries are scoped to the signed in resident's building. Flat numbers are revealed only to the matched borrowing pair.

For a public deployment, set a long random `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, a production `DJANGO_ALLOWED_HOSTS`, and serve behind HTTPS. Secure cookies and HTTPS redirects turn on when debug is false. HSTS defaults to one year in production mode; set `DJANGO_HSTS_SECONDS=0` if TLS is not ready. Rate limits use Django's local memory cache by default; configure a shared cache such as Redis for multi-worker deployments. Request acceptance and decline lock the item before the request so competing actions serialize on PostgreSQL; SQLite is intended for local development.

### Public URL with Railway

The app is prepared for Railway and can use its generated HTTPS `*.up.railway.app` address; a custom domain is optional. Push the repository to GitHub, create a Railway project from that repository, add a PostgreSQL service, and set the app service variable `DATABASE_URL` to the Railway reference `${{Postgres.DATABASE_URL}}` (use the exact name shown for your database service). Set `DJANGO_SECRET_KEY` to a generated secret, `DJANGO_DEBUG=False`, and `BUILDING_INVITE_CODE` to a new invite code that you share only with residents. The app derives its allowed host and CSRF origin from Railway's `RAILWAY_PUBLIC_DOMAIN` variable.

Use `python -m gunicorn borrowin10.wsgi:application --bind 0.0.0.0:$PORT` as the start command and `python manage.py migrate` as the pre-deploy command. Railway's generated HTTPS URL works without buying a domain. Its Free plan currently includes $5 of monthly usage; services sleep when idle, and usage beyond included credits stops until the next billing cycle or an upgrade. Review the current [Railway plan limits](https://docs.railway.com/pricing/free-plan) before inviting residents. Keep the PostgreSQL service attached so resident accounts and requests survive app redeploys.

The site is installable as a Progressive Web App. Deploy it on HTTPS, run `python manage.py collectstatic --noinput`, and open it in a supported mobile browser. Android browsers show an install action when the browser considers the site eligible. On iPhone, open the site in Safari, tap Share, choose Add to Home Screen, turn on Open as Web App, and tap Add. The service worker only saves the public offline screen; signed-in pages and resident data are never cached.

Web push uses VAPID keys. Run `python manage.py generate_vapid_keys`, then paste the displayed values into `.env`. On iPhone, add the site to the Home Screen and open it from there before enabling alerts. The in-app request inbox polls for new requests every 10 seconds and remains available when neighbours are away.

## Checking with two browsers

Run `python manage.py runserver` and open `http://127.0.0.1:8000/` in two separate browser profiles. Join as different flat numbers using `GREENHOUSE10` or use the building invite button and open its link in the second profile. Add an item in the first profile; find it with search and category filters in the second. Request it in the second, accept in the first, then mark the handover and confirm the return in the respective accounts. Flat numbers appear in both accounts only after acceptance. Try editing the listing as its owner and signing out from one profile.

For push testing, set VAPID keys in `.env`, then enable alerts in the lender profile. Push requires HTTPS outside localhost. iPhone requires an installed Home Screen web app and a direct user gesture to enable notifications.
