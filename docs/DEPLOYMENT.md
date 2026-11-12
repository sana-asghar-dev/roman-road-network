# Deployment Guide

This application is a Flask dashboard that serves the pre-computed files in `data/processed/` and `data/exports/`. The web service does not run the GIS pipeline during startup.

## Recommended hosting: Render

The repository includes `render.yaml`, so Render can create the service from the repository configuration.

1. Push the repository to GitHub. Keep the committed processed/export files in the repository; the dashboard needs them at runtime.
2. Open [render.com](https://render.com), create an account, and choose **New + > Blueprint**.
3. Connect the GitHub repository and select its branch (normally `main`).
4. Review the service named `roman-road-network` and click **Apply**.
5. Render installs `requirements.txt`, starts Gunicorn, and provides a URL such as `https://roman-road-network.onrender.com`.
6. Open the URL and check `/`, `/map`, `/analysis`, `/clustering`, `/cities`, and `/methodology`.

The blueprint sets `FLASK_CONFIG=app.config.ProductionConfig`, disables debug mode, generates a `SECRET_KEY`, and uses `/` as the health check. Do not commit the real `.env` file or a production secret.

## Local production-like check

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
FLASK_CONFIG=app.config.ProductionConfig FLASK_DEBUG=0 gunicorn --bind 127.0.0.1:5000 run:app
```

Then open `http://127.0.0.1:5000`. Stop the server with `Ctrl+C`.

For normal development, use:

```bash
source .venv/bin/activate
FLASK_DEBUG=1 python run.py
```

## Updating the live site

```bash
git add .
git commit -m "Prepare dashboard for deployment"
git push origin main
```

Render automatically redeploys after a push to the configured branch. Use the Render logs if the build fails; the most common causes are a missing dependency or a file that was excluded from Git.

## Custom domain

In the Render service, open **Settings > Custom Domains**, add your domain, and follow the displayed DNS instructions. Keep HTTPS enabled and wait for certificate provisioning before testing the domain.

## Data refresh

To update analytical results, run `python scripts/run_pipeline.py` locally, review the generated files, commit the intended files under `data/processed/` and `data/exports/`, then push them. The deployed dashboard reads those files when the new service process starts.
