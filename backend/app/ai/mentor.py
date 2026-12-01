"""
AI Career Mentor Service (Google Gemini + Explainable Offline Fallback Engine).
Provides grounded, curriculum-aligned academic and technical career guidance for students.
Gracefully operates in offline fallback mode when the Gemini API key is absent, rate-limited,
or unavailable, without breaking core assessment or recommendation functionality.
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import logging
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.career import Career
from backend.app.schemas.mentor import MentorQueryRequest, MentorResponse, MentorPromptOption
from backend.app.recommendation.engine import CareerRecommendationEngine

logger = logging.getLogger("career_system.mentor")


class CareerMentorService:
    """
    Career Mentor engine supporting Google Gemini generative AI with
    deterministic rule-based offline fallback.
    """

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""
        self.model_name = settings.GEMINI_MODEL or "gemini-1.5-flash"

    @property
    def is_configured(self) -> bool:
        """Check if Gemini API key is configured."""
        return bool(self.api_key)

    @staticmethod
    def get_prompt_options() -> List[MentorPromptOption]:
        """Return available prompt template chips for the frontend mentor panel."""
        return [
            MentorPromptOption(
                prompt_type="explain_match",
                title="Why This Matches Me",
                description="In-depth analysis of how your current competencies align with this career.",
                icon_name="Compass"
            ),
            MentorPromptOption(
                prompt_type="learning_plan_30_days",
                title="30-Day Learning Plan",
                description="Personalized 4-week study roadmap targeting your highest-priority skill gaps.",
                icon_name="Calendar"
            ),
            MentorPromptOption(
                prompt_type="project_ideas",
                title="Portfolio Project Ideas",
                description="Practical capstone project ideas built upon your existing skills.",
                icon_name="Code"
            ),
            MentorPromptOption(
                prompt_type="skill_gap_guidance",
                title="Skill Gap Study Order",
                description="Optimal sequence and learning milestones for missing prerequisites.",
                icon_name="Layers"
            ),
            MentorPromptOption(
                prompt_type="interview_prep",
                title="Interview Preparation",
                description="Key technical topics, domain concepts, and interview focus areas.",
                icon_name="Briefcase"
            ),
            MentorPromptOption(
                prompt_type="resume_portfolio",
                title="Resume & Portfolio Tips",
                description="Actionable advice to showcase your projects and skills to recruiters.",
                icon_name="Award"
            ),
        ]

    def _build_context(
        self,
        career: Career,
        request: MentorQueryRequest,
        db: Session
    ) -> Dict[str, Any]:
        """
        Build rich, grounded context from the database, career profile, and student assessment.
        """
        engine = CareerRecommendationEngine(db)
        student_skills_map = engine.extract_student_skills(request.skills)

        # Evaluate career match details
        match_pct, matched, partially, missing, gaps, strengths = engine.evaluate_career_match(
            career=career,
            student_skills_map=student_skills_map,
            student_domain=request.preferred_domain or ""
        )

        # Retrieve 4-stage roadmaps
        roadmaps_data = []
        for r in career.roadmaps or []:
            roadmaps_data.append({
                "stage_order": r.stage_order,
                "stage_title": r.stage_title,
                "estimated_weeks": r.estimated_weeks,
                "topics": r.topics or [],
                "recommended_courses": r.recommended_courses or [],
                "hands_on_projects": r.hands_on_projects or []
            })

        return {
            "career_title": career.title,
            "career_slug": career.slug,
            "career_category": career.category,
            "short_description": career.short_description,
            "full_description": career.full_description,
            "salary_range": career.salary_range,
            "job_outlook": career.job_outlook,
            "primary_domains": career.primary_domains or [],
            "student_name": request.student_name or "Student",
            "education_level": request.education_level or "BCA",
            "experience_level": request.experience_level or "Beginner",
            "preferred_domain": request.preferred_domain or "",
            "interests": request.interests or [],
            "projects_summary": request.projects_summary or "",
            "certifications": request.certifications or [],
            "match_percentage": match_pct,
            "matched_skills": [s.skill_name for s in matched],
            "partially_matched_skills": [f"{s.skill_name} (Level {s.student_level}/{s.required_level})" for s in partially],
            "missing_skills": [s.skill_name for s in missing],
            "skill_gaps": [
                {
                    "skill_name": g.skill_name,
                    "gap": g.gap,
                    "priority": g.priority,
                    "is_core": g.is_core,
                    "required_level": g.required_level
                }
                for g in gaps
            ],
            "strengths": strengths,
            "roadmaps": roadmaps_data
        }

    def _generate_offline_fallback(
        self,
        prompt_type: str,
        custom_query: Optional[str],
        context: Dict[str, Any]
    ) -> MentorResponse:
        """
        Deterministic, rule-based offline fallback guidance engine.
        Synthesizes grounded advice directly from the database knowledge base and assessment scores.
        """
        title = context["career_title"]
        slug = context["career_slug"]
        name = context["student_name"]
        education = context["education_level"]
        match_pct = context["match_percentage"]
        matched = context["matched_skills"]
        partial = context["partially_matched_skills"]
        missing = context["missing_skills"]
        gaps = context["skill_gaps"]
        strengths = context["strengths"]
        roadmaps = context["roadmaps"]

        critical_gaps = [g["skill_name"] for g in gaps if g["priority"] in ("Critical", "High")]
        moderate_gaps = [g["skill_name"] for g in gaps if g["priority"] in ("Medium", "Low")]

        # Collect recommended courses & projects from curriculum roadmaps
        all_courses = []
        all_projects = []
        for r in roadmaps:
            all_courses.extend(r.get("recommended_courses", []))
            all_projects.extend(r.get("hands_on_projects", []))

        actionable_steps = []
        suggested_resources = all_courses[:4] if all_courses else ["Official Language & Framework Documentation"]

        if prompt_type == "explain_match":
            sections = [
                f"### Career Fit Analysis for {name} &bull; {title}",
                f"**Overall Alignment:** You have achieved a **{match_pct:.1f}% weighted skill match** for the **{title}** profile.",
                "",
                "#### Why This Career Resonates With Your Profile",
                f"- **Academic Foundation:** As a **{education}** student with an interest in **{context['preferred_domain'] or context['career_category']}**, your coursework provides the right theoretical underpinnings for this path.",
            ]
            if matched:
                sections.append(f"- **Direct Competencies:** You already fulfill required benchmarks in **{', '.join(matched[:4])}**.")
            if partial:
                sections.append(f"- **Growth Potential:** You have working experience in **{', '.join(partial[:3])}**, which gives you a strong head start over novice candidates.")
            if critical_gaps:
                sections.append(f"- **Key Transition Priorities:** To reach entry-level competitive standing, prioritize closing gaps in **{', '.join(critical_gaps[:3])}**.")

            actionable_steps = [
                f"Solidify your core strengths in {', '.join(matched[:2]) if matched else 'core computer science fundamentals'}.",
                f"Begin structured self-study in high-priority gaps: {', '.join(critical_gaps[:2]) if critical_gaps else 'advanced topics'}.",
                f"Build a showcase project combining your current skills with {critical_gaps[0] if critical_gaps else 'industry tools'}."
            ]
            advice_markdown = "\n".join(sections)

        elif prompt_type == "learning_plan_30_days":
            week1_topics = roadmaps[0]["topics"][:3] if roadmaps else ["Core Language Syntax", "Data Structures"]
            week2_topics = roadmaps[1]["topics"][:3] if len(roadmaps) > 1 else ["Applied Libraries", "API Design"]
            week3_topics = [g["skill_name"] for g in gaps[:3]] or ["Database Integration", "Testing"]
            week4_project = all_projects[0] if all_projects else f"{title} Showcase Application"

            advice_markdown = (
                f"### 30-Day Personalized Learning Sprint for {title}\n\n"
                f"This 4-week sprint targets your specific skill gaps (**{', '.join(critical_gaps[:3]) if critical_gaps else 'advanced competencies'}**) "
                f"while building upon your verified skills.\n\n"
                f"#### Week 1 (Days 1–7): Foundation Reinforcement\n"
                f"- **Focus:** Review core concepts and prerequisite tools.\n"
                f"- **Key Topics:** {', '.join(week1_topics)}.\n"
                f"- **Milestone:** Complete practical coding exercises in your primary language.\n\n"
                f"#### Week 2 (Days 8–14): Primary Skill Gap Bridging\n"
                f"- **Focus:** Target your highest-priority gap: **{critical_gaps[0] if critical_gaps else 'Core Framework'}**.\n"
                f"- **Key Topics:** {', '.join(week2_topics)}.\n"
                f"- **Milestone:** Build a modular proof-of-concept module demonstrating {critical_gaps[0] if critical_gaps else 'fundamental mechanics'}.\n\n"
                f"#### Week 3 (Days 15–21): Secondary Tools & Architecture\n"
                f"- **Focus:** Integrate secondary dependencies and data handling.\n"
                f"- **Key Topics:** {', '.join(week3_topics)}.\n"
                f"- **Milestone:** Connect frontend, backend, or database layers with comprehensive validation.\n\n"
                f"#### Week 4 (Days 22–30): Capstone Portfolio Project\n"
                f"- **Focus:** Build, test, and document **{week4_project}**.\n"
                f"- **Milestone:** Push clean code to GitHub with an architectural README, live demo, and test suite."
            )
            actionable_steps = [
                f"Week 1: Dedicate 8–10 hours to {week1_topics[0] if week1_topics else 'basics'}.",
                f"Week 2: Complete tutorials on {critical_gaps[0] if critical_gaps else 'core tools'}.",
                f"Week 3: Implement unit tests and schema validation.",
                f"Week 4: Publish your project with an architectural README on GitHub."
            ]

        elif prompt_type == "project_ideas":
            p1 = all_projects[0] if len(all_projects) > 0 else f"{title} Portfolio Application"
            p2 = all_projects[1] if len(all_projects) > 1 else f"Real-Time {title} Management System"
            p3 = f"Cloud-Deployed {title} Service with REST APIs"

            advice_markdown = (
                f"### Recommended Capstone Projects for {title}\n\n"
                f"These projects are selected to highlight your current competencies (**{', '.join(matched[:3]) if matched else 'core coursework'}**) "
                f"while providing practical evidence of closing gaps in **{', '.join(critical_gaps[:2]) if critical_gaps else 'industry tools'}**.\n\n"
                f"#### 1. {p1} (Recommended Starting Point)\n"
                f"- **Problem Solved:** End-to-end practical solution addressing real-world domain workflows.\n"
                f"- **Tech Stack:** {', '.join((matched[:2] or ['Python', 'SQL']) + (critical_gaps[:1] or ['FastAPI']))}.\n"
                f"- **Key Highlight:** Emphasize clean data contracts, error handling, and explainable logic.\n\n"
                f"#### 2. {p2} (Intermediate Capstone)\n"
                f"- **Problem Solved:** Scalable architecture with automated reporting and dashboard visualizations.\n"
                f"- **Tech Stack:** {', '.join((matched[:1] or ['JavaScript']) + (critical_gaps[:2] or ['Docker', 'PostgreSQL']))}.\n"
                f"- **Key Highlight:** Showcase modular package design and relational data integrity.\n\n"
                f"#### 3. {p3} (Advanced Portfolio Showpiece)\n"
                f"- **Problem Solved:** Microservice or cloud-native architecture with containerized deployment.\n"
                f"- **Tech Stack:** Docker, Git, CI/CD pipeline, and cloud deployment (Render / Railway / AWS).\n"
                f"- **Key Highlight:** Production-ready README, environment variable security, and live hosted URL."
            )
            actionable_steps = [
                f"Select Project 1 ({p1}) to build over the next 2–3 weeks.",
                "Structure the repository cleanly with separate folders for documentation, tests, and source code.",
                "Deploy the working demo to a free cloud host and link the URL on your resume."
            ]
            suggested_resources = all_projects[:3]

        elif prompt_type == "skill_gap_guidance":
            gap_lines = []
            for idx, g in enumerate(gaps[:6], 1):
                gap_lines.append(
                    f"{idx}. **{g['skill_name']}** &bull; Priority: `{g['priority']}` (Required Level: {g['required_level']:.1f}, Current Gap: {g['gap']:.1f})"
                )

            advice_markdown = (
                f"### Strategic Skill Gap Remediation for {title}\n\n"
                f"To transition effectively into a **{title}** role, prioritize your missing competencies in this recommended order:\n\n"
                + "\n".join(gap_lines)
                + "\n\n#### Why This Order Matters\n"
                f"- **Foundational Prerequisite:** Start with `{critical_gaps[0] if critical_gaps else 'Core Tech'}` because subsequent tools and frameworks build directly upon it.\n"
                f"- **Secondary Integrations:** Tools like `{moderate_gaps[0] if moderate_gaps else 'Deployment'}` can be picked up during project implementation rather than isolated study."
            )
            actionable_steps = [
                f"Focus exclusively on {critical_gaps[0] if critical_gaps else 'primary gap'} for the next 10 days.",
                "Practice hands-on coding problems daily rather than passive video watching.",
                "Write technical blog posts or code notes summarizing your learning."
            ]

        elif prompt_type == "interview_prep":
            advice_markdown = (
                f"### Technical & Conceptual Interview Guide for {title}\n\n"
                f"Recruiters evaluating entry-level **{title}** candidates typically look for strong fundamentals, "
                f"clean problem-solving methodology, and the ability to explain technical decisions clearly.\n\n"
                f"#### 1. Core Technical Focus Areas\n"
                f"- **Language & Paradigm Fundamentals:** Object-oriented design, memory management, and data structures in {matched[0] if matched else 'your primary language'}.\n"
                f"- **Relational Database & Data Modeling:** SQL queries, indexing, joins, normalization, and ACID properties.\n"
                f"- **Domain Knowledge:** Core architectural patterns in {context['career_category']}.\n\n"
                f"#### 2. Three Common Interview Questions to Master\n"
                f"- *'Walk me through the architecture of a recent project you built: how did you handle edge cases and state management?'*\n"
                f"- *'How would you diagnose and resolve a performance bottleneck in a {title} pipeline?'*\n"
                f"- *'Explain the trade-offs between different data storage and modeling approaches for this domain.'*\n\n"
                f"#### 3. Capstone Defense & Academic Viva Tips\n"
                f"- Always explain **why** you chose specific algorithms and weights rather than just the final match score.\n"
                f"- Be prepared to demonstrate your database schema, indexes, and API input validation live."
            )
            actionable_steps = [
                "Practice explaining your project architecture using a whiteboard diagram or flowchart.",
                "Prepare concise answers for 5 standard behavioral and 5 domain technical questions.",
                "Review time and space complexity (Big-O) for primary algorithms."
            ]

        elif prompt_type == "resume_portfolio":
            advice_markdown = (
                f"### Resume & Portfolio Optimization for {title}\n\n"
                f"As a **{education}** graduate entering the job market, your resume should emphasize demonstrable evidence over generic keyword lists.\n\n"
                f"#### 1. Portfolio Repository Checklist\n"
                f"- **Clear Architectural README:** Include problem statement, architecture diagram, tech stack, installation instructions, and sample API payloads.\n"
                f"- **Live Working Demo:** Always provide a hosted link (e.g. Render, Vercel, Netlify) so evaluators can test your app immediately.\n"
                f"- **Meaningful Commit History:** Maintain descriptive git commit messages showing progressive development.\n\n"
                f"#### 2. Resume Action-Verb Bullet Points\n"
                f"- *'Engineered explainable recommendation engine using Python, FastAPI, and Scikit-learn, achieving deterministic multi-tier ranking across 15 career tracks.'*\n"
                f"- *'Designed relational SQLite schema with 6 relational tables, indexing, and automated JSON knowledge base seeding.'*\n"
                f"- *'Developed responsive React 18 frontend with Tailwind CSS, live health polling, and dynamic curriculum roadmaps.'*"
            )
            actionable_steps = [
                "Audit your GitHub profile: pin your top 2 capstone repositories with descriptive READMEs.",
                "Format resume bullet points using the Action-Verb + Tech-Stack + Quantifiable-Outcome formula.",
                "Ensure your LinkedIn profile clearly reflects your target domain: " + (context['preferred_domain'] or context['career_category']) + "."
            ]

        
        else:  # Custom query: question-aware offline guidance
            query = (custom_query or "").strip()
            q = query.lower()

            profile_skills = matched + partial
            skill_text = ", ".join(profile_skills[:5]) if profile_skills else "core programming and computer science fundamentals"
            priority_text = ", ".join(critical_gaps[:4]) if critical_gaps else ", ".join(missing[:4])
            if not priority_text:
                priority_text = "practical projects, problem-solving, and interview preparation"

            if any(word in q for word in ["job ready", "job-ready", "job ready hone", "kitne din", "how long", "ready for job", "employment"]):
                advice_markdown = (
                    f"### Your Job-Readiness Plan for {title}\n\n"
                    f"Hi {name}! Based on the current assessment, your measured skill match for "
                    f"**{title} is {match_pct:.1f}%**. This is a skills-profile score, not a prediction "
                    f"of whether or when you will get hired.\n\n"
                    "### How long could it take?\n"
                    "- **First 30 days:** Study consistently, strengthen fundamentals, and start one small project.\n"
                    "- **Days 31–60:** Build a more complete project using your target role's tools, and practise coding or domain questions.\n"
                    "- **Days 61–90:** Polish your portfolio and resume, practise interviews, and begin applying to suitable internships or entry-level roles.\n\n"
                    "These are planning milestones, not a guarantee. Your timeline depends on your starting level, "
                    "daily study time, project quality, interview preparation, and the roles you apply for.\n\n"
                    f"### What to focus on first\n"
                    f"- **Build on:** {skill_text}.\n"
                    f"- **Prioritise these gaps:** {priority_text}.\n"
                    "- **Create evidence:** Finish at least one relevant project, upload it to GitHub with a clear README, "
                    "and be ready to explain your design decisions.\n\n"
                    "### A realistic weekly routine\n"
                    "- Study and practise for 1–2 focused hours on most days, if your schedule allows.\n"
                    "- Spend time writing code, not only watching tutorials.\n"
                    "- Review your progress every week and adjust the plan to your weakest skills.\n\n"
                    "You can start applying before you feel completely ready. Keep improving your skills while applying, "
                    "and tailor each application to the role."
                )
                actionable_steps = [
                    "Start with the highest-priority skill gap listed in your assessment.",
                    "Choose one project related to the target career and build a small working version.",
                    "Prepare a resume and practise explaining your project aloud."
                ]

            elif any(word in q for word in ["resume", "cv", "portfolio", "linkedin"]):
                advice_markdown = (
                    f"### Resume and Portfolio Plan for {title}\n\n"
                    f"Highlight your relevant skills: **{skill_text}**.\n\n"
                    f"Use a project to demonstrate progress in: **{priority_text}**.\n\n"
                    "- Add your education, technical skills, projects, and relevant coursework.\n"
                    "- Describe projects using the problem, your approach, tools used, and verifiable results.\n"
                    "- Include working GitHub links and a clear README; never claim experience or results you cannot demonstrate.\n"
                    "- Tailor the skills and project descriptions to each job posting."
                )
                actionable_steps = [
                    "Write two or three clear bullet points for your strongest project.",
                    "Check that your GitHub repositories run and have setup instructions.",
                    "Tailor your resume to one entry-level job description."
                ]

            elif any(word in q for word in ["project", "capstone", "idea", "build"]):
                project_name = all_projects[0] if all_projects else f"{title} Portfolio Project"
                advice_markdown = (
                    f"### Project Suggestions for {title}\n\n"
                    f"**Start here:** {project_name}.\n\n"
                    f"- **Skills to demonstrate:** {skill_text}.\n"
                    f"- **Skills to practise:** {priority_text}.\n"
                    "- Build a small working version first, then add validation, tests, and documentation.\n"
                    "- Include screenshots or a demo, setup instructions, and an explanation of your technical choices.\n"
                    "- Keep the scope realistic for your current experience level."
                )
                actionable_steps = [
                    f"Write a one-paragraph problem statement for {project_name}.",
                    "Build and test the smallest useful version before adding extra features.",
                    "Document the project and publish it to GitHub when ready."
                ]

            elif any(word in q for word in ["interview", "interview questions", "placement", "aptitude"]):
                advice_markdown = (
                    f"### Interview Preparation for {title}\n\n"
                    f"Focus on **{skill_text}** and review these priority gaps: **{priority_text}**.\n\n"
                    "- Practise explaining programming fundamentals and the reasoning behind your solutions.\n"
                    "- Review SQL, data structures, debugging, and the concepts relevant to your target role.\n"
                    "- Prepare a clear explanation of one project: its purpose, architecture, challenges, and what you would improve.\n"
                    "- Practise mock interviews and concise examples of teamwork, learning, and problem-solving."
                )
                actionable_steps = [
                    "Practise a few role-relevant questions each day.",
                    "Prepare a two-minute explanation of your strongest project.",
                    "Review mistakes and revisit the underlying concepts."
                ]

            else:
                advice_markdown = (
                    f"### Guidance for Your Question\n\n"
                    f"**Your question:** {query or 'General career guidance'}\n\n"
                    f"Your selected target career is **{title}**, with a current assessment match of **{match_pct:.1f}%**. "
                    f"Your demonstrated skills include **{skill_text}**.\n\n"
                    f"**Recommended next focus:** {priority_text}.\n\n"
                    "Start with one priority rather than trying to learn everything at once. Study the fundamentals, "
                    "practise them in a small project, and review your progress weekly. Use the career roadmap on your "
                    "dashboard to choose the next topic. If your question is about a specific skill, exam, job role, or "
                    "deadline, include that detail for more targeted guidance."
                )
                actionable_steps = [
                    f"Review the roadmap for {title} and select one immediate learning goal.",
                    "Practise that goal with a small hands-on exercise.",
                    "Track your progress and reassess your next skill gap."
                ]


        return MentorResponse(
            career_title=title,
            career_slug=slug,
            prompt_type=prompt_type,
            provider="offline_rule_engine",
            model_used=None,
            advice_markdown=advice_markdown,
            actionable_steps=actionable_steps,
            suggested_resources=suggested_resources,
            disclaimer=(
                "Generated by the CareerAI built-in offline mentor engine using verified curriculum and skill-gap data. "
                "Google Gemini API key not configured or offline mode active."
            ),
            timestamp=datetime.now(timezone.utc).isoformat()
        )

    def _call_gemini_api(
        self,
        prompt_type: str,
        custom_query: Optional[str],
        context: Dict[str, Any]
    ) -> MentorResponse:
        """
        Call the modern Google GenAI API (google.genai SDK) with rich grounded context.
        """
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)

        system_instruction = (
            "You are CareerAI Senior Academic Mentor, an expert educational and technical career advisor "
            "for undergraduate computer science students (BCA, BSc, BTech). "
            "Your advice MUST be strictly grounded in the student's actual assessment scores, existing skills, "
            "and the provided university-grade curriculum roadmaps. "
            "Do NOT fabricate employment guarantees, exact market salary promises, or unaccredited certifications. "
            "Provide encouraging, highly structured, practical markdown advice with clear headings, bullet points, "
            "and realistic action items."
        )

        user_prompt = f"""
