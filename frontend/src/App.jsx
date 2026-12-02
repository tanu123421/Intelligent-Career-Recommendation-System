import React, { useEffect, useState, useCallback } from 'react'
import {
  Sparkles,
  ArrowRight,
  LoaderCircle,
  Plus,
  Trash2,
  CheckCircle2,
  AlertCircle,
  BookOpen,
  TrendingUp,
  DollarSign,
  Award,
  Compass,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  Briefcase,
  Layers,
  GraduationCap,
  Bot,
  Calendar,
  Code,
  FileText,
  Send,
  Check,
  MessageSquare
} from 'lucide-react'

// Backend API configuration:
// - Production (Vercel): set VITE_API_URL to the Render backend origin (no trailing /api).
// - Local Vite dev: leave VITE_API_URL unset and use the /api proxy in vite.config.js.
const LOCAL_API_HOST = 'http://127.0.0.1:8000'

function resolveApiBase() {
  const raw = (import.meta.env.VITE_API_URL || '').trim()
  if (!raw) return ''
  // Origin only: strip trailing slash and accidental /api suffix to avoid /api/api/v1/...
  return raw.replace(/\/$/, '').replace(/\/api$/i, '')
}

const API_BASE = resolveApiBase()

function getApiTargetLabel() {
  if (API_BASE) return API_BASE
  if (import.meta.env.DEV) return LOCAL_API_HOST
  return 'VITE_API_URL (not set in this build)'
}

