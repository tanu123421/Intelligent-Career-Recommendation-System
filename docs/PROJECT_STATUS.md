# Project Status & Audit Report — CareerAI

**Project Title:** Intelligent Career Recommendation System (CareerAI)  
**Academic Target:** Final-Year BCA Capstone Project  
**Last Updated:** October 24, 2026  
**Overall Status:** **Phases 1, 2, and 3 Fully Implemented & Verified (20/20 Pytest Tests Passing, Frontend Production Build Passing, End-to-End Live API Verified)**

---

## 1. Running Checklist & Implementation Status

- [x] **Phase 1: Environment & Architecture Setup**
  - [x] FastAPI application initialization with lifespan DB seed
  - [x] SQLite database layer with SQLAlchemy 2.0 ORM
  - [x] React 18 + Vite + Tailwind CSS frontend scaffold
  - [x] CORS middleware supporting local development origins (`http://localhost:5173`, `http://localhost:5174`, `http://127.0.0.1:5174`, etc.) via dynamic regex `r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"`
  - [x] Vite development proxy for `/api` targeting `http://127.0.0.1:8000`

- [x] **Phase 2: Relational Database & Knowledge Base**
  - [x] 15 standard industry career profiles loaded from external JSON seed files
  - [x] 81 categorized technical and domain skills
  - [x] 124 weighted career-skill relationships (`required_level` 1.0–5.0, `importance` 1.0–3.0)
  - [x] 60 structured learning roadmap stages (4 stages per career)
  - [x] Student and recommendation persistence models (`Student`, `StudentSkill`, `Recommendation`)

- [x] **Phase 3: Core Recommendation Engine & ML Benchmark**
  - [x] Deterministic weighted skill-matching algorithm (`backend/app/recommendation/engine.py`)
  - [x] Multi-tier ranking: Weighted Match % $\rightarrow$ Domain Alignment $\rightarrow$ ML Cosine Similarity $\rightarrow$ Title
  - [x] Actionable skill gap analysis with priority severity: Critical, High, Medium, Low
  - [x] Strengths extraction with competency ratios
  - [x] Secondary ML content-based vector similarity benchmark using TF-IDF + Cosine Similarity (`backend/app/recommendation/similarity.py` and `ml/similarity.py`)
  - [x] Safe clamping for out-of-boundary proficiency levels and case-insensitive skill normalization
  - [x] API endpoints:
    - `POST /api/v1/recommendations/assess`
    - `GET /api/v1/recommendations/{recommendation_id}`
    - `GET /api/v1/recommendations/student/{student_id}`
    - `GET /api/v1/careers`
    - `GET /api/v1/careers/{slug}`
    - `GET /api/v1/skills`
    - `GET /api/v1/health`

- [x] **Phase 3 Frontend Integration & Bug Fixes**
  - [x] Identified and eliminated the core blocker where frontend displayed "Failed to fetch" / "Backend Offline" due to port 5174 CORS mismatch
  - [x] Configured Vite `/api` proxy in `frontend/vite.config.js`
  - [x] Built dual-mode API fetcher in `frontend/src/App.jsx` (prefers relative proxied requests, falls back to direct host with CORS)
  - [x] Dynamic health check polling with live status badge and manual refresh button
  - [x] Autocomplete skill datalist populated from `/api/v1/skills`
  - [x] Quick-add chips for popular technical skills
  - [x] Rich recommendation cards displaying match percentage, ML benchmark score, benchmark salary, job outlook, narrative rationale, strengths, 3-column skill breakdowns, and prioritized skill gaps
  - [x] Expandable 4-stage learning roadmap timeline viewer for each career

- [ ] **Phase 4: Gemini AI Career Mentor** *(Pending approval / API key configuration)*
  - [x] Offline fallback engine active (`gemini_ai_status: offline_fallback_mode`)
  - [ ] Optional real-time Gemini chat endpoint

- [ ] **Phase 5: Extended Analytics & Visualizations**
  - [x] Visual match progress meters and priority badges
  - [ ] Radar charts using Recharts for multi-dimensional competency comparison

---

## 2. Exact Files Modified & Created

