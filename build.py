"""Run production database migrations as part of a Vercel build."""
import os
import subprocess
import sys


if os.getenv("VERCEL_ENV") == "production":
    if not (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")):
        raise SystemExit("Connect PostgreSQL in Vercel and set DATABASE_URL (or POSTGRES_URL) before deploying production.")
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
