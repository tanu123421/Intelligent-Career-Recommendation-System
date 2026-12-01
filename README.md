# Intelligent Career Recommendation System (CareerAI)

An explainable AI/ML-powered career recommendation platform designed for undergraduate and graduate computer science students (BCA / BSc CS / BTech / MCA). The system analyzes a student's skills, proficiency levels, domain interests, and academic background to provide transparent career matches, actionable skill-gap analyses, and customized four-stage learning roadmaps.

---

## Key Features

1. **Deterministic Weighted Skill-Matching Engine**
   - Calculates transparent match percentages using student proficiency (1.0 to 5.0), career skill importance weights (1.0 to 3.0), and required competency levels.
   - 100% reproducible and explainable; avoids black-box hallucinations.
2. **Prioritized Skill-Gap Analysis**
   - Automatically categorizes career competencies into *Fully Matched*, *Partial Alignment*, and *Prerequisites to Learn*.
   - Assigns priority severity (*Critical*, *High*, *Medium*, *Low*) to guide targeted upskilling.
3. **Secondary ML Vector Similarity Benchmark**
   - Integrates TF-IDF vectorization with Cosine Similarity across career documents and student profiles as a content-based benchmark.
4. **Interactive 4-Stage Learning Roadmaps**
   - Provides milestone roadmaps for all 15 industry careers, complete with estimated completion weeks, core topics, recommended courses, and hands-on portfolio projects.
5. **Modern Dark-Themed UI**
   - Responsive React 18 interface styled with Tailwind CSS, Lucide icons, live backend status polling, and skills autocomplete.
6. **Built-in Offline Fallback Architecture**
   - Fully operational without external API keys or cloud dependencies.

---

## Technology Stack

- **Frontend:** React 18, Vite 5, Tailwind CSS 3, Lucide React, Recharts
- **Backend:** Python 3.14 / 3.11+, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy 2.0
- **Database:** SQLite (default for development; compatible with PostgreSQL)
- **Machine Learning:** Scikit-learn, NumPy, Pandas
- **Testing:** Pytest, FastAPI TestClient, AnyIO

---

## Project Structure

```text
Intelligent-Career-Recommendation-System/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── endpoints/
│   │   │   │   ├── careers.py          # Career catalog & roadmap endpoints
│   │   │   │   └── recommendations.py  # Assessment & recommendation endpoints
│   │   │   └── api_router.py           # Unified router under /api/v1
│   │   ├── database/
│   │   │   ├── base.py                 # SQLAlchemy DeclarativeBase
│   │   │   ├── seed_data.py            # Idempotent DB seeder
│   │   │   └── session.py              # DB engine & SessionLocal
│   │   ├── models/                     # SQLAlchemy ORM models
│   │   ├── recommendation/
│   │   │   ├── engine.py               # Core explainable weighted matching engine
│   │   │   └── similarity.py           # TF-IDF + Cosine similarity model
│   │   ├── schemas/                    # Pydantic validation schemas
│   │   ├── config.py                   # App settings & CORS configuration
│   │   └── main.py                     # FastAPI application entrypoint
│   ├── tests/
│   │   ├── test_database.py            # Database & seed data tests
│   │   ├── test_health.py              # Health check endpoint tests
│   │   └── test_recommendation.py      # Core engine, ML, API & CORS tests
│   └── requirements.txt
├── database/
│   ├── schema/
│   │   └── schema.sql                  # Relational DDL schema
│   └── seed/
│       ├── careers.json                # 15 career profiles with roadmaps
│       └── skills.json                 # 81 standardized skills
├── frontend/
│   ├── src/
│   │   ├── App.jsx                     # Assessment wizard & recommendation cards
│   │   ├── index.css                   # Tailwind CSS imports
│   │   └── main.jsx
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js                  # Vite server & /api dev proxy
├── ml/
│   ├── data/                           # Seed datasets mirror
│   └── similarity.py                   # ML module wrapper
├── docs/
│   └── PROJECT_STATUS.md               # Detailed audit and status tracker
└── .env.example                        # Environment template
```

---

## Quickstart Guide