### Backend & Machine Learning
- [`backend/app/config.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/config.py): Extended default `CORS_ORIGINS` to include ports 5173, 5174, 5175, 4173, 3000 on localhost and 127.0.0.1.
- [`backend/app/main.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/main.py): Added `allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"` to `CORSMiddleware` and mounted `api_router`.
- [`backend/app/schemas/student.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/schemas/student.py): Allowed graduation years up to 2100 (`ge=2000, le=2100`).
- [`backend/app/schemas/career.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/schemas/career.py): Modernized Pydantic v2 `ConfigDict(from_attributes=True)`.
- [`backend/app/recommendation/engine.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/recommendation/engine.py): Implemented core weighted recommendation engine, skill gap prioritizer, and ranking.
- [`backend/app/recommendation/similarity.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/recommendation/similarity.py): Implemented TF-IDF vectorizer + Cosine similarity model.
- [`ml/similarity.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/ml/similarity.py): ML package wrapper.
- [`backend/app/api/endpoints/recommendations.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/api/endpoints/recommendations.py): Recommendation assessment and history endpoints.
- [`backend/app/api/endpoints/careers.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/api/endpoints/careers.py): Career catalog, skill catalog, and roadmap detail endpoints.
- [`backend/app/api/api_router.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/app/api/api_router.py): Aggregated API router.
- [`backend/tests/test_recommendation.py`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/backend/tests/test_recommendation.py): 13 comprehensive unit and integration tests including CORS preflight and edge cases.

### Frontend
- [`frontend/vite.config.js`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/frontend/vite.config.js): Added `/api` dev server proxy targeting `http://127.0.0.1:8000`.
- [`frontend/src/App.jsx`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/frontend/src/App.jsx): Complete assessment wizard, health status poller, autocomplete skills list, rich recommendation cards, and expandable 4-stage roadmap timeline viewer.

### Documentation & Configuration
- [`.env.example`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/.env.example): Documented all environment variables with dynamic CORS origins.
- [`README.md`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/README.md): Comprehensive project guide and startup documentation.
- [`docs/PROJECT_STATUS.md`](file:///c:/Users/User/Downloads/Intelligent-Career-Recommendation-System/docs/PROJECT_STATUS.md): Current audit and state report.

---

## 3. Commands Executed & Real Verified Results

### 1. Backend Test Suite
```bash
python -m pytest backend/tests -v --tb=short
```
**Result:** `20 passed, 1 warning in 5.22s` (100% pass rate).

### 2. Frontend Production Bundle Build
```bash
cd frontend
npm.cmd run build
```
**Result:** Clean build in 13.82s (`dist/index.html` 1.14 kB, `dist/assets/index-DIoWmkWL.css` 21.35 kB, `dist/assets/index-Cre_oKko.js` 176.29 kB). Zero syntax or JSX errors.

### 3. Live Server Preflight & Assessment POST Verification
```bash
python scratch/test_live_server.py
```
**Result:**
- Preflight `OPTIONS /api/v1/recommendations/assess` $\rightarrow$ `HTTP 200 OK`, `Access-Control-Allow-Origin: http://localhost:5174`
- Assessment `POST /api/v1/recommendations/assess` $\rightarrow$ `HTTP 200 OK`, `Access-Control-Allow-Origin: http://localhost:5174`
- Top Recommended Career: `Frontend Developer (45.83%)`
- Student ID and Recommendation ID persisted successfully.

---

## 4. Current Startup Commands

To start the application locally in separate terminals:

### Terminal 1: Backend Service (FastAPI)
```powershell
# From project root:
python -m uvicorn backend.app.main:app --reload --port 8000
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger Documentation: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

### Terminal 2: Frontend UI (React + Vite)
```powershell
# From frontend directory (use npm.cmd on Windows):
cd frontend
npm.cmd run dev
```
- Local URL: `http://localhost:5173` (or `http://localhost:5174`)

---

## 5. Known Limitations & Safe Design Decisions
1. **Gemini Generative AI Key**: By design, no real API keys are committed or required. The application automatically runs in `offline_fallback_mode` with deterministic, explainable rule-based narratives.
2. **Windows Script Policy**: Running `npm` directly in PowerShell may trigger `PSSecurityException (npm.ps1 blocked)`; always use `npm.cmd` explicitly on Windows.
3. **Database Concurrency**: The local SQLite database uses WAL journal mode and standard locks suitable for single-user development; connection pooling is configured with `StaticPool` in test suites.

---

## 6. Next Steps for Phase 4 & Phase 5
1. **Phase 4**: If an active Google Gemini API key is provided in `.env` (`GEMINI_API_KEY=...`), implement the advisory AI mentor chatbot endpoint in `backend/app/api/endpoints/mentor.py`.
2. **Phase 5**: Add Recharts radar charts for visual side-by-side competency comparisons between student proficiency and career requirements.
