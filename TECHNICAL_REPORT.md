## Medical Feedback Analysis Platform — Technical Report

This document describes the system in depth: end-to-end flow, modules, functions/methods, database schema, Socket.IO behaviour, auth and roles, and error handling. Use this for code reviews or stakeholder briefings.


### 1) Runtime and Composition
- Entrypoint: `app/main.py`
  - `lifespan(app)`: runs on startup/shutdown, initializes database (`init_db()`), optionally opens browser; seeds first admin if `ADMIN_EMAIL`/`ADMIN_PASSWORD` are provided and no users exist.
  - `app`: FastAPI instance (docs at `/docs`)
  - `asgi_app = socketio.ASGIApp(sio, app)`: wraps FastAPI with Socket.IO server for real-time events.
  - Static frontend: serves `frontend/index.html` at `/`; assets from `/static`; staff login at `/staff`.
  - Health check: `GET /health`.


### 2) Data Models (SQLAlchemy)
- `app/models/feedback.py` — table `feedback`
  - Columns: `id`, `patient_name`, `visit_date`, `department`, `doctor_name`, `feedback_text`, `rating` (1–5), `status` (pending_analysis/reviewed/in_progress/resolved), `created_at`, `updated_at`.
  - Relationships: `analysis` (1-1), `actions` (1-many).

- `app/models/analysis.py` — table `analysis`
  - FK: `feedback_id` (unique).
  - AI results: `sentiment`, `confidence_score`, `emotions` (JSON), `urgency`, `urgency_reason`, `urgency_flags` (JSON), `primary_category`, `subcategories` (JSON), `medical_concerns` (JSON), `actionable_insights`, `key_points` (JSON), `analyzed_at` (optional string).

- `app/models/actions.py` — table `actions`
  - Staff actions: `status`, `staff_note`, `assigned_department`, `created_at`, `updated_at`.

- `app/models/user.py` — table `users`
  - Auth: `email` (unique), `password_hash` (bcrypt), `role` (admin/staff), timestamps.


### 3) Database and Sessions
- `app/db.py`
  - Env: `DATABASE_URL` (asyncpg). Default local Postgres.
  - `engine = create_async_engine(...)`
  - `AsyncSessionLocal = async_sessionmaker(...)`
  - `Base = declarative_base()`
  - `get_db()`: yields an `AsyncSession`
  - `init_db()`: `Base.metadata.create_all`


### 4) Authentication and Roles
- `app/services/auth_service.py`
  - Password hashing: `passlib` (bcrypt)
  - JWT: `jose` (HS256) with `SECRET_KEY`
  - `create_access_token`, `create_refresh_token`
  - User lookups: `get_user_by_email`, `get_user_count`, `create_user`
  - Bootstrap: `ensure_admin_user(db, ADMIN_EMAIL, ADMIN_PASSWORD)` (creates first admin if DB is empty)

- `app/deps.py`
  - `get_current_user`: validates `Authorization: Bearer <token>` and loads `User`
  - `require_role('admin'|'staff')`: decorator-style dependency for role checking
  - `get_current_user_optional`: returns `User | None` for routes allowing anonymous bootstrap

- `app/routers/auth.py`
  - `POST /auth/register` — If no users yet: open registration; otherwise requires admin token
  - `POST /auth/login` — Verifies password, returns `access_token`, `refresh_token`, `role`
  - `GET /auth/me` — Returns current user info


### 5) Feedback and Analytics (Service Layer)
- `app/services/feedback_service.py`
  - `create_feedback(db, ...) -> Feedback` — Inserts feedback (status `pending_analysis`)
  - `get_feedback_by_id(db, id) -> Feedback | None` — Loads with `analysis` and `actions`
  - `get_all_feedback(...) -> (list[Feedback], total)` — SQL filters (department/date/status), eager-loads `analysis`, in-memory filters (priority/sentiment/category), pagination
  - `analyze_feedback_async(db, feedback_id) -> Analysis | None`
    - Loads feedback; skip if already analyzed
    - Calls `gemini_service.analyze_feedback_with_retry(...)`
    - On success: creates `Analysis`, sets `feedback.status="reviewed"`
  - `update_feedback_status(db, feedback_id, status, staff_note, assigned_department)` — Updates feedback status and creates `Action`
  - `get_analytics_summary(db)` — Totals, sentiment breakdown, avg ratings by department, top issues
  - `get_analytics_trends(db, days)` — Sentiment and category trends, department performance

- `app/services/gemini_service.py`
  - Configures Google Gemini: prefers `gemini-2.5-flash`, falls back to `gemini-1.5-flash` then `gemini-pro`
  - `analyze_feedback(...)` — Builds structured prompt, calls `model.generate_content(prompt)` in executor, parses LLM output via `helpers`
  - `analyze_feedback_with_retry(..., max_retries=3)` — Exponential backoff on transient errors
  - Error handling: returns dict with `error` and optional `retry`


### 6) Feedback and Analytics (API Layer)
- `app/routers/feedback.py` (prefix `/feedback`)
  - `POST ""` — public submit; creates Feedback; emits `new_feedback`; schedules background AI
  - `GET "/all"` — staff/admin only; filters (department/date/priority/sentiment/category/status); `?format=csv` for export
  - `GET "/urgent"` — staff/admin only; list critical feedback
  - `GET "/{id}"` — staff/admin only; single feedback with `analysis` and `actions`
  - `POST "/{id}/update"` — staff/admin only; updates status and adds an `Action`