### 1. Prerequisites
- **Python:** 3.10 or higher (Python 3.14 verified)
- **Node.js:** v18 or higher (Node v24 verified)
- **Git**

### 2. Backend Installation & Setup
From the project root directory:

```powershell
# 1. Install backend dependencies
pip install -r backend/requirements.txt

# 2. Run backend tests to verify environment
python -m pytest backend/tests -v --tb=short

# 3. Start the FastAPI backend server
python -m uvicorn backend.app.main:app --reload --port 8000
```
- API is available at: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`
- Health check endpoint: `http://127.0.0.1:8000/api/v1/health`

### 3. Frontend Installation & Setup
In a new terminal window:

```powershell
# Navigate to frontend folder
cd frontend

# Install npm dependencies (use npm.cmd on Windows)
npm.cmd install

# Start the Vite development server
npm.cmd run dev
```
- The frontend will open at: `http://localhost:5173` (or `http://localhost:5174`)

---

## API Documentation & Sample Request

### `POST /api/v1/recommendations/assess`

Submits student assessment data and returns ranked recommendations, skill-gap analysis, and ML benchmark scores.

#### Request Payload Example:
```json
{
  "full_name": "Tanvi Sharma",
  "education_level": "BCA",
  "graduation_year": 2026,
  "experience_level": "Intermediate",
  "preferred_domain": "Data & Artificial Intelligence",
  "interests": ["Machine Learning", "Predictive Modeling", "Python"],
  "projects_summary": "Built student grade predictor and exploratory data analysis dashboard.",
  "certifications": ["Python for Data Science", "SQL Fundamentals"],
  "skills": [
    {"skill_name": "Python", "proficiency_level": 4.5},
    {"skill_name": "SQL", "proficiency_level": 4.0},
    {"skill_name": "Pandas", "proficiency_level": 4.0},
    {"skill_name": "NumPy", "proficiency_level": 3.5},
    {"skill_name": "Scikit-learn", "proficiency_level": 3.5},
    {"skill_name": "Data Visualization", "proficiency_level": 3.0},
    {"skill_name": "Git", "proficiency_level": 3.0}
  ],
  "top_n": 5
}
```

#### Response Example (Summary):
```json
{
  "student_id": "f64dba51-7c59-410c-87cb-bb56d550ec4d",
  "student_name": "Tanvi Sharma",
  "education_level": "BCA",
  "preferred_domain": "Data & Artificial Intelligence",
  "top_recommendation": {
    "title": "Data Scientist",
    "match_percentage": 66.13,
    "ml_similarity_score": 57.1,
    "salary_range": "₹6,50,000 - ₹18,00,000 / $90,000 - $150,000",
    "job_outlook": "High Demand across Tech, Finance, Healthcare & E-Commerce",
    "explanation": "Competitive candidate profile with high transition potential. Matches 7 of 11 target career competencies (66.1% weighted score)...",
    "strengths": [
      "Python (Proficiency: 4.5/4.5)",
      "SQL (Proficiency: 4.0/4.0)"
    ],
    "skill_gaps": [
      {"skill_name": "Feature Engineering", "gap": 4.0, "priority": "High"},
      {"skill_name": "Matplotlib", "gap": 3.0, "priority": "High"}
    ]
  },
  "recommendations": [ ... ],
  "total_evaluated_careers": 15,
  "engine_type": "Explainable Weighted Matching + ML Cosine Benchmark"
}
```

---

## Troubleshooting & FAQ

1. **"Failed to fetch" or "Backend status: Offline" in frontend:**
   - Make sure the FastAPI backend is running on port 8000 (`python -m uvicorn backend.app.main:app --reload`).
   - If Vite opens on port 5174 instead of 5173, the backend's updated CORS regex automatically authorizes all local ports. The frontend also utilizes the Vite `/api` proxy.
2. **`npm.ps1 cannot be loaded because running scripts is disabled` on Windows:**
   - Use `npm.cmd` explicitly instead of `npm` (e.g. `npm.cmd run dev`, `npm.cmd run build`).
3. **Database Reset / Re-seeding:**
   - The database seeds automatically on startup if empty. To force re-seed, run `seed_database(db, force_reload=True)` via Python or delete `career_recommendation.db` and restart uvicorn.
