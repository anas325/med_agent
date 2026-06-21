# Méridian — Clinical Triage Frontend

A React (Vite) frontend for the Medical Triage Agent API.

## Prerequisites

- Node 18+ (tested on Node 22)
- The backend API running on `http://localhost:8001`:

  ```powershell
  # from the project root
  uv run python api.py
  ```

## Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173.

The dev server proxies all `/api/*` calls to the backend at
`http://localhost:8001` (see `vite.config.js`), so no CORS configuration or
`.env` is required for local development. The backend also whitelists the Vite
origin via CORS as a fallback.

## How it maps to the backend

| Step              | UI                | API call                              |
|-------------------|-------------------|---------------------------------------|
| Start             | Intro screen      | `POST /sessions/start` → `POST /consultation/start` |
| Interview (×5)    | Chat thread       | `POST /consultation/resume`           |
| Physician review  | Synthesis panels  | `POST /consultation/resume` (`APPROVED` or notes) |
| Report            | Embedded report   | `GET /consultation/{thread_id}/report` |

## Production build

```powershell
npm run build      # outputs to dist/
npm run preview    # serve the build locally
```

For a production deployment, point the frontend at the API by serving both
behind the same origin, or add the deployed origin to the backend CORS list.
