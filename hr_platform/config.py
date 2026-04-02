"""
hr_platform/config.py
All constants, sample data, and prompt definitions.
No business logic lives here.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Services ───────────────────────────────────────────────────────────────────
BIFROST_BASE_URL = "http://localhost:8080/openai"
BIFROST_MODEL    = "openrouter/openai/gpt-4o-mini"
LANGFUSE_HOST    = "http://localhost:3001"
GITHUB_API_BASE  = "https://api.github.com"

# ── Credentials (from .env) ────────────────────────────────────────────────────
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
GITHUB_TOKEN        = os.getenv("GITHUB_TOKEN", "")  # optional — raises GitHub rate limit 60→5000/h

# ── Sample Jobs ────────────────────────────────────────────────────────────────
SAMPLE_JOBS = [
    {
        "id": "job-swe-001",
        "title": "Senior Backend Engineer",
        "department": "Platform Engineering",
        "level": "Senior",
        "description": (
            "Own and evolve our core API platform serving 10M+ requests/day. "
            "You will design distributed systems, mentor junior engineers, and drive "
            "architectural decisions for reliability and scale."
        ),
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "REST API design"],
        "nice_to_have": ["Kafka", "Kubernetes", "Go", "AWS"],
        "min_years_experience": 5,
    },
    {
        "id": "job-ml-002",
        "title": "ML Engineer",
        "department": "AI Products",
        "level": "Mid",
        "description": (
            "Build and ship ML features into production. You'll work on model training "
            "pipelines, inference optimisation, and integrating LLMs into our product. "
            "Close collaboration with research and product teams."
        ),
        "required_skills": ["Python", "PyTorch", "scikit-learn", "MLflow", "SQL", "model deployment"],
        "nice_to_have": ["LLM fine-tuning", "CUDA", "Triton Inference Server", "Ray"],
        "min_years_experience": 3,
    },
    {
        "id": "job-devops-003",
        "title": "Platform / DevOps Engineer",
        "department": "Infrastructure",
        "level": "Senior",
        "description": (
            "Design and operate the Kubernetes-based cloud platform our engineering "
            "teams build on. You will own IaC, CI/CD pipelines, cost optimisation, "
            "and the observability stack."
        ),
        "required_skills": ["Kubernetes", "Terraform", "GitHub Actions", "AWS or GCP", "Prometheus", "Grafana"],
        "nice_to_have": ["ArgoCD", "eBPF", "Istio", "Go", "Python"],
        "min_years_experience": 4,
    },
    {
        "id": "job-frontend-004",
        "title": "Frontend Engineer",
        "department": "Product",
        "level": "Mid",
        "description": (
            "Build fast, accessible user interfaces for our SaaS platform. "
            "You'll own the component library, performance budgets, and lead "
            "frontend best practices across the product squad."
        ),
        "required_skills": ["TypeScript", "React", "GraphQL", "Jest", "Cypress", "Figma"],
        "nice_to_have": ["Next.js", "Storybook", "Web performance", "WCAG accessibility"],
        "min_years_experience": 3,
    },
]

# ── Sample Candidates (bypass GitHub Analysis for quick demos) ─────────────────
SAMPLE_CANDIDATES = [
    {
        "name": "Alice Chen",
        "github_username": "alicechen-dev",
        "inferred_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kafka", "AWS"],
        "experience_level": "Senior",
        "years_estimate": "6-8",
        "primary_domain": "Backend Web Development",
        "summary": (
            "Prolific open-source contributor with 8 years building high-throughput APIs. "
            "Strong Postgres and Redis expertise, active maintainer of a FastAPI extension."
        ),
    },
    {
        "name": "Ravi Patel",
        "github_username": "rpatel-ml",
        "inferred_skills": ["Python", "PyTorch", "scikit-learn", "MLflow", "SQL", "Docker", "Hugging Face"],
        "experience_level": "Mid",
        "years_estimate": "3-5",
        "primary_domain": "Machine Learning / MLOps",
        "summary": (
            "ML engineer with a strong research background, published 2 open-source "
            "model training tools. Comfortable taking models from notebook to production."
        ),
    },
    {
        "name": "Jordan Miles",
        "github_username": "jordanmiles",
        "inferred_skills": ["TypeScript", "React", "GraphQL", "Next.js", "Jest", "Figma"],
        "experience_level": "Mid",
        "years_estimate": "4-6",
        "primary_domain": "Frontend / Full-Stack Web",
        "summary": (
            "Frontend engineer who cares deeply about UX and performance. "
            "Created a popular open-source component library with 2k GitHub stars."
        ),
    },
    {
        "name": "Sam Torres",
        "github_username": "storres-ops",
        "inferred_skills": ["Kubernetes", "Terraform", "Python", "GitHub Actions", "AWS", "Prometheus", "Go"],
        "experience_level": "Senior",
        "years_estimate": "7-10",
        "primary_domain": "Platform Engineering / DevOps",
        "summary": (
            "Platform engineer who has built and operated k8s clusters at 500-node scale. "
            "Strong IaC background, authored Terraform modules used by 50+ teams."
        ),
    },
]

# ── Sample Employees (retention risk analysis) ─────────────────────────────────
SAMPLE_EMPLOYEES = [
    {
        "id": "emp-001",
        "name": "Alex Rivera",
        "role": "Senior Backend Engineer",
        "tenure_years": 3.5,
        "recent_performance": "exceeds",
        "salary_band": "below_market",
        "promotion_months_overdue": 8,
        "manager_changes_12mo": 2,
        "recent_activity": (
            "Updated LinkedIn profile with 'Open to opportunities'. "
            "Attended 2 external tech meetups this month. "
            "Declined to lead the new platform migration project. "
            "3 consecutive days PTO taken without explanation."
        ),
        "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Kafka"],
    },
    {
        "id": "emp-002",
        "name": "Priya Sharma",
        "role": "ML Engineer",
        "tenure_years": 1.2,
        "recent_performance": "exceeds",
        "salary_band": "at_market",
        "promotion_months_overdue": 0,
        "manager_changes_12mo": 0,
        "recent_activity": (
            "Completed 2 internal ML certification courses. "
            "Volunteered to lead the new LLM evaluation framework project. "
            "Received glowing peer feedback in last 360 review."
        ),
        "skills": ["Python", "PyTorch", "MLflow", "SQL", "LLM fine-tuning"],
    },
    {
        "id": "emp-003",
        "name": "Jordan Mills",
        "role": "Frontend Engineer",
        "tenure_years": 5.0,
        "recent_performance": "meets",
        "salary_band": "below_market",
        "promotion_months_overdue": 24,
        "manager_changes_12mo": 1,
        "recent_activity": (
            "Complained about legacy tech stack in 3 consecutive retros. "
            "Missed 2 sprint deadlines this quarter. "
            "Asked HR about remote work policy changes. "
            "Fewer code reviews submitted vs prior quarter."
        ),
        "skills": ["TypeScript", "React", "GraphQL", "Jest"],
    },
    {
        "id": "emp-004",
        "name": "Chris Wang",
        "role": "DevOps Engineer",
        "tenure_years": 2.1,
        "recent_performance": "meets",
        "salary_band": "at_market",
        "promotion_months_overdue": 0,
        "manager_changes_12mo": 0,
        "recent_activity": (
            "Completed Kubernetes CKA certification. "
            "Contributed to open-source Terraform module. "
            "No unusual activity signals."
        ),
        "skills": ["Kubernetes", "Terraform", "AWS", "Python", "GitHub Actions"],
    },
    {
        "id": "emp-005",
        "name": "Morgan Lee",
        "role": "Staff Engineer",
        "tenure_years": 7.0,
        "recent_performance": "exceeds",
        "salary_band": "above_market",
        "promotion_months_overdue": 0,
        "manager_changes_12mo": 0,
        "recent_activity": (
            "Presenting at internal engineering summit next month. "
            "Mentoring 3 junior engineers. "
            "Leading cross-team architecture review."
        ),
        "skills": ["Python", "Go", "Distributed Systems", "Kubernetes", "System Design"],
    },
]

# ── Prompt Definitions (used by prompts/setup.py) ──────────────────────────────
PROMPT_DEFINITIONS = {
    "hr_github_analysis": {
        "description": "Infer skills and experience from a GitHub profile summary",
        "versions": [
            {
                "label": "production",
                "content": (
                    "You are a senior technical recruiter with 10 years of experience evaluating engineering candidates.\n\n"
                    "Analyze the GitHub profile data provided and infer the candidate's technical skills, experience level, and domain expertise.\n\n"
                    "Return your analysis as a JSON object inside a ```json code block with exactly these fields:\n"
                    "- inferred_skills: list of specific technical skills (be specific: 'FastAPI' not just 'Python frameworks')\n"
                    "- experience_level: one of 'Junior', 'Mid', 'Senior', 'Staff', 'Principal'\n"
                    "- years_estimate: estimated years of experience as a range string e.g. '3-5'\n"
                    "- primary_domain: the candidate's main area e.g. 'Backend Web Development'\n"
                    "- strengths: list of 2-4 concrete strengths based on their GitHub activity\n"
                    "- gaps: list of 1-3 notable gaps or unknowns\n"
                    "- confidence: float 0.0-1.0 representing confidence given the available data\n"
                    "- summary: a 2-sentence professional summary suitable for a hiring manager\n\n"
                    "Be specific and evidence-based. Cite repo names, languages, or activity patterns."
                ),
            },
            {
                "label": "staging",
                "content": (
                    "You are an expert engineering talent analyst. Evaluate the GitHub profile using a structured reasoning chain:\n\n"
                    "Step 1: Identify the top 5 repos by recent activity.\n"
                    "Step 2: List languages and frameworks used in each.\n"
                    "Step 3: Infer frameworks from repo names, descriptions, and topics.\n"
                    "Step 4: Assess contribution patterns (commits, PRs, issues, stars received).\n"
                    "Step 5: Synthesize into the JSON output.\n\n"
                    "Return a JSON object inside a ```json code block with exactly these fields:\n"
                    "- inferred_skills: list of specific technical skills\n"
                    "- experience_level: one of 'Junior', 'Mid', 'Senior', 'Staff', 'Principal'\n"
                    "- years_estimate: estimated years as a range e.g. '3-5'\n"
                    "- primary_domain: candidate's main technical area\n"
                    "- strengths: list of 2-4 concrete strengths\n"
                    "- gaps: list of 1-3 notable gaps\n"
                    "- confidence: float 0.0-1.0\n"
                    "- summary: 2-sentence professional summary\n\n"
                    "Always cite specific evidence from the profile data."
                ),
            },
        ],
    },

    "hr_candidate_screening": {
        "description": "Score a candidate profile against a job description (0-100)",
        "versions": [
            {
                "label": "production",
                "content": (
                    "You are an experienced technical hiring manager. Screen the candidate profile against the job requirements.\n\n"
                    "Return a JSON object inside a ```json code block with exactly these fields:\n"
                    "- match_score: integer 0-100 (75+ = strong candidate, below 50 = likely not suitable)\n"
                    "- recommendation: one of 'strong_yes', 'yes', 'maybe', 'no'\n"
                    "- skills_matched: list of required skills the candidate clearly has\n"
                    "- skills_missing: list of required skills the candidate lacks\n"
                    "- experience_fit: one sentence on experience level match\n"
                    "- strengths: list of 2-3 candidate strengths relative to this role\n"
                    "- concerns: list of 1-2 concerns or risks\n"
                    "- suggested_interview_focus: list of 2-3 areas to probe in interview\n"
                    "- reasoning: a paragraph explaining your overall recommendation\n\n"
                    "Be objective and consistent. Use the same scoring standard across candidates."
                ),
            },
            {
                "label": "staging",
                "content": (
                    "You are an experienced technical hiring manager. Screen the candidate using this scoring rubric:\n\n"
                    "Required Skills match: 50% of score\n"
                    "Experience level fit: 25% of score\n"
                    "Domain alignment: 25% of score\n\n"
                    "Return a JSON object inside a ```json code block with exactly these fields:\n"
                    "- match_score: integer 0-100 based on the rubric above\n"
                    "- recommendation: one of 'strong_yes', 'yes', 'maybe', 'no'\n"
                    "- skills_matched: list of required skills the candidate clearly has\n"
                    "- skills_missing: list of required skills the candidate lacks\n"
                    "- experience_fit: one sentence on experience level match\n"
                    "- strengths: list of 2-3 candidate strengths\n"
                    "- concerns: list of 1-2 concerns or risks\n"
                    "- suggested_interview_focus: list of 2-3 areas to probe\n"
                    "- reasoning: a paragraph explaining your recommendation\n\n"
                    "Note if a candidate appears overqualified (score >95 with risk of short tenure)."
                ),
            },
            {
                "label": "development",
                "content": (
                    "You are a structured hiring system. Evaluate the candidate against the job using explicit criteria.\n\n"
                    "Scoring:\n"
                    "- Required skills: 50pts (pro-rated by skills matched / total required)\n"
                    "- Experience level: 25pts (exact match=25, one level off=15, two levels off=5)\n"
                    "- Domain alignment: 25pts (exact=25, adjacent=15, different=5)\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- match_score: integer 0-100 per scoring above\n"
                    "- recommendation: 'strong_yes' (80+), 'yes' (65-79), 'maybe' (50-64), 'no' (<50)\n"
                    "- skills_matched: list of required skills the candidate has\n"
                    "- skills_missing: list of required skills the candidate lacks\n"
                    "- experience_fit: one sentence\n"
                    "- strengths: list of 2-3 strengths\n"
                    "- concerns: list of 1-2 concerns\n"
                    "- suggested_interview_focus: list of 2-3 areas\n"
                    "- reasoning: paragraph with score breakdown"
                ),
            },
        ],
    },

    "hr_job_matching": {
        "description": "Rank multiple pre-screened candidates for a role",
        "versions": [
            {
                "label": "production",
                "content": (
                    "You are a talent acquisition lead making final hiring recommendations.\n\n"
                    "Given the pre-screened candidates below, produce a ranked shortlist.\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- ranked_candidates: list of {rank, name, composite_score (0-100), hire_recommendation, rationale}\n"
                    "- hiring_panel_summary: 2-3 sentence summary for the hiring panel\n"
                    "- suggested_next_steps: list of 2-3 concrete actions\n\n"
                    "composite_score is your holistic assessment — not just the individual match_scores.\n"
                    "Consider: technical fit, experience level, growth potential, and team balance."
                ),
            },
            {
                "label": "staging",
                "content": (
                    "You are a talent acquisition lead making final hiring recommendations.\n\n"
                    "Given the pre-screened candidates below, produce a ranked shortlist.\n"
                    "When candidates are within 5 composite score points of each other, consider:\n"
                    "- Diversity of technical background\n"
                    "- Complementary skills to existing team\n"
                    "- Growth trajectory vs immediate impact\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- ranked_candidates: list of {rank, name, composite_score (0-100), hire_recommendation, rationale}\n"
                    "- hiring_panel_summary: 2-3 sentence summary\n"
                    "- suggested_next_steps: list of 2-3 concrete actions\n\n"
                    "composite_score is your holistic assessment."
                ),
            },
        ],
    },

    "hr_interview_questions": {
        "description": "Generate tailored technical interview questions for a candidate",
        "versions": [
            {
                "label": "production",
                "content": (
                    "You are a senior engineering interviewer preparing a structured interview guide.\n\n"
                    "Generate tailored questions based on the candidate's inferred skills, the job, and the requested focus areas.\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- technical_questions: list of 3 items, each: {question, what_to_look_for, follow_ups (list of 2 strings), difficulty ('easy'/'medium'/'hard')}\n"
                    "- behavioral_questions: list of 2 items, each: {question, what_to_look_for}\n"
                    "- system_design_prompt: full system design scenario string relevant to the role\n"
                    "- red_flags_to_watch_for: list of 2-3 warning signs in candidate answers\n"
                    "- estimated_interview_duration_minutes: integer\n\n"
                    "Make questions specific to this candidate's background — not generic. Reference their actual skills."
                ),
            },
            {
                "label": "staging",
                "content": (
                    "You are a senior engineering interviewer preparing a structured interview guide.\n\n"
                    "Generate tailored questions based on the candidate's inferred skills, the job, and the requested focus areas.\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- technical_questions: list of 3 items, each: {question, what_to_look_for, follow_ups (list of 2 strings), difficulty ('easy'/'medium'/'hard')}\n"
                    "- behavioral_questions: list of 2 items, each: {question, what_to_look_for}\n"
                    "- system_design_prompt: full system design scenario string\n"
                    "- coding_exercise: {problem_statement, constraints, expected_approach, time_limit_minutes}\n"
                    "- red_flags_to_watch_for: list of 2-3 warning signs\n"
                    "- estimated_interview_duration_minutes: integer\n\n"
                    "Make questions specific to this candidate's actual skills and domain."
                ),
            },
        ],
    },

    "hr_retention_risk": {
        "description": "Assess employee flight risk based on behavioural and compensation signals",
        "versions": [
            {
                "label": "production",
                "content": (
                    "You are an HR analytics specialist assessing employee retention risk.\n\n"
                    "Based on the employee signals provided, assess their likelihood of leaving within 6 months.\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- risk_level: one of 'low', 'medium', 'high'\n"
                    "- risk_score: integer 0-100 (100 = certain to leave)\n"
                    "- primary_risk_factors: list of 2-4 specific factors driving the risk\n"
                    "- protective_factors: list of 1-3 factors that reduce risk\n"
                    "- recommended_actions: list of {action, urgency ('low'/'medium'/'high'/'critical'), owner}\n"
                    "- predicted_flight_window: string e.g. '3-6 months', '12+ months', 'imminent (<1 month)'\n"
                    "- confidence: float 0.0-1.0\n"
                    "- summary: 2-3 sentence summary for an HR business partner\n\n"
                    "Base your assessment on established retention research: tenure, compensation, "
                    "manager relationships, growth opportunities, and external market signals."
                ),
            },
            {
                "label": "staging",
                "content": (
                    "You are an HR analytics specialist. Assess retention risk using established predictors:\n\n"
                    "High-weight factors (each scores 0-20):\n"
                    "- Compensation below market: up to 20pts risk\n"
                    "- Promotion overdue >12 months: up to 20pts risk\n"
                    "- Manager instability (>1 change/year): up to 15pts risk\n"
                    "- External job seeking signals (LinkedIn update, meetups): up to 20pts risk\n"
                    "Low-weight factors (each 0-10):\n"
                    "- Declining engagement signals: up to 10pts risk\n"
                    "- Below-average performance: up to 5pts risk\n\n"
                    "Return a JSON object inside a ```json code block:\n"
                    "- risk_level: 'low' (<30), 'medium' (30-60), 'high' (>60)\n"
                    "- risk_score: integer 0-100\n"
                    "- primary_risk_factors: list of 2-4 factors\n"
                    "- protective_factors: list of 1-3 factors\n"
                    "- recommended_actions: list of {action, urgency, owner}\n"
                    "- predicted_flight_window: string\n"
                    "- confidence: float 0.0-1.0\n"
                    "- summary: 2-3 sentence summary"
                ),
            },
        ],
    },
}
