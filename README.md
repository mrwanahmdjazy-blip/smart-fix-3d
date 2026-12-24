# SMART FIX 3D

AI-assisted diagnostic platform with interactive 3D inspection of devices, free for every account. Built as a real full-stack application: React + TypeScript + Vite + Three.js (React Three Fiber) on the frontend, FastAPI + SQLAlchemy on the backend, and real Google Gemini vision inference.

> The 3D assets are original **representative educational models**, not manufacturer CAD. Internal layout can differ from a physical device. The app labels this in the UI and in reports.

## What is in this release

- **Obsidian Titanium + Emerald + Lime** visual identity (`#111714`, `#171F19`, `#202923`, `#29352D`, primary `#A3E635`, secondary `#38B98A`), Inter for English and IBM Plex Sans Arabic for Arabic, automatic RTL/LTR.
- **14 screens**: landing/auth, dashboard, New Diagnosis, AI Assistant, 3D Laboratory, Device Library, Diagnostic History & compare, Knowledge Center, Profile, Settings, Admin, shared public report.
- **4 detailed procedural GLB assets** (100,422 triangles total, 49 named component nodes, all mapped to database components):
  | Asset | Triangles | Size | Components |
  |---|---|---|---|
  | `smartphone.glb` | 28,516 | 510 KB | 10 |
  | `laptop.glb` | 22,716 | 412 KB | 15 |
  | `car.glb` | 36,822 | 661 KB | 13 |
  | `refrigerator.glb` | 12,368 | 227 KB | 11 |
- **Rendered previews** for every category at `/static/previews/{slug}.png`, generated from the shipped GLB geometry by `scripts/render_previews.py`.
- Real AI diagnostics (Google Gemini API `generateContent`, strict JSON response schema, vision input, follow-up questions, RAG references), with clear `503 AI_NOT_CONFIGURED` when no key is set — no fake answers.
- AI assistant that also knows the app itself (pages, 3D lab modes, privacy, bug reporting) and the full supported model catalog.
- **Report a Problem** page (`/report-problem`): users send bug reports, suggestions or other feedback with the current page attached; admins review and update status/notes in the Admin Console.
- **Free access**: every page and tool is available to every registered account with no trial, subscription, card or payment.
- Safety classifier (high voltage, lithium batteries, brakes/steering, refrigerants, high temperature, dangerous mechanics) that sanitizes hazardous DIY instructions in English and Arabic.

## Repository layout

```
smart-fix-3d/
├── .env.example                 # every environment variable (copy to .env)
├── README.md
├── backend/
│   ├── app/                     # FastAPI app: routers, models, services, seed data
│   ├── migrations/001_initial.sql  # PostgreSQL schema + indexes + RLS policies
│   ├── scripts/
│   │   ├── generate_models.py   # builds the 4 GLB assets + asset_manifest.json
│   │   ├── model_kit.py         # geometry toolkit (plates, lofts, tubes, materials)
│   │   ├── build_phone.py · build_laptop.py · build_car.py · build_fridge.py
│   │   ├── render_previews.py   # software-rasterized preview PNGs from the GLBs
│   │   ├── export_postgres_schema.py
│   │   └── smoke_http.py        # live HTTP smoke test
│   ├── static/models/*.glb      # generated 3D assets
│   ├── static/previews/*.png    # generated category previews
│   ├── tests/                   # pytest suite + test-double provider (tests only)
│   └── requirements.txt
└── frontend/
    ├── src/pages, components, viewer/Viewer3D.tsx, i18n.tsx, styles.css
    └── package.json
```

## Quick start (local)

Prerequisites: Python 3.12+, Node 20+ or Bun, a modern browser with WebGL.

```bash
# 1. Backend
cd smart-fix-3d/backend
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt     # Windows
# source .venv/bin/activate && pip install -r requirements.txt  # Linux/macOS
cp ../.env.example .env        # set JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD; add the AI key when available
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend (second terminal)
cd smart-fix-3d/frontend
bun install        # or: npm install
bun run dev --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`. Tables are created and seeded on startup (catalog, components, knowledge, admin from env). Register a normal account — every feature is free.

### Share on the local network (same Wi-Fi/router)

1. Start the backend on `127.0.0.1:8000` as above (it stays private; the frontend proxies `/api` and `/static` to it).
2. Find your computer's LAN IP (`ipconfig`, e.g. `192.168.0.110`) and run `bun run dev:lan` (or `npm run dev:lan` from `frontend/`). The `dev:lan` script binds `0.0.0.0:5173`, so it works on every network interface. Keep that terminal open while others use the site.
3. Allow port 5173 through Windows Firewall for the local subnet only:
   `netsh advfirewall firewall add rule name="SMART FIX 3D LAN (5173)" dir=in action=allow protocol=TCP localport=5173 remoteip=LocalSubnet profile=any`
4. Other devices on the same network open `http://<LAN_IP>:5173`.

Anyone on that network can open the site and register an account, so change the default admin password before sharing. The site is served over plain HTTP; share it only on a network you trust.

