Quick start (local):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# copy and edit .env.example -> .env
uvicorn main:app --reload
```

## Deploying on Render

Use these settings for a Render Web Service:

- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

Do not use `--reload` on Render. `--reload` is for local development and can cause port detection issues.
