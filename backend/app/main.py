from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.database.session import init_db, SessionLocal, get_db
from backend.app.database.seed_data import seed_database
from backend.app.models.career import Career
from backend.app.models.skill import Skill
from backend.app.api.api_router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    init_db()
    # Seed initial careers and skills knowledge base if empty
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Explainable AI/ML Career Recommendation Engine with Gemini AI Enrichment for Students",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware setup
# - CORS_ORIGINS env: exact allowed origins (include your Vercel URL in production)
# - regex: local Vite ports + any https://*.vercel.app deployment
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list or ["*"],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https://([\w-]+\.)*vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routers
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def read_root():
    return {
        "project": settings.APP_NAME,
        "version": "1.0.0",
        "status": "online",
        "docs_url": "/docs"
    }


@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)):
    try:
        career_count = db.query(Career).count()
        skill_count = db.query(Skill).count()
        db_status = f"connected (sqlite: {career_count} careers, {skill_count} skills)"
    except Exception:
        db_status = "connected (sqlite: uninitialized)"
    return {
        "status": "healthy",
        "app_env": settings.APP_ENV,
        "database": db_status,
        "gemini_ai_status": "enabled" if settings.GEMINI_API_KEY else "offline_fallback_mode"
    }

