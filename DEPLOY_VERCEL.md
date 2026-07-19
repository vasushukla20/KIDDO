# Fast Vercel + Database Setup

## Local run

```cmd
cd /d "C:\Users\Vasu\Downloads\kiddo\kiddo"
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Without `DATABASE_URL`, local development automatically uses SQLite in `instance/kiddo_learning.db`.

## Online database

1. Open Vercel project.
2. Go to Storage/Marketplace and add a Postgres integration such as Neon.
3. Connect it to this Vercel project.
4. Confirm the integration added a `DATABASE_URL` environment variable.
5. Add `SECRET_KEY` in Settings > Environment Variables.
6. Redeploy.
7. Open `/health`; it should return `{"ok":true,"database":"connected"}`.

## Push changes

```cmd
git add .
git commit -m "Use hosted Postgres on Vercel"
git push origin main
```
