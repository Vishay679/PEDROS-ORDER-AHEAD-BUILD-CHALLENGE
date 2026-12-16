#!/usr/bin/env bash
# Render runs this to build the app (Build Command: bash build.sh).
# Stop at the first error, so a failed step never deploys a broken app.
set -o errexit

# 1. Python packages for the FastAPI backend
pip install -r requirements.txt

# 2. Build the React app into frontend/dist (FastAPI serves it)
cd frontend
npm ci
npm run build
cd ..

# 3. Bring the database schema up to date (safe to run every deploy:
#    Alembic only applies migrations that haven't run yet)
cd backend
alembic upgrade head