Production frontend build: `bun run build` (runs `tsc --noEmit` then Vite). Serve `frontend/dist` from a static host and proxy `/api` and `/static` to the backend.

## GitHub Pages (interface only)

The built frontend is published from the `gh-pages` branch at <https://mrwanahmdjazy-blip.github.io/smart-fix-3d/>.

GitHub Pages serves static files only, so the FastAPI backend does not run there. Sign in, AI diagnosis, history and uploads need the backend; set `VITE_API_BASE_URL` to the public backend URL (ending in `/api/v1`) when building for Pages.

Rebuild and publish the frontend:

```bash
cd frontend
bun install
bun run typecheck
bun x vite build --base=/smart-fix-3d/
cp dist/index.html dist/404.html && touch dist/.nojekyll
# commit the contents of dist/ to the gh-pages branch
```

## Environment variables (see `.env.example`)

| Variable | Purpose |
|---|---|
| `ENV`, `FRONTEND_URL`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES` | Core auth/CORS settings. Use a long random `JWT_SECRET`. |
| `DATA_ENCRYPTION_KEY` | Key material for AES-256-GCM encryption of sensitive database fields (diagnosis text, bug reports, saved-device notes, profile name/country). Passwords use Argon2id hashes. Without this key the backend derives one from `JWT_SECRET`, or creates `backend/.data_encryption_key`. Set a long random value in production and keep backups of it: data cannot be read without it. |
| `DATABASE_URL` | Default SQLite file; for PostgreSQL use `postgresql+psycopg://user:pass@host:5432/smartfix`. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Optional first admin bootstrap. |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_BASE_URL`, `AI_TIMEOUT_SECONDS` | AI inference via Google Gemini. Without a key, diagnosis/assistant return HTTP 503 `AI_NOT_CONFIGURED`. |

## AI diagnostic engine