Student Profile:
- Name: {context['student_name']}
- Degree / Education: {context['education_level']}
- Experience Level: {context['experience_level']}
- Preferred Domain: {context['preferred_domain']}
- Stated Interests: {', '.join(context['interests']) if context['interests'] else 'General Computer Science'}
- Projects Summary: {context['projects_summary'] or 'Academic coursework projects'}
- Certifications: {', '.join(context['certifications']) if context['certifications'] else 'None'}

Target Career Profile:
- Title: {context['career_title']}
- Category: {context['career_category']}
- Industry Salary Benchmark: {context['salary_range']}
- Job Outlook: {context['job_outlook']}
- Evaluated Match Percentage: {context['match_percentage']:.1f}%

Skill Evaluation:
- Fully Matched Skills: {', '.join(context['matched_skills']) if context['matched_skills'] else 'None'}
- Partially Matched Skills: {', '.join(context['partially_matched_skills']) if context['partially_matched_skills'] else 'None'}
- Missing Skills: {', '.join(context['missing_skills']) if context['missing_skills'] else 'None'}
- Prioritized Skill Gaps: {context['skill_gaps']}
- Curriculum Roadmap Milestones: {context['roadmaps']}

Guidance Request:
- Intent / Prompt Type: {prompt_type}
- Specific Student Question: {custom_query or 'Provide comprehensive guidance for this prompt type.'}