- `app/routers/analytics.py` (prefix `/analytics`)
  - `GET "/summary"` — staff/admin only; totals, sentiment breakdown, department ratings, top issues
  - `GET "/trends"` — staff/admin only; sentiment/category trends; department performance


### 7) Real-time (Socket.IO)
- `app/sockets/events.py`
  - Server: `sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins="*")`
  - Staff-only room: `STAFF_ROOM`; uses JWT role at connect time
  - Connect:
    - Expects `{ auth: { token: "Bearer <jwt>" } }` from client
    - Decodes token using `SECRET_KEY` and allows only `admin|staff`; unauthorized sockets are disconnected
  - Broadcast functions (emit to `STAFF_ROOM` only):
    - `emit_new_feedback(feedback)` — sends preview on create
    - `emit_urgent_alert(feedback, analysis)` — critical events
    - `emit_analysis_complete(feedback_id, analysis)` — when AI stored
    - `emit_dashboard_stats_update(stats)` — for any later dashboard refresh needs


### 8) Frontend (Public + Staff UI; same page with role-based UI)
- `frontend/index.html`, `frontend/app.js`, `frontend/styles.css`
  - Same-origin calls: `API_BASE = window.location.origin`
  - Role-based UI:
    - No token: shows only “Submit Feedback” tab (patient form). Staff tabs hidden.
    - With token: hides patient form; shows Dashboard, Urgent, Analytics.
  - Header auth controls:
    - If no token: “Staff Login” button linking to `/staff`
    - If token: “Logout” button clears token and redirects to `/staff`
  - Socket.IO:
    - Connects with `auth: { token: "Bearer <token>" }` for staff only
  - Data flows:
    - Submit form → `POST /feedback` (public) → shows confirmation
    - Dashboard: `GET /feedback/all` (token required), with filters
    - Urgent: `GET /feedback/urgent` (token required)
    - Analytics: `GET /analytics/*` (token required)
    - View detail: `GET /feedback/{id}` (token required)
    - Update action: `POST /feedback/{id}/update` (token required)
  - 401 handling: any 401 auto-redirects to `/staff`

- `frontend/staff_login.html`
  - Small login form calling `POST /auth/login`
  - Saves `access_token` and `role` in `localStorage`
  - Redirects to `/` after successful login


### 9) Prompt Engineering and Helpers
- `app/utils/prompts.py`
  - `FEEDBACK_ANALYSIS_PROMPT` — Forces strict JSON with required fields:
    - `sentiment`, `confidence_score`, `emotions`
    - `urgency { level, reason, flags }`
    - `categories { primary, subcategories }`
    - `medical_concerns { symptoms, complications, treatment_side_effects, medication_issues }`
    - `actionable_insights`, `key_points`
  - `get_analysis_prompt(...)` — Formats context from feedback details

- `app/utils/helpers.py`
  - `parse_json_safely` — removes code fences; returns dict or None
  - Extractors: `extract_urgency_level/Reason/Flags`, `extract_categories`, `extract_medical_concerns`
  - Validation: `validate_rating`
  - Utilities: `format_datetime`, `is_critical_urgency`, `format_error_response`


### 10) End-to-End Flow (Patient → Staff)
1) Patient submits feedback (`POST /feedback`) → `FeedbackService.create_feedback`
2) Emits `new_feedback` to staff room
3) Background task `analyze_feedback_background`:
   - `FeedbackService.analyze_feedback_async`
   - `gemini_service.analyze_feedback_with_retry` → returns normalized dict
   - Stores `Analysis`, sets feedback to `reviewed`
   - Emits `analysis_complete`
   - If `urgency == "critical"`, emits `urgent_alert`
4) Staff dashboard receives Socket.IO events and refreshes data
5) Staff updates status/notes/assignment via `POST /feedback/{id}/update` → records `Action`


### 11) Error Handling and Logging
- API routes catch exceptions and return 500 with a message
- Gemini errors propagate as structured `{ "error": "...", "retry": bool }`
- JSON parsing failures are handled gracefully with helpful logs
- Socket.IO rejects unauthorized connections early (no broadcast leakage)


### 12) Security Considerations
- Current:
  - JWT auth with roles for admin features
  - Staff sockets require valid token; patient sockets blocked
  - CORS is permissive for dev; restrict in production
- Recommended for production:
  - Restrict CORS to specific origins
  - Rate limit on `POST /feedback` and auth routes
  - Use HTTPS via reverse proxy (Nginx/Caddy)
  - Secure secrets in platform (do not deploy `.env` file)
  - Add Alembic migrations; non-root DB user; detailed audit logging


### 13) Deployment Notes
- Frontend uses `window.location.origin` for API base (works on any domain)
- Set environment variables in hosting platform (don’t deploy `.env`):
  - `SECRET_KEY`, `GOOGLE_API_KEY`, `DATABASE_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `AUTO_OPEN_BROWSER=0`, `PORT=8000`
- Start command: `uvicorn app.main:asgi_app --host 0.0.0.0 --port 8000`


### 14) Quick File Map
- Application: `app/main.py`
- DB: `app/db.py`
- Models: `app/models/*.py`
- Routers: `app/routers/*.py`
- Services: `app/services/*.py`
- Sockets: `app/sockets/events.py`
- Utils: `app/utils/*.py`
- Frontend: `frontend/index.html`, `frontend/app.js`, `frontend/styles.css`, `frontend/staff_login.html`


