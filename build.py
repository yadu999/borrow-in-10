"""Run production database migrations as part of a Vercel build."""
import os
import subprocess
import sys


if os.getenv("VERCEL_ENV") == "production":
    if not os.getenv("DATABASE_URL"):
        raise SystemExit("Set DATABASE_URL to the hosted PostgreSQL connection before deploying production.")
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