async function apiFetch(path, options = {}) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`

  // Prefer explicit backend URL baked in at build time (Vercel Production / Preview).
  if (API_BASE) {
    return fetch(`${API_BASE}${normalizedPath}`, options)
  }

  // Local development: relative /api path goes through the Vite proxy.
  if (import.meta.env.DEV) {
    try {
      return await fetch(normalizedPath, options)
    } catch {
      return fetch(`${LOCAL_API_HOST}${normalizedPath}`, options)
    }
  }

  // Production build without VITE_API_URL — do not fall back to localhost.
  return fetch(normalizedPath, options)
}

const initialSkills = [
  { skill_name: 'Python', proficiency_level: 3 },
  { skill_name: 'SQL', proficiency_level: 2 },
  { skill_name: 'Pandas', proficiency_level: 2 },
]

const popularSkills = [
  'Python', 'JavaScript', 'React', 'SQL', 'Docker',
  'AWS', 'Git', 'Machine Learning', 'Pandas', 'Node.js',
  'HTML5', 'CSS3', 'Tailwind CSS', 'FastAPI', 'Cybersecurity'
]

const mentorPromptChips = [
  { id: 'explain_match', label: 'Why This Matches Me', icon: Compass },
  { id: 'learning_plan_30_days', label: '30-Day Learning Sprint', icon: Calendar },
  { id: 'project_ideas', label: 'Capstone Project Ideas', icon: Code },
  { id: 'skill_gap_guidance', label: 'Skill Gap Study Sequence', icon: Layers },
  { id: 'interview_prep', label: 'Interview Questions & Tips', icon: Briefcase },
  { id: 'resume_portfolio', label: 'Resume & Portfolio Advice', icon: FileText },
]

export default function App() {
  const [backendStatus, setBackendStatus] = useState('Checking backend...')
  const [backendDetails, setBackendDetails] = useState('')
  const [isHealthy, setIsHealthy] = useState(false)
  const [isCheckingHealth, setIsCheckingHealth] = useState(false)

  // Standard skills fetched from database for autocomplete datalist
  const [availableSkills, setAvailableSkills] = useState([])

  const [form, setForm] = useState({
    full_name: 'Tanvi Sharma',
    education_level: 'BCA',
    graduation_year: 2026,
    experience_level: 'Intermediate',
    preferred_domain: 'Data & Artificial Intelligence',
    interests: 'Machine Learning, Data Science, Python',
    projects_summary: 'Built a student grade predictor and predictive analytics dashboard.',
    certifications: 'Python for Data Science, SQL Fundamentals',
    skills: initialSkills,
    top_n: 5,
  })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  // Roadmaps cache: { [slug]: roadmapStages }
  const [roadmaps, setRoadmaps] = useState({})
  const [loadingRoadmap, setLoadingRoadmap] = useState({})
  const [expandedRoadmap, setExpandedRoadmap] = useState({})

  // Career Mentor states:
  // mentorOpen: { [slug]: boolean }
  // mentorData: { [slug]: MentorResponse }
  // mentorLoading: { [slug]: boolean }
  // mentorError: { [slug]: string }
  // mentorCustomQuery: { [slug]: string }
  // activePromptType: { [slug]: string }
  const [mentorOpen, setMentorOpen] = useState({})
  const [mentorData, setMentorData] = useState({})
  const [mentorLoading, setMentorLoading] = useState({})
  const [mentorError, setMentorError] = useState({})
  const [mentorCustomQuery, setMentorCustomQuery] = useState({})
  const [activePromptType, setActivePromptType] = useState({})

  // Health check function with graceful timeout
  const checkHealth = useCallback(async () => {
    setIsCheckingHealth(true)
    try {
      const controller = new AbortController()
      const timeoutId = setTimeout(() => controller.abort(), 4000)

      const res = await apiFetch('/api/v1/health', { signal: controller.signal })
      clearTimeout(timeoutId)

      if (res.ok) {
        const data = await res.json()
        if (data.status === 'healthy') {
          setBackendStatus('Connected & Healthy')
          setBackendDetails(data.database || 'SQLite Knowledge Base active')
          setIsHealthy(true)
          return
        }
      }
      setBackendStatus('Responding with warning')
      setIsHealthy(false)
    } catch {
      if (import.meta.env.DEV) {
        setBackendStatus('Offline — start the FastAPI backend')
        setBackendDetails('Run: python -m uvicorn backend.app.main:app --reload')
      } else {
        setBackendStatus('Offline — cannot reach backend API')
        setBackendDetails(`Expected API at ${getApiTargetLabel()}. Check VITE_API_URL and Render CORS_ORIGINS.`)
      }
      setIsHealthy(false)
    } finally {
      setIsCheckingHealth(false)
    }
  }, [])

  // Check health on mount and periodically every 8 seconds
  useEffect(() => {
    checkHealth()
    const interval = setInterval(checkHealth, 8000)
    return () => clearInterval(interval)
  }, [checkHealth])

  // Fetch available skills from database for autocomplete datalist
  useEffect(() => {
    apiFetch('/api/v1/skills')
      .then((res) => (res.ok ? res.json() : []))
      .then((skills) => {
        if (Array.isArray(skills)) {
          setAvailableSkills(skills.map((s) => s.name))
        }
      })
      .catch(() => {})
  }, [isHealthy])

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const updateSkill = (index, key, value) => {
    setForm((prev) => ({
      ...prev,
      skills: prev.skills.map((skill, i) =>
        i === index ? { ...skill, [key]: value } : skill
      ),
    }))
  }

  const addSkill = (name = '', level = 1) => {
    setForm((prev) => ({
      ...prev,
      skills: [...prev.skills, { skill_name: name, proficiency_level: level }],
    }))
  }

  const addPopularSkill = (name) => {
    const exists = form.skills.some(
      (s) => s.skill_name.trim().toLowerCase() === name.toLowerCase()
    )
    if (!exists) {
      addSkill(name, 3)
    }
  }

  const removeSkill = (index) => {
    setForm((prev) => ({
      ...prev,
      skills: prev.skills.filter((_, i) => i !== index),
    }))
  }

  const toggleRoadmap = async (slug) => {
    const isCurrentlyExpanded = !!expandedRoadmap[slug]
    setExpandedRoadmap((prev) => ({ ...prev, [slug]: !isCurrentlyExpanded }))

    if (!isCurrentlyExpanded && !roadmaps[slug]) {
      setLoadingRoadmap((prev) => ({ ...prev, [slug]: true }))
      try {
        const res = await apiFetch(`/api/v1/careers/${slug}`)
        if (res.ok) {
          const data = await res.json()
          setRoadmaps((prev) => ({ ...prev, [slug]: data.roadmaps || [] }))
        }
      } catch (err) {
        console.error('Failed to load roadmap:', err)
      } finally {
        setLoadingRoadmap((prev) => ({ ...prev, [slug]: false }))
      }
    }
  }

  // Ask AI Career Mentor
  const askMentor = async (slug, promptType = 'explain_match', customText = '') => {
    setMentorLoading((prev) => ({ ...prev, [slug]: true }))
    setMentorError((prev) => ({ ...prev, [slug]: '' }))
    setActivePromptType((prev) => ({ ...prev, [slug]: promptType }))

    const parseList = (val) => {
      if (Array.isArray(val)) return val.filter(Boolean)
      if (typeof val === 'string') return val.split(',').map((s) => s.trim()).filter(Boolean)
      return []
    }

    const cleanedSkills = form.skills
      .filter((s) => s.skill_name && s.skill_name.trim())
      .map((s) => ({
        skill_name: s.skill_name.trim(),
        proficiency_level: Math.max(1, Math.min(5, Number(s.proficiency_level) || 1)),
      }))

    const payload = {
      career_slug: slug,
      prompt_type: promptType,
      custom_query: customText.trim() || null,
      student_name: form.full_name.trim() || 'Student',
      education_level: form.education_level || 'BCA',
      experience_level: form.experience_level || 'Beginner',
      preferred_domain: form.preferred_domain || '',
      interests: parseList(form.interests),
      projects_summary: (form.projects_summary || '').trim(),
      certifications: parseList(form.certifications),
      skills: cleanedSkills,
    }

    try {
      const response = await apiFetch('/api/v1/mentor/advice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}))
        throw new Error(errData.detail || `Mentor service error (${response.status})`)
      }

      const data = await response.json()
      setMentorData((prev) => ({ ...prev, [slug]: data }))
    } catch (err) {
      setMentorError((prev) => ({
        ...prev,
        [slug]: err.message || 'Unable to consult Career Mentor. Please check backend connection.'
      }))
    } finally {
      setMentorLoading((prev) => ({ ...prev, [slug]: false }))
    }
  }

  const toggleMentor = (slug) => {
    const isCurrentlyOpen = !!mentorOpen[slug]
    const nextState = !isCurrentlyOpen
    setMentorOpen((prev) => ({ ...prev, [slug]: nextState }))

    // If opening for the first time and no data loaded yet, auto-ask "Why This Matches Me"
    if (nextState && !mentorData[slug] && !mentorLoading[slug]) {
      askMentor(slug, 'explain_match')
    }
  }

  const submitAssessment = async (event) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    const parseList = (val) => {
      if (Array.isArray(val)) return val.filter(Boolean)
      if (typeof val === 'string') return val.split(',').map((s) => s.trim()).filter(Boolean)
      return []
    }

    const cleanedSkills = form.skills
      .filter((s) => s.skill_name && s.skill_name.trim())
      .map((s) => ({
        skill_name: s.skill_name.trim(),
        proficiency_level: Math.max(1, Math.min(5, Number(s.proficiency_level) || 1)),
      }))

    const payload = {
      full_name: form.full_name.trim() || 'BCA Student',
      education_level: form.education_level || 'BCA',
      graduation_year: Number(form.graduation_year) || 2026,
      experience_level: form.experience_level || 'Beginner',
      preferred_domain: form.preferred_domain || 'Data & Artificial Intelligence',
      interests: parseList(form.interests),
      projects_summary: (form.projects_summary || '').trim(),
      certifications: parseList(form.certifications),
      skills: cleanedSkills,
      top_n: Number(form.top_n) || 5,
    }

    try {
      const response = await apiFetch('/api/v1/recommendations/assess', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        let msg = 'Failed to generate recommendations.'
        if (typeof data.detail === 'string') {
          msg = data.detail
        } else if (Array.isArray(data.detail)) {
          msg = data.detail.map((d) => `${d.loc ? d.loc.slice(1).join('.') : 'field'}: ${d.msg}`).join('\n')
        } else if (data.message) {
          msg = data.message
        }
        throw new Error(msg)
      }

      setResult(data)
      setTimeout(() => {
        document.getElementById('assessment-results')?.scrollIntoView({ behavior: 'smooth' })
      }, 100)
    } catch (err) {
      if (err.name === 'TypeError' && err.message.toLowerCase().includes('fetch')) {
        const target = getApiTargetLabel()
        setError(
          import.meta.env.DEV
            ? `Unable to reach backend service at ${target}.\nPlease ensure FastAPI is running with: python -m uvicorn backend.app.main:app --reload`
            : `Unable to reach backend service at ${target}.\nConfirm VITE_API_URL is set on Vercel, redeploy the frontend, and allow this Vercel origin in Render CORS_ORIGINS.`
        )
      } else {
        setError(err.message || 'An unexpected error occurred while processing your assessment.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#0B0F19] px-4 py-8 text-slate-100 sm:px-8">
      {/* Global Datalist for Skill Autocompletion */}
      <datalist id="available-skills">
        {availableSkills.map((name) => (
          <option key={name} value={name} />
        ))}
      </datalist>

      <div className="mx-auto max-w-5xl">
        {/* Header Section */}
        <header className="mb-8 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-violet-500/30 bg-violet-500/10 px-4 py-1.5 text-xs font-semibold text-violet-300 mb-4">
            <GraduationCap size={16} />
            <span>BCA Final-Year Capstone Project &bull; Explainable AI &bull; Gemini Career Mentor</span>
          </div>

          <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl bg-gradient-to-r from-white via-slate-200 to-violet-400 bg-clip-text text-transparent">
            Intelligent Career Recommendation System
          </h1>
          <p className="mx-auto mt-3 max-w-2xl text-sm sm:text-base text-slate-400">
            Explainable weighted skill-matching engine, TF-IDF cosine similarity benchmark,
            curriculum roadmaps, and grounded AI Career Mentor for computer science students.
          </p>

          {/* Backend Status Bar */}
          <div className="mt-5 inline-flex flex-wrap items-center justify-center gap-3 rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-2.5 text-xs shadow-lg backdrop-blur">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-400">Backend Service:</span>
              <span
                className={`inline-flex items-center gap-1.5 font-medium ${
                  isHealthy ? 'text-emerald-400' : 'text-amber-300'
                }`}
              >
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    isHealthy ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                  }`}
                />
                {backendStatus}
              </span>
            </div>

            {backendDetails && (
              <span className="hidden text-slate-500 sm:inline">&bull; {backendDetails}</span>
            )}

            <button
              type="button"
              onClick={checkHealth}
              disabled={isCheckingHealth}
              aria-label="Refresh backend status"
              className="flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-slate-300 hover:bg-white/10 hover:text-white disabled:opacity-50"
            >
              <RefreshCw size={12} className={isCheckingHealth ? 'animate-spin' : ''} />
              <span>Refresh</span>
            </button>
          </div>
        </header>

        {/* Assessment Form */}
        <form onSubmit={submitAssessment} className="space-y-6">
          {/* Section 1: Student Profile */}
          <section className="rounded-2xl border border-white/10 bg-slate-900/90 p-5 shadow-xl sm:p-8">
            <div className="mb-5 flex items-center gap-2 border-b border-white/10 pb-4">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-violet-500/20 text-violet-400">
                <Compass size={18} />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">1. Student Profile</h2>
                <p className="text-xs text-slate-400">Academic background, domain aspirations and career scope.</p>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Full Name" required>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => updateField('full_name', e.target.value)}
                  placeholder="e.g. Tanvi Sharma"
                  className={inputClass}
                />
              </Field>

              <Field label="Education Level">
                <select
                  value={form.education_level}
                  onChange={(e) => updateField('education_level', e.target.value)}
                  className={inputClass}
                >
                  <option value="BCA">BCA (Bachelor of Computer Applications)</option>
                  <option value="BSc CS">BSc Computer Science / IT</option>
                  <option value="BTech CSE">BTech / BE Computer Science</option>
                  <option value="MCA">MCA (Master of Computer Applications)</option>
                  <option value="MSc CS">MSc Computer Science / Data Science</option>
                  <option value="MBA IT">MBA IT / Tech Management</option>
                  <option value="Other">Other Degree / Diploma</option>
                </select>
              </Field>

              <Field label="Anticipated Graduation Year" required>
                <input
                  required
                  type="number"
                  min="2000"
                  max="2100"
                  value={form.graduation_year}
                  onChange={(e) => updateField('graduation_year', e.target.value)}
                  className={inputClass}
                />
              </Field>

              <Field label="Experience Level">
                <select
                  value={form.experience_level}
                  onChange={(e) => updateField('experience_level', e.target.value)}
                  className={inputClass}
                >
                  <option value="Beginner">Beginner (Academic coursework & foundational projects)</option>
                  <option value="Intermediate">Intermediate (1-2 substantial projects or internship)</option>
                  <option value="Advanced">Advanced (Production experience or extensive portfolio)</option>
                </select>
              </Field>

              <Field label="Preferred Domain Aspirations">
                <select
                  value={form.preferred_domain}
                  onChange={(e) => updateField('preferred_domain', e.target.value)}
                  className={inputClass}
                >
                  <option value="Data & Artificial Intelligence">Data & Artificial Intelligence</option>
                  <option value="Web Development & Software Engineering">Web Development & Software Engineering</option>
                  <option value="Cloud & Infrastructure">Cloud Computing & DevOps</option>
                  <option value="Cybersecurity">Cybersecurity & Information Security</option>
                  <option value="Business & Analytics">Business Analytics & BI</option>
                  <option value="UI/UX & Product Design">UI/UX & Product Design</option>
                  <option value="Other">Explore All Domain Paths</option>
                </select>
              </Field>

              <Field label="Top Career Recommendations to Return">
                <select
                  value={form.top_n}
                  onChange={(e) => updateField('top_n', Number(e.target.value))}
                  className={inputClass}
                >
                  <option value={3}>Top 3 Ranked Careers</option>
                  <option value={5}>Top 5 Ranked Careers (Recommended)</option>
                  <option value={10}>Top 10 Ranked Careers</option>
                </select>
              </Field>

              <div className="sm:col-span-2">
                <Field label="Academic & Technical Interests (Comma-separated)">
                  <input
                    value={form.interests}
                    onChange={(e) => updateField('interests', e.target.value)}
                    placeholder="e.g. Machine Learning, Predictive Modeling, Web API Architecture"
                    className={inputClass}
                  />
                </Field>
              </div>

              <div className="sm:col-span-2">
                <Field label="Summary of Academic or Personal Projects">
                  <textarea
                    rows={2}
                    value={form.projects_summary}
                    onChange={(e) => updateField('projects_summary', e.target.value)}
                    placeholder="Describe relevant projects built during coursework or independently..."
                    className={inputClass}
                  />
                </Field>
              </div>

              <div className="sm:col-span-2">
                <Field label="Certifications & Coursework Completed (Comma-separated)">
                  <input
                    value={form.certifications}
                    onChange={(e) => updateField('certifications', e.target.value)}
                    placeholder="e.g. Python for Data Science, AWS Cloud Practitioner, Meta Frontend"
                    className={inputClass}
                  />
                </Field>
              </div>
            </div>
          </section>

          {/* Section 2: Technical Skills */}
          <section className="rounded-2xl border border-white/10 bg-slate-900/90 p-5 shadow-xl sm:p-8">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
              <div className="flex items-center gap-2">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-400">
                  <Layers size={18} />
                </div>
                <div>
                  <h2 className="text-xl font-bold text-white">2. Technical & Domain Skills</h2>
                  <p className="text-xs text-slate-400">
                    Add skills and rate your current level (1.0 Novice to 5.0 Expert).
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => addSkill('', 2)}
                className="flex items-center gap-1.5 rounded-lg border border-violet-400/40 bg-violet-500/10 px-3.5 py-2 text-xs font-semibold text-violet-300 hover:bg-violet-500/20 transition"
              >
                <Plus size={16} /> Add Custom Skill
              </button>
            </div>

            {/* Quick-add popular skills tags */}
            <div className="mb-5">
              <div className="text-xs font-medium text-slate-400 mb-2">Quick Add Standard Skills:</div>
              <div className="flex flex-wrap gap-1.5">
                {popularSkills.map((skill) => {
                  const alreadyAdded = form.skills.some(
                    (s) => s.skill_name.trim().toLowerCase() === skill.toLowerCase()
                  )
                  return (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => addPopularSkill(skill)}
                      disabled={alreadyAdded}
                      className={`rounded-lg border px-2.5 py-1 text-xs transition ${
                        alreadyAdded
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300 cursor-default'
                          : 'border-white/10 bg-slate-950 text-slate-300 hover:border-violet-400 hover:text-white'
                      }`}
                    >
                      {alreadyAdded ? '✓ ' : '+ '}
                      {skill}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Skills dynamic list */}
            <div className="space-y-3">
              {form.skills.map((skill, index) => (
                <div
                  key={index}
                  className="grid gap-3 rounded-xl border border-white/10 bg-slate-950/70 p-3 sm:grid-cols-[1fr_210px_auto] items-center"
                >
                  <div>
                    <input
                      required
                      list="available-skills"
                      aria-label={`Skill name ${index + 1}`}
                      value={skill.skill_name}
                      onChange={(e) => updateSkill(index, 'skill_name', e.target.value)}
                      placeholder="e.g. Python, SQL, React, Docker..."
                      className={inputClass}
                    />
                  </div>

                  <div>
                    <select
                      aria-label={`Proficiency level for ${skill.skill_name || 'skill'}`}
                      value={skill.proficiency_level}
                      onChange={(e) => updateSkill(index, 'proficiency_level', Number(e.target.value))}
                      className={inputClass}
                    >
                      <option value={1}>1.0 &bull; Novice / Basic Awareness</option>
                      <option value={2}>2.0 &bull; Beginner / Elementary Practice</option>
                      <option value={3}>3.0 &bull; Intermediate / Competent</option>
                      <option value={4}>4.0 &bull; Advanced / Proficient</option>
                      <option value={5}>5.0 &bull; Expert / Specialized</option>
                    </select>
                  </div>

                  <button
                    type="button"
                    onClick={() => removeSkill(index)}
                    aria-label={`Remove skill ${skill.skill_name || index + 1}`}
                    className="flex h-10 w-10 items-center justify-center rounded-lg border border-transparent text-rose-400 hover:border-rose-500/30 hover:bg-rose-500/10 transition"
                  >
                    <Trash2 size={18} />
                  </button>
                </div>
              ))}

              {form.skills.length === 0 && (
                <div className="rounded-xl border border-dashed border-white/20 p-6 text-center text-sm text-slate-400">
                  No skills listed yet. Add skills above or click a quick-add chip.
                </div>
              )}
            </div>
          </section>

          {/* Error Banner */}
          {error && (
            <div
              role="alert"
              className="flex items-start gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200 shadow-lg"
            >
              <AlertCircle size={20} className="mt-0.5 shrink-0 text-rose-400" />
              <div className="whitespace-pre-wrap">{error}</div>
            </div>
          )}

          {/* Submit Action */}
          <button
            disabled={loading}
            type="submit"
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-6 py-4 font-bold text-white shadow-xl shadow-violet-600/25 transition hover:from-violet-500 hover:to-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <LoaderCircle className="animate-spin" size={20} />
                <span>Evaluating profile with Explainable AI & ML Benchmark...</span>
              </>
            ) : (
              <>
                <span>Generate Explainable Career Recommendations</span>
                <ArrowRight size={20} />
              </>
            )}
          </button>
        </form>

        {/* Results Section */}
        {result && (
          <section id="assessment-results" className="mt-12 space-y-8 scroll-mt-6">
            {/* Results Header */}
            <div className="rounded-2xl border border-violet-500/30 bg-gradient-to-br from-violet-950/40 via-slate-900 to-slate-900 p-6 shadow-2xl">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-violet-300">
                    <Sparkles size={14} /> Assessment Complete
                  </div>
                  <h2 className="mt-1 text-2xl font-extrabold sm:text-3xl text-white">
                    Ranked Recommendations for {result.student_name}
                  </h2>
                  <p className="mt-1 text-xs sm:text-sm text-slate-400">
                    Evaluated against {result.total_evaluated_careers || 15} industry career profiles &bull; Engine: {result.engine_type}
                  </p>
                </div>

                {result.top_recommendation && (
                  <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-right">
                    <div className="text-xs font-semibold uppercase tracking-wider text-emerald-300">Top Match</div>
                    <div className="text-xl font-bold text-white">{result.top_recommendation.title}</div>
                    <div className="text-xs text-emerald-400 font-medium">
                      {result.top_recommendation.match_percentage.toFixed(1)}% Match Score
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* List of Career Cards */}
            <div className="space-y-6">
              {(result.recommendations || []).map((career, index) => {
                const isTop = index === 0
                const score = career.match_percentage || 0
                const mlScore = career.ml_similarity_score || 0
                const slug = career.slug
                const isRoadmapOpen = !!expandedRoadmap[slug]
                const roadmapData = roadmaps[slug]
                const isLoadingRoadmap = !!loadingRoadmap[slug]

                const isMentorOpen = !!mentorOpen[slug]
                const careerMentorData = mentorData[slug]
                const isMentorLoading = !!mentorLoading[slug]
                const careerMentorError = mentorError[slug]
                const currentPrompt = activePromptType[slug] || 'explain_match'
                const customQueryValue = mentorCustomQuery[slug] || ''

                return (
                  <article
                    key={career.career_id || slug || index}
                    className={`rounded-2xl border transition shadow-xl ${
                      isTop
                        ? 'border-violet-500/40 bg-slate-900/95 ring-1 ring-violet-500/30'
                        : 'border-white/10 bg-slate-900/80 hover:border-white/20'
                    } p-5 sm:p-7`}
                  >
                    {/* Header: Title, Rank, Match Percentage */}
                    <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                              isTop
                                ? 'bg-violet-500 text-white shadow-sm'
                                : 'bg-slate-800 text-slate-300 border border-white/10'
                            }`}
                          >
                            #{index + 1} Recommendation
                          </span>

                          <span className="rounded-full bg-slate-800/80 px-2.5 py-0.5 text-xs text-slate-300 border border-white/5">
                            {career.category}
                          </span>
                        </div>

                        <h3 className="text-2xl font-bold text-white">{career.title}</h3>
                        <p className="text-xs sm:text-sm text-slate-400 max-w-2xl">{career.short_description}</p>
                      </div>

                      {/* Score Metrics */}
                      <div className="flex flex-wrap items-center gap-3">
                        {/* Primary Explainable Match Score */}
                        <div className="rounded-xl border border-violet-500/30 bg-violet-500/10 px-4 py-2.5 text-right">
                          <div className="text-2xl font-extrabold text-violet-300">
                            {Number(score).toFixed(1)}%
                          </div>
                          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">
                            Skill Match
                          </div>
                        </div>

                        {/* Secondary ML Cosine Score */}
                        <div className="rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-right">
                          <div className="text-lg font-bold text-indigo-300">
                            {Number(mlScore).toFixed(1)}%
                          </div>
                          <div className="text-[11px] font-medium text-slate-500 uppercase tracking-wider">
                            ML Cosine
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Metadata Badges: Salary, Job Outlook */}
                    <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-300">
                      {career.salary_range && (
                        <div className="flex items-center gap-1.5 text-slate-300">
                          <DollarSign size={14} className="text-emerald-400" />
                          <span><strong>Benchmark Salary:</strong> {career.salary_range}</span>
                        </div>
                      )}

                      {career.job_outlook && (
                        <div className="flex items-center gap-1.5 text-slate-300">
                          <TrendingUp size={14} className="text-violet-400" />
                          <span><strong>Job Outlook:</strong> {career.job_outlook}</span>
                        </div>
                      )}
                    </div>

                    {/* Explainable Rationale */}
                    {career.explanation && (
                      <div className="mt-4 rounded-xl border border-white/5 bg-slate-950/60 p-4 text-xs sm:text-sm leading-relaxed text-slate-300">
                        <strong className="text-violet-300">Recommendation Rationale: </strong>
                        {career.explanation}
                      </div>
                    )}

                    {/* Strengths */}
                    {Array.isArray(career.strengths) && career.strengths.length > 0 && (
                      <div className="mt-5">
                        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-2">
                          <Award size={14} />
                          <span>Key Strengths Identified</span>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {career.strengths.map((str, i) => (
                            <span
                              key={i}
                              className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-200"
                            >
                              ✓ {str}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* 3-Column Skills Breakdown */}
                    <div className="mt-5 grid gap-4 sm:grid-cols-3">
                      {/* Fully Matched */}
                      <div className="rounded-xl border border-emerald-500/20 bg-emerald-950/20 p-3.5">
                        <div className="flex items-center justify-between text-xs font-bold text-emerald-400 mb-2">
                          <span>Fully Matched ({career.matched_skills?.length || 0})</span>
                          <CheckCircle2 size={14} />
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(career.matched_skills || []).length > 0 ? (
                            career.matched_skills.map((item, i) => (
                              <span
                                key={i}
                                className="rounded-md bg-emerald-500/20 px-2 py-0.5 text-[11px] font-medium text-emerald-200"
                              >
                                {item.skill_name}
                              </span>
                            ))
                          ) : (
                            <span className="text-[11px] text-slate-500 italic">None at full required level</span>
                          )}
                        </div>
                      </div>

                      {/* Partially Matched */}
                      <div className="rounded-xl border border-amber-500/20 bg-amber-950/20 p-3.5">
                        <div className="flex items-center justify-between text-xs font-bold text-amber-300 mb-2">
                          <span>Partial Alignment ({career.partially_matched_skills?.length || 0})</span>
                          <span className="text-[10px] text-amber-400/80">needs leveling</span>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(career.partially_matched_skills || []).length > 0 ? (
                            career.partially_matched_skills.map((item, i) => (
                              <span
                                key={i}
                                className="rounded-md bg-amber-500/20 px-2 py-0.5 text-[11px] font-medium text-amber-200"
                              >
                                {item.skill_name} ({item.student_level}/{item.required_level})
                              </span>
                            ))
                          ) : (
                            <span className="text-[11px] text-slate-500 italic">No partial matches</span>
                          )}
                        </div>
                      </div>

                      {/* Missing Skills */}
                      <div className="rounded-xl border border-rose-500/20 bg-rose-950/20 p-3.5">
                        <div className="flex items-center justify-between text-xs font-bold text-rose-400 mb-2">
                          <span>Prerequisites to Learn ({career.missing_skills?.length || 0})</span>
                          <span className="text-[10px] text-rose-400/80">gaps</span>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(career.missing_skills || []).length > 0 ? (
                            career.missing_skills.map((item, i) => (
                              <span
                                key={i}
                                className="rounded-md bg-rose-500/20 px-2 py-0.5 text-[11px] font-medium text-rose-200"
                              >
                                {item.skill_name}
                              </span>
                            ))
                          ) : (
                            <span className="text-[11px] text-emerald-400 italic">All skills satisfied!</span>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Prioritized Skill Gaps */}
                    {Array.isArray(career.skill_gaps) && career.skill_gaps.length > 0 && (
                      <div className="mt-5 border-t border-white/10 pt-4">
                        <div className="flex items-center justify-between mb-3">
                          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                            Actionable Skill Gap Priorities
                          </span>
                          <span className="text-[11px] text-slate-500">
                            Sorted by impact severity
                          </span>
                        </div>

                        <div className="grid gap-2 sm:grid-cols-2">
                          {career.skill_gaps.slice(0, 6).map((gap, i) => {
                            const priorityColor =
                              gap.priority === 'Critical'
                                ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                                : gap.priority === 'High'
                                ? 'bg-orange-500/20 text-orange-300 border-orange-500/30'
                                : gap.priority === 'Medium'
                                ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                                : 'bg-slate-800 text-slate-300 border-white/10'

                            return (
                              <div
                                key={i}
                                className="flex items-center justify-between rounded-lg border border-white/5 bg-slate-950/70 p-2.5 text-xs"
                              >
                                <span className="font-medium text-slate-200">{gap.skill_name}</span>
                                <div className="flex items-center gap-2">
                                  <span className="text-slate-400 text-[11px]">
                                    Gap: +{gap.gap.toFixed(1)}
                                  </span>
                                  <span className={`rounded-md border px-2 py-0.5 font-semibold text-[10px] ${priorityColor}`}>
                                    {gap.priority}
                                  </span>
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      </div>
                    )}

                    {/* Action Buttons: 1. Roadmap & 2. AI Career Mentor */}
                    <div className="mt-6 grid gap-3 sm:grid-cols-2 border-t border-white/10 pt-4">
                      {/* Button 1: Learning Roadmap */}
                      <button
                        type="button"
                        onClick={() => toggleRoadmap(slug)}
                        className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-semibold transition ${
                          isRoadmapOpen
                            ? 'border-indigo-400/50 bg-indigo-500/20 text-indigo-200'
                            : 'border-white/10 bg-slate-950 text-slate-300 hover:border-violet-400/50 hover:text-white'
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          <BookOpen size={16} />
                          <span>4-Stage Learning Roadmap</span>
                        </span>
                        {isRoadmapOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                      </button>

                      {/* Button 2: Ask AI Career Mentor */}
                      <button
                        type="button"
                        onClick={() => toggleMentor(slug)}
                        className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-semibold transition ${
                          isMentorOpen
                            ? 'border-violet-500/60 bg-violet-600/30 text-violet-200 shadow-md shadow-violet-500/10'
                            : 'border-violet-500/30 bg-violet-500/10 text-violet-300 hover:bg-violet-500/20'
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          <Bot size={16} className="text-violet-400 animate-pulse" />
                          <span>✨ Ask AI Career Mentor</span>
                        </span>
                        {isMentorOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                      </button>
                    </div>

                    {/* Expanded Roadmap Timeline */}
                    {isRoadmapOpen && (
                      <div className="mt-4 rounded-xl border border-white/10 bg-slate-950 p-4 sm:p-6 space-y-4">
                        <div className="flex items-center justify-between border-b border-white/10 pb-2">
                          <span className="text-xs font-bold uppercase tracking-wider text-slate-300">
                            Academic Curriculum Milestones ({career.title})
                          </span>
                          <span className="text-xs text-slate-500">4 Sequential Stages</span>
                        </div>

                        {isLoadingRoadmap && (
                          <div className="flex items-center justify-center py-6 text-sm text-slate-400 gap-2">
                            <LoaderCircle className="animate-spin" size={16} />
                            <span>Loading curriculum roadmap from database...</span>
                          </div>
                        )}

                        {!isLoadingRoadmap && roadmapData && roadmapData.length > 0 && (
                          <div className="space-y-4 pt-2">
                            {roadmapData.map((stage) => (
                              <div
                                key={stage.stage_order}
                                className="relative pl-6 border-l-2 border-violet-500/40 pb-2"
                              >
                                <span className="absolute -left-[9px] top-0 flex h-4 w-4 items-center justify-center rounded-full bg-violet-600 text-[10px] font-bold text-white">
                                  {stage.stage_order}
                                </span>
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <h4 className="text-sm font-bold text-white">{stage.stage_title}</h4>
                                  <span className="text-[11px] text-violet-300 font-medium">
                                    ~{stage.estimated_weeks} weeks
                                  </span>
                                </div>

                                {/* Topics */}
                                {stage.topics && stage.topics.length > 0 && (
                                  <div className="mt-2 text-xs text-slate-300">
                                    <strong className="text-slate-400">Core Topics: </strong>
                                    {stage.topics.join(' &bull; ')}
                                  </div>
                                )}

                                {/* Courses & Projects */}
                                <div className="mt-2 grid gap-2 sm:grid-cols-2 text-xs">
                                  {stage.recommended_courses && stage.recommended_courses.length > 0 && (
                                    <div className="rounded-lg bg-slate-900 p-2.5 border border-white/5">
                                      <div className="font-semibold text-indigo-300 text-[11px] mb-1">Recommended Courses:</div>
                                      <ul className="list-disc list-inside text-slate-400 space-y-0.5">
                                        {stage.recommended_courses.map((c, idx) => (
                                          <li key={idx}>{c}</li>
                                        ))}
                                      </ul>
                                    </div>
                                  )}

                                  {stage.hands_on_projects && stage.hands_on_projects.length > 0 && (
                                    <div className="rounded-lg bg-slate-900 p-2.5 border border-white/5">
                                      <div className="font-semibold text-emerald-300 text-[11px] mb-1">Hands-on Projects:</div>
                                      <ul className="list-disc list-inside text-slate-400 space-y-0.5">
                                        {stage.hands_on_projects.map((p, idx) => (
                                          <li key={idx}>{p}</li>
                                        ))}
                                      </ul>
                                    </div>
                                  )}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}

                        {!isLoadingRoadmap && (!roadmapData || roadmapData.length === 0) && (
                          <p className="text-xs text-slate-400 text-center py-2">
                            Curriculum milestones are active in the database.
                          </p>
                        )}
                      </div>
                    )}

                    {/* Expanded AI Career Mentor Panel */}
                    {isMentorOpen && (
                      <div className="mt-4 rounded-xl border border-violet-500/30 bg-slate-950 p-4 sm:p-6 space-y-4 shadow-2xl">
                        {/* Mentor Panel Header */}
                        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3">
                          <div className="flex items-center gap-2">
                            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-violet-600/30 text-violet-300">
                              <Bot size={16} />
                            </div>
                            <div>
                              <h4 className="text-sm font-bold text-white">CareerAI Mentor &bull; {career.title}</h4>
                              <p className="text-[11px] text-slate-400">
                                Grounded advice derived from your assessment profile and curriculum gaps.
                              </p>
                            </div>
                          </div>

                          {careerMentorData && (
                            <span
                              className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold border ${
                                careerMentorData.provider === 'gemini'
                                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                                  : 'border-indigo-500/30 bg-indigo-500/10 text-indigo-300'
                              }`}
                            >
                              {careerMentorData.provider === 'gemini'
                                ? `Google Gemini (${careerMentorData.model_used || 'Active'})`
                                : 'Offline Curriculum Engine (Deterministic)'}
                            </span>
                          )}
                        </div>

                        {/* Prompt Chips Bar */}
                        <div>
                          <div className="text-[11px] font-medium text-slate-400 mb-2">
                            Select Guidance Topic or Learning Sprint:
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {mentorPromptChips.map((chip) => {
                              const ChipIcon = chip.icon
                              const isActive = currentPrompt === chip.id
                              return (
                                <button
                                  key={chip.id}
                                  type="button"
                                  onClick={() => askMentor(slug, chip.id)}
                                  disabled={isMentorLoading}
                                  className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                                    isActive
                                      ? 'border-violet-500 bg-violet-600/30 text-white shadow-sm'
                                      : 'border-white/10 bg-slate-900/80 text-slate-300 hover:border-violet-400/50 hover:text-white'
                                  } disabled:opacity-50`}
                                >
                                  <ChipIcon size={13} className={isActive ? 'text-violet-300' : 'text-slate-400'} />
                                  <span>{chip.label}</span>
                                </button>
                              )
                            })}
                          </div>
                        </div>

                        {/* Custom Question Bar */}
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={customQueryValue}
                            onChange={(e) =>
                              setMentorCustomQuery((prev) => ({ ...prev, [slug]: e.target.value }))
                            }
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') {
                                e.preventDefault()
                                askMentor(slug, 'custom', customQueryValue)
                              }
                            }}
                            placeholder="Ask specific question (e.g. 'What projects stand out to recruiters?')..."
                            className="w-full rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-xs text-white placeholder-slate-500 outline-none focus:border-violet-400"
                          />
                          <button
                            type="button"
                            onClick={() => askMentor(slug, 'custom', customQueryValue)}
                            disabled={isMentorLoading || !customQueryValue.trim()}
                            className="flex items-center gap-1 rounded-lg bg-violet-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-violet-500 disabled:opacity-40 transition"
                          >
                            <Send size={13} />
                            <span>Ask</span>
                          </button>
                        </div>

                        {/* Error State */}
                        {careerMentorError && (
                          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
                            {careerMentorError}
                          </div>
                        )}

                        {/* Loading State */}
                        {isMentorLoading && (
                          <div className="flex items-center justify-center gap-2 py-8 text-xs text-slate-400">
                            <LoaderCircle size={18} className="animate-spin text-violet-400" />
                            <span>Analyzing assessment profile and generating grounded advice...</span>
                          </div>
                        )}

                        {/* Rendered Advice Content */}
                        {!isMentorLoading && careerMentorData && (
                          <div className="space-y-4 pt-1">
                            {/* Formatted Markdown Box */}
                            <div className="rounded-xl border border-white/5 bg-slate-900/90 p-4 text-xs sm:text-sm text-slate-200 leading-relaxed whitespace-pre-wrap font-sans">
                              {careerMentorData.advice_markdown}
                            </div>

                            {/* Actionable Steps Checklist */}
                            {careerMentorData.actionable_steps && careerMentorData.actionable_steps.length > 0 && (
                              <div className="rounded-xl border border-emerald-500/20 bg-emerald-950/20 p-3.5 space-y-2">
                                <div className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center gap-1.5">
                                  <Check size={14} />
                                  <span>Actionable Next Steps</span>
                                </div>
                                <ul className="space-y-1.5 text-xs text-slate-300">
                                  {careerMentorData.actionable_steps.map((step, idx) => (
                                    <li key={idx} className="flex items-start gap-2">
                                      <span className="text-emerald-400 mt-0.5 font-bold">&bull;</span>
                                      <span>{step}</span>
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            {/* Suggested Resources */}
                            {careerMentorData.suggested_resources && careerMentorData.suggested_resources.length > 0 && (
                              <div>
                                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                                  Recommended Resources & Courses:
                                </div>
                                <div className="flex flex-wrap gap-1.5">
                                  {careerMentorData.suggested_resources.map((res, idx) => (
                                    <span
                                      key={idx}
                                      className="rounded-lg border border-white/10 bg-slate-900 px-2.5 py-1 text-[11px] text-indigo-200"
                                    >
                                      {res}
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Academic Disclaimer */}
                            <p className="text-[10px] text-slate-500 italic pt-1 border-t border-white/5">
                              {careerMentorData.disclaimer}
                            </p>
                          </div>
                        )}
                      </div>
                    )}
                  </article>
                )
              })}
            </div>
          </section>
        )}
      </div>
    </main>
  )
}

const inputClass =
  'w-full rounded-lg border border-white/10 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none transition focus:border-violet-500 focus:ring-1 focus:ring-violet-500'

function Field({ label, required, children }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-xs font-semibold text-slate-300">
        {label} {required && <span className="text-rose-400">*</span>}
      </span>
      {children}
    </label>
  )
}
