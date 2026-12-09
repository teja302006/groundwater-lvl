# Groundwater Level Estimation

## Local
- Backend: `cd backend && python -m venv venv && .\venv\Scripts\Activate.ps1 && pip install -r requirements.txt && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- Frontend: `cd frontend && npm install && npm run dev`

## Deploy (this repo)
- **GitHub Pages (frontend):** https://teja302006.github.io/groundwater-lvl/
  - Set repo Settings > Pages > Source: GitHub Actions.
  - Set repo Settings > Secrets and variables > Actions > Variables: `VITE_API_URL` = your Render backend URL (e.g. `https://groundwater-lvl-api.onrender.com`).
- **Render (backend):** create Web Service from this repo (Blueprint `render.yaml` or manual).
  - Build: `pip install -r backend/requirements.txt`
  - Start: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Env: `CORS_ORIGINS=https://teja302006.github.io,https://<your-vercel>.vercel.app`
- **Vercel (frontend, optional):** import repo, root `frontend`, build `npm run build`, output `dist`, env `VITE_API_URL=<Render backend URL>`.

Live app link (GitHub Pages, after Actions deploy): https://teja302006.github.io/groundwater-lvl/