Please respond with thorough, structured markdown guidance addressing the student's specific request.
"""

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.4,
            max_output_tokens=1500
        )

        response = client.models.generate_content(
            model=self.model_name,
            contents=user_prompt,
            config=config
        )

        raw_text = response.text or ""

        # Extract 2-3 quick actionable bullet points from the response or context
        actionable_steps = [
            f"Review the 4-stage curriculum roadmap for {context['career_title']}.",
            f"Focus your next project sprint on closing: {context['missing_skills'][0] if context['missing_skills'] else 'advanced architecture'}.",
            "Document your progress with weekly GitHub commits and test suites."
        ]

        all_courses = []
        for r in context.get("roadmaps", []):
            all_courses.extend(r.get("recommended_courses", []))

        return MentorResponse(
            career_title=context["career_title"],
            career_slug=context["career_slug"],
            prompt_type=prompt_type,
            provider="gemini",
            model_used=self.model_name,
            advice_markdown=raw_text,
            actionable_steps=actionable_steps,
            suggested_resources=all_courses[:4] if all_courses else ["Official Documentation & Tutorials"],
            disclaimer=(
                f"Generated by Google Gemini ({self.model_name}) grounded in your verified assessment profile. "
                "General educational guidance."
            ),
            timestamp=datetime.now(timezone.utc).isoformat()
        )

    def generate_advice(
        self,
        db: Session,
        request: MentorQueryRequest
    ) -> MentorResponse:
        """
        Public entrypoint: Retrieve context, try Gemini generative AI if configured,
        and automatically fall back to the offline rule engine if API key is missing or fails.
        """
        career = db.query(Career).filter(Career.slug == request.career_slug).first()
        if not career:
            # Fallback to first career if slug not found
            career = db.query(Career).first()

        context = self._build_context(career, request, db)

        # 1. Try Gemini API if API key is present
        if self.is_configured:
            try:
                logger.info("Attempting Gemini API generation for career %s (model: %s)", career.slug, self.model_name)
                return self._call_gemini_api(request.prompt_type, request.custom_query, context)
            except Exception as e:
                logger.warning(
                    "Gemini API call failed (%s). Gracefully activating offline fallback engine.",
                    str(e)
                )
                # Graceful fallback to offline engine
                fallback_res = self._generate_offline_fallback(request.prompt_type, request.custom_query, context)
                fallback_res.disclaimer = (
                    f"Generated by the CareerAI offline mentor engine. "
                    f"Gemini API was unavailable ({type(e).__name__}); core recommendations and advice remain fully functional."
                )
                return fallback_res

        # 2. Offline fallback engine (default when no API key configured)
        logger.info("Gemini API key not configured. Operating in offline rule engine mode.")
        return self._generate_offline_fallback(request.prompt_type, request.custom_query, context)
