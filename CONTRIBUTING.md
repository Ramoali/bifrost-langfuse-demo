# Contributing Guide

## Overview

This project uses a simple **feature-branch + pull-request** workflow.
`master` is always deployable. All work happens on short-lived branches.

---

## Branch Naming

| Type | Pattern | Example |
|---|---|---|
| Feature | `feat/<short-description>` | `feat/skill-gap-analysis` |
| Bug fix | `fix/<short-description>` | `fix/langfuse-cost-tracking` |
| Documentation | `docs/<short-description>` | `docs/bifrost-setup` |
| Refactor | `refactor/<short-description>` | `refactor/prompt-helpers` |
| Chore | `chore/<short-description>` | `chore/update-requirements` |

---

## Workflow

```bash
# 1. Always branch off latest master
git checkout master
git pull origin master
git checkout -b feat/your-feature

# 2. Make your changes
# ... edit files ...

# 3. Commit with a clear message (imperative mood)
git add <specific files>          # never git add -A blindly
git commit -m "feat: add skill gap analysis page"

# 4. Push and open a PR
git push -u origin feat/your-feature
# Then open a Pull Request on GitHub targeting master
```

---

## Commit Message Convention

Use **imperative mood**, 72-char subject line:

```
<type>: <short summary>

[optional body explaining WHY, not WHAT]
```

Types: `feat` · `fix` · `docs` · `refactor` · `chore` · `test`

Examples:
```
feat: add 0_Dashboard analytics page with cost tracking
fix: strip bifrost prefix from model name for langfuse cost lookup
docs: document bifrost otel plugin configuration
refactor: extract shared CSS into hr_platform/styles.py
```

---

## Code Organisation

```
bifrost-langfuse-demo/
├── Home.py                    # Streamlit entry point
├── pages/                     # One file per page (0_ prefix = menu order)
│   ├── 0_Dashboard.py
│   ├── 1_GitHub_Analysis.py
│   ├── 2_Candidate_Screening.py
│   ├── 3_Job_Matching.py
│   ├── 4_Interview_Prep.py
│   └── 5_Retention_Risk.py
├── hr_platform/               # All business logic (no Streamlit calls inside)
│   ├── __init__.py
│   ├── ai.py                  # LLM functions — one function per feature
│   ├── clients.py             # Singleton factories (Bifrost, Langfuse, GitHub)
│   ├── config.py              # Constants, sample data, prompt definitions
│   ├── github.py              # GitHub REST API helpers
│   └── styles.py              # Shared CSS injection
├── prompts/
│   └── setup.py               # One-time Langfuse prompt seeding script
├── scripts/                   # CLI demos and utilities (not part of the app)
├── data/
│   └── config.json            # Bifrost bootstrap config
├── docker-compose.yml
├── requirements.txt
├── .env.example               # Template — copy to .env and fill in secrets
└── README.md
```

### Rules

1. **`hr_platform/` has no Streamlit imports** — it must be importable outside Streamlit (e.g. in scripts or tests).
2. **All AI calls go through `hr_platform/ai.py`** — never call `client.chat.completions.create()` in a page file.
3. **All constants live in `hr_platform/config.py`** — no hardcoded URLs or model names in page files.
4. **One Langfuse prompt per feature** — name them `hr_<feature_name>`, seed with `prompts/setup.py`.
5. **Never commit `.env`** — all secrets stay in `.env` (gitignored). Update `.env.example` when adding new variables.

---

## Environment Setup (new team member)

```bash
# 1. Clone
git clone https://github.com/Ramoali/bifrost-langfuse-demo.git
cd bifrost-langfuse-demo

# 2. Copy and fill in secrets
cp .env.example .env
# Edit .env with your OPENROUTER_API_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_AUTH

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Start all infrastructure
docker compose up -d

# 5. Wait for services (Langfuse takes ~60s on first boot)
# Bifrost:  http://localhost:8080
# Langfuse: http://localhost:3001

# 6. Seed Langfuse prompts (run once)
python prompts/setup.py

# 7. Launch the app
streamlit run Home.py
```

---

## Adding a New Feature Page

1. Create `pages/<N>_<Page_Name>.py` (N = next available number).
2. Add an AI function in `hr_platform/ai.py` following the existing `_call_bifrost` pattern.
3. Add sample data to `hr_platform/config.py` if needed.
4. Add a prompt definition to `PROMPT_DEFINITIONS` in `config.py` and seed it with `prompts/setup.py`.
5. Call `inject_css()` at the top of the page (after `set_page_config`).

---

## Pull Request Checklist

- [ ] Branch is off latest `master`
- [ ] No secrets committed (`.env` stays local)
- [ ] `python prompts/setup.py` run if new prompts were added
- [ ] All new pages call `inject_css()` for consistent styling
- [ ] Constants added to `hr_platform/config.py`, not hardcoded
- [ ] PR description explains what changed and why
