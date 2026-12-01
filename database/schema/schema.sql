-- ============================================================
-- Intelligent Career Recommendation System
-- Relational Database DDL Schema (SQLite & PostgreSQL Compatible)
-- ============================================================

-- 1. Skills Table
CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL,
    description TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_skills_name ON skills(name);
CREATE INDEX IF NOT EXISTS idx_skills_category ON skills(category);

-- 2. Careers Table
CREATE TABLE IF NOT EXISTS careers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug VARCHAR(100) NOT NULL UNIQUE,
    title VARCHAR(150) NOT NULL,
    category VARCHAR(100) NOT NULL,
    short_description TEXT NOT NULL,
    full_description TEXT NOT NULL,
    salary_range VARCHAR(120) NOT NULL,
    job_outlook VARCHAR(120) NOT NULL,
    primary_domains TEXT DEFAULT '[]', -- JSON array of strings
    is_active BOOLEAN DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_careers_slug ON careers(slug);
CREATE INDEX IF NOT EXISTS idx_careers_category ON careers(category);

-- 3. Career Skills Mapping Table (Many-to-Many with attributes)
CREATE TABLE IF NOT EXISTS career_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER NOT NULL REFERENCES careers(id) ON DELETE CASCADE,
    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    required_level REAL NOT NULL DEFAULT 3.0, -- Range: 1.0 (Novice) to 5.0 (Expert)
    importance REAL NOT NULL DEFAULT 2.0,     -- Range: 1.0 (Low/Nice-to-have) to 3.0 (Core/Essential)
    is_core BOOLEAN DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_career_skills_career_id ON career_skills(career_id);
CREATE INDEX IF NOT EXISTS idx_career_skills_skill_id ON career_skills(skill_id);

-- 4. Learning Roadmaps Table
CREATE TABLE IF NOT EXISTS learning_roadmaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER NOT NULL REFERENCES careers(id) ON DELETE CASCADE,
    stage_order INTEGER NOT NULL DEFAULT 1,
    stage_title VARCHAR(150) NOT NULL,
    estimated_weeks INTEGER NOT NULL DEFAULT 4,
    topics TEXT DEFAULT '[]',              -- JSON array of strings
    recommended_courses TEXT DEFAULT '[]', -- JSON array of strings
    hands_on_projects TEXT DEFAULT '[]'   -- JSON array of strings
);
CREATE INDEX IF NOT EXISTS idx_learning_roadmaps_career ON learning_roadmaps(career_id);

-- 5. Students Table
CREATE TABLE IF NOT EXISTS students (
    id VARCHAR(36) PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    education_level VARCHAR(100) NOT NULL DEFAULT 'BCA',
    graduation_year INTEGER NOT NULL DEFAULT 2026,
    experience_level VARCHAR(50) NOT NULL DEFAULT 'Beginner',
    preferred_domain VARCHAR(100) NOT NULL,
    interests TEXT DEFAULT '[]',           -- JSON array
    projects_summary TEXT DEFAULT '',
    certifications TEXT DEFAULT '[]',      -- JSON array
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 6. Student Skills Table
CREATE TABLE IF NOT EXISTS student_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id VARCHAR(36) NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    proficiency_level REAL NOT NULL DEFAULT 1.0 -- Range: 1.0 to 5.0
);
CREATE INDEX IF NOT EXISTS idx_student_skills_student ON student_skills(student_id);

-- 7. Recommendations Table
CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id VARCHAR(36) NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    top_career_id INTEGER REFERENCES careers(id) ON DELETE SET NULL,
    assessment_data TEXT DEFAULT '{}', -- JSON snapshot of user input
    results_data TEXT DEFAULT '{}',    -- JSON full matching calculation & ranking
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_recommendations_student ON recommendations(student_id);