- Server-side Google Gemini API call (`generateContent`) with a strict JSON response schema (`app/services/ai.py`), input/output validation, timeout, usage logging, and safety sanitization.
- App knowledge (`APP_GUIDE` in `app/services/ai.py` plus seeded `smart-fix-3d-app-guide` / `smart-fix-3d-3d-lab-guide` articles) is given to the assistant, together with the live supported-model catalog, so it can answer questions about the app and how to use it.
- Bug reports: `POST /feedback/bug-reports`, `GET /feedback/bug-reports`; admin `GET /admin/bug-reports`, `PATCH /admin/bug-reports/{id}`.
- Images are sent as vision input when the model supports it; the model is instructed never to claim it inspected hidden internals.
- A result is downgraded to `likely`/`uncertain` unless a reliable test supports `confirmed`.
- Unknown component slugs from the model are discarded, so the 3D viewer only highlights mapped components.
- Follow-up questions are generated and stored per diagnostic session.
- Knowledge references come only from the seeded knowledge base; if retrieval is unavailable, a transparent fallback reference is used instead of an invented source.
- To enable real AI, set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`, default `gemini-3.5-flash-lite`). To use another Gemini-compatible endpoint, set `GEMINI_BASE_URL`.

## Access

- SMART FIX 3D is free. Every page and tool is available to every registered account with no trial, subscription, card or payment.

## Database and migrations

- Local default: SQLite (`backend/smartfix.db`). Production: any PostgreSQL instance (Supabase, RDS, etc.).
- PostgreSQL schema: `backend/migrations/001_initial.sql` (20 tables, indexes, foreign keys, RLS policies for user-owned tables and read-only catalog/knowledge policies). Apply with `psql "$DATABASE_URL" -f migrations/001_initial.sql`. Regenerate with `python scripts/export_postgres_schema.py` after model changes.
- Ownership is enforced in every backend query (users get 404 on other users' diagnostics), independent of RLS. The FastAPI role should be the table owner/service role; browsers never get database credentials.
- Tables: users, profiles, devices, manufacturers, device_models, components, three_d_assets, asset_versions, diagnostics, diagnostic_images, diagnostic_observations, diagnostic_reports, knowledge_articles, knowledge_references, notifications, user_favorites, saved_devices, ai_usage_logs, audit_logs.
- Uploads are stored under `STORAGE_DIR` (default `backend/storage`), validated by MIME and size; protect that directory and back it up.

## 3D assets

### Pipeline

```bash
cd smart-fix-3d/backend
.venv/Scripts/python.exe scripts/generate_models.py    # writes static/models/*.glb + asset_manifest.json
.venv/Scripts/python.exe scripts/render_previews.py    # writes static/previews/*.png
```

Geometry lives in `scripts/model_kit.py` (rounded plates with exact dimensions, lofts, swept tubes, helices, materials) and one builder per category. Coordinates: X right, Y up, Z toward the viewer; units are metres. Each component is one merged mesh per named node so the viewer can inspect, isolate and highlight it.

- Node names must match component slugs in `app/seed_data.py` (the viewer maps meshes by `node_name`/slug).
- The manifest stores nodes, triangle/vertex counts, bytes, SHA-256 and bounds; seeding reads it into `three_d_assets.asset_metadata`.
- Materials in the viewer (`STYLES` in `frontend/src/viewer/Viewer3D.tsx`) keep realistic device colours (titanium, glass, copper, rubber, steel). They are intentionally not tied to the UI palette.
- `render_previews.py` is a small z-buffered software rasterizer that shades the actual GLB triangles, so previews always match the shipped geometry.

### Viewer features

360° orbit/zoom/pan (mouse + touch via OrbitControls), reset camera, fullscreen, four camera presets, mode buttons: Normal, Exploded, Cutaway, X-Ray, Internal, Isolate. Component click selects and highlights it, shows name, function, specs and related components in the side panel; diagnostic suspects get amber highlights, markers and a dashed path only when the slug maps to a real component. Loading overlay, error boundary, GPU disposal on unmount, reduced-motion support.

### Adding or replacing an asset

1. Create a GLB whose mesh/node names match component slugs (or add components to `seed_data.py` first).
2. Place it in `backend/static/models/<slug>.glb` and update `asset_manifest.json` (nodes/polygons/sha256), or upload through Admin → 3D assets (creates a new asset version).
3. Re-run `render_previews.py` if you want matching category previews.
4. Existing databases keep their stored metadata; update `three_d_assets.asset_metadata` / `asset_versions` or reseed.

## API overview

All routes are under `/api/v1`:

- `POST /auth/register`, `/auth/login`, `/auth/refresh`, `GET /auth/me`
- `GET /catalog/categories`, `GET /catalog/models/{id}`
- `POST /diagnostics/analyze`, `GET /diagnostics`, `GET /diagnostics/{id}`, `DELETE /diagnostics/{id}`, `POST /diagnostics/{id}/screenshots`, `GET /diagnostics/{id}/export?format=pdf|json`, `POST/DELETE /diagnostics/{id}/share`
- `GET /shared/{token}` (public read-only report)
- `GET /knowledge`, `GET /knowledge/{slug}`, `POST /assistant/chat`
- `POST /feedback/bug-reports`, `GET /feedback/bug-reports`; admin `GET /admin/bug-reports`, `PATCH /admin/bug-reports/{id}`
- `GET /account/overview`, `/account/notifications`, `/account/favorites`, `/account/saved-devices`, `/account/export`, profile/settings/delete
- `GET /admin/overview`, users, knowledge, assets, bug reports (admin role only)

The interactive API docs are disabled; `/api/docs` and `/api/openapi.json` return 404.

## Tests

```bash
cd smart-fix-3d/backend
.venv/Scripts/python.exe -m pytest tests -q          # 15 tests: core + admin/account
.venv/Scripts/python.exe scripts/smoke_http.py       # live HTTP smoke test (backend must be running)
```

Covered: registration/free account/no subscription, duplicate email, wrong password, removed billing endpoints 404, analyze 503 setup gating, unsupported model 404, free access to history/export/notifications, mocked-AI diagnosis flow (confirmed downgrade, confidence clamp, bogus component filtering, hazard sanitization, fallback references), screenshot upload, PDF en/ar, history/detail, cross-user isolation, share/revoke, delete, admin RBAC, profile/favorites/export/delete, safety rules.

`tests/mock_provider_server.py` is a **test-only** fake Gemini endpoint on port 8010 used for manual UI checks when real keys are absent. Never point a production `.env` at it.

## Verification status

- Backend pytest: 15 passed. Live smoke script: run it against the local server.
- Frontend production build: `tsc --noEmit` clean, Vite build succeeds.
- Browser check (local Chromium): new theme renders on login and dashboard; category previews load with HTTP 200 (no 404s); 3D Laboratory loads the new smartphone GLB (28,516 triangles, asset v1.1.0), exploded mode separates internals, and the sedan model loads (36,822 triangles).
- Not verified without credentials: real Gemini AI responses (return 503 `AI_NOT_CONFIGURED` until `GEMINI_API_KEY` is set).
- Device materials were checked visually via rendered previews; mobile layouts were verified by CSS breakpoints, not re-screenshotted on physical devices.

## Deployment notes

1. Provision PostgreSQL, apply `backend/migrations/001_initial.sql`, set `DATABASE_URL`.
2. Set a strong `JWT_SECRET`, a separate `DATA_ENCRYPTION_KEY`, `ADMIN_EMAIL`/`ADMIN_PASSWORD`, `FRONTEND_URL` (HTTPS), and persistent `STORAGE_DIR`.
3. Run the backend behind HTTPS (uvicorn/gunicorn workers), serve `frontend/dist` via a static host or CDN, proxy `/api` and `/static`.
4. Add `GEMINI_API_KEY`.
5. Configure backups for the database and `STORAGE_DIR`, log rotation, and rate limits at the proxy; the backend also rate-limits auth and AI endpoints.

## Safety

SMART FIX 3D is an educational diagnostic assistant, not a replacement for a certified technician. For high-voltage systems, damaged lithium batteries, brakes, steering, gas appliances, refrigerants and hazardous mechanics it does not provide DIY repair procedures; it recommends qualified professionals. Reports never claim physical testing.
