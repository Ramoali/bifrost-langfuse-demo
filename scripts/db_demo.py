"""
db_demo.py — Bifrost Database Deep-Dive Demo Script
=====================================================
Run: python db_demo.py

Walks through:
  1. How Bifrost stores configuration (providers, plugins, settings)
  2. How every request is logged (the logs table)
  3. Retention window — what it is, how to change it
  4. How to stop storing request content (privacy mode)
  5. How to disable logging entirely for specific use cases
  6. Live queries showing real data from your running stack
"""

import subprocess
import sys
import os

# ── Colours ────────────────────────────────────────────────────────────────────
CYAN   = "\033[36m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

BIFROST_CONTAINER = "bifrost-langfuse-demo-bifrost-db-1"
LANGFUSE_CONTAINER = "bifrost-langfuse-demo-langfuse-db-1"

def header(title):
    print(f"\n{BOLD}{CYAN}{'='*65}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'='*65}{RESET}")

def section(title):
    print(f"\n{BOLD}{YELLOW}-- {title} --{RESET}")

def info(msg):
    print(f"  {GREEN}>{RESET} {msg}")

def note(msg):
    print(f"  {YELLOW}[!]{RESET} {msg}")

def sql(container, user, db, query, label=None):
    if label:
        print(f"\n  {CYAN}SQL:{RESET} {label}")
    result = subprocess.run(
        ["docker", "exec", container, "psql", "-U", user, "-d", db,
         "-c", query, "--pset=border=2"],
        capture_output=True, text=True
    )
    output = result.stdout.strip() or result.stderr.strip()
    for line in output.split("\n"):
        print(f"    {line}")
    return output

def pause(msg="Press Enter to continue..."):
    print(f"\n  {BOLD}>>> {msg}{RESET}")
    try:
        input()
    except EOFError:
        pass

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Database Architecture
# ══════════════════════════════════════════════════════════════════════════════
header("1. DATABASE ARCHITECTURE — What Bifrost Uses and Why")

info("Bifrost uses 2 storage backends, both configured in data/config.json:")
print("""
    +---------------------------+       +---------------------------+
    |   PostgreSQL (bifrost-db) |       |   Redis (bifrost-redis)   |
    |---------------------------|       |---------------------------|
    |  config_*  tables         |       |  Semantic cache vectors   |
    |  logs table               |       |  (embeddings stored here) |
    |  governance_* tables      |       |  TTL = 300 seconds        |
    |  routing_* tables         |       +---------------------------+
    +---------------------------+
""")

info("config.json maps each store to env vars — no secrets hardcoded:")
print("""
    config_store  -> type: postgres -> env.BIFROST_DB_HOST / PORT / USER / PASS
    logs_store    -> type: postgres -> same DB
    vector_store  -> type: redis    -> env.BIFROST_REDIS_ADDR
""")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Configuration Tables
# ══════════════════════════════════════════════════════════════════════════════
header("2. CONFIGURATION TABLES — Everything Set in the UI Lives Here")

section("config_providers — Your registered LLM providers")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT id, name, status, created_at FROM config_providers;",
    "Active providers")
info("When you add a provider in the Bifrost UI -> it writes a row here immediately.")
info("Columns include: network timeouts, retry config, concurrency limits, API key (encrypted).")

section("config_plugins — Active plugins (OTel, semantic cache, etc.)")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT id, name, enabled, config_json FROM config_plugins;",
    "Plugin configuration")
info("The OTel plugin (sends traces to Langfuse) is stored here as a JSON config row.")
info("Enabling/disabling a plugin in the UI = flipping the 'enabled' boolean in this table.")

section("config_client — Global gateway settings (1 master row)")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    """SELECT
         enable_logging,
         disable_content_logging,
         log_retention_days,
         drop_excess_requests,
         enforce_auth_on_inference,
         max_request_body_size_mb,
         initial_pool_size
       FROM config_client;""",
    "Global settings")
info("This single row controls the entire gateway behaviour.")

section("config_vector_store — Redis semantic cache settings")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT type, ttl_seconds, cache_by_model, cache_by_provider, config FROM config_vector_store;",
    "Vector store config")
info("TTL = 300s means cached responses expire after 5 minutes.")
info("When a request comes in, Bifrost embeds it with Ollama (nomic-embed-text),")
info("checks Redis for a similar embedding (similarity > 0.8), and returns cached answer.")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — The Logs Table
# ══════════════════════════════════════════════════════════════════════════════
header("3. THE LOGS TABLE — Every Request Written Here")

info("This is the core of Bifrost's observability. Every API call = 1 row.")
print("""
    +--------------------+--------------------------------------------------+
    | Column             | What it stores                                   |
    +--------------------+--------------------------------------------------+
    | id                 | Unique request UUID                              |
    | provider           | Which provider was used (openrouter, anthropic)  |
    | model              | Exact model name (openai/gpt-4o-mini)            |
    | status             | success / error / timeout                        |
    | latency            | End-to-end latency in ms                         |
    | prompt_tokens      | Input tokens counted                             |
    | completion_tokens  | Output tokens counted                            |
    | total_tokens       | prompt + completion                              |
    | cost               | Cost in USD (from governance_model_pricing)      |
    | input_history      | Full conversation messages (JSON)                |
    | output_message     | Full model response (JSON)                       |
    | number_of_retries  | Did it need to retry?                            |
    | fallback_index     | Did it fall back to another provider?            |
    | virtual_key_id     | Which scoped key was used (if any)               |
    | routing_rule_id    | Which routing rule matched                       |
    | cache_debug        | Was this a cache hit?                            |
    | stream             | Was it a streaming request?                      |
    | raw_request        | Full raw HTTP body (if enabled)                  |
    | raw_response       | Full raw HTTP response (if enabled)              |
    +--------------------+--------------------------------------------------+
""")

section("Current logs from your demo runs")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    """SELECT
         id,
         provider,
         model,
         status,
         latency || ' ms' AS latency,
         prompt_tokens,
         completion_tokens,
         '$' || cost AS cost,
         to_char(created_at, 'HH24:MI:SS') AS time
       FROM logs ORDER BY created_at;""",
    "All logged requests")
info("These 2 rows are from the app.py demo run you did earlier.")
info("The Bifrost UI dashboard reads exactly this table to draw all its charts.")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — RETENTION WINDOW
# ══════════════════════════════════════════════════════════════════════════════
header("4. RETENTION WINDOW — Controlling How Long Logs Are Kept")

section("Current retention setting")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT log_retention_days FROM config_client;",
    "log_retention_days")
info("Default is 30 days. Bifrost auto-deletes logs older than this on a scheduled job.")

section("What retention means in practice")
print("""
    log_retention_days = 30   ->  logs older than 30 days are purged automatically
    log_retention_days = 7    ->  1 week window (good for high-traffic production)
    log_retention_days = 1    ->  24h only (minimal storage, compliance use case)
    log_retention_days = 90   ->  3 months (audit trail requirement)
    log_retention_days = 0    ->  disable auto-purge (keep forever - use with caution)
""")

note("At 1000 requests/day, 30-day retention = ~30,000 rows in the logs table.")
note("Each row with full content logging is roughly 2-5 KB -> ~60-150 MB for 30 days.")
note("With content logging disabled, each row is ~500 bytes -> ~15 MB for 30 days.")

section("How to change the retention window")
print(f"""
    Option 1 — Via Bifrost UI:
      http://localhost:8080 -> Settings -> Client Config -> log_retention_days

    Option 2 — Direct SQL (takes effect immediately):
      UPDATE config_client SET log_retention_days = 7;

    Option 3 — Via Bifrost API:
      PUT /v1/config/client
      Body: {{"log_retention_days": 7}}
""")

section("DEMO: simulate changing retention to 7 days")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "UPDATE config_client SET log_retention_days = 7;",
    "Change retention to 7 days")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT log_retention_days FROM config_client;",
    "Verify change")
info("Retention is now 7 days. Reverting to 30 for this demo...")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "UPDATE config_client SET log_retention_days = 30;",
    "Revert to 30 days")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — CONTENT LOGGING CONTROL
# ══════════════════════════════════════════════════════════════════════════════
header("5. CONTENT LOGGING — Control What Gets Stored")

section("3 levels of logging control")
print("""
    LEVEL 1 — Disable content logging (metadata only, no prompts/responses)
    -------------------------------------------------------------------------
    enable_logging          = true
    disable_content_logging = true       <-- only stores tokens, latency, cost
                                             input_history and output_message = NULL
                                             Good for: GDPR, HIPAA, PII concerns

    LEVEL 2 — Disable logging entirely (no rows written at all)
    -------------------------------------------------------------------------
    enable_logging          = false      <-- no logs table writes at all
                                             Dashboard still works (realtime metrics)
                                             but no historical drill-down
                                             Good for: ultra-low latency, no storage budget

    LEVEL 3 — Full logging (default)
    -------------------------------------------------------------------------
    enable_logging          = true
    disable_content_logging = false      <-- stores everything including prompts/responses
                                             Good for: debugging, audit trails, evals
""")

section("Current state")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT enable_logging, disable_content_logging FROM config_client;",
    "Logging flags")

section("DEMO: enable privacy mode (content logging OFF)")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "UPDATE config_client SET disable_content_logging = true;",
    "Enable privacy mode")
info("Now requests will log: provider, model, tokens, cost, latency — but NOT the actual prompts/responses.")
info("After running app.py in this mode, input_history and output_message columns would be NULL.")

sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "UPDATE config_client SET disable_content_logging = false;",
    "Revert: re-enable content logging")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — GOVERNANCE TABLES (Rate Limits, Virtual Keys, Budgets)
# ══════════════════════════════════════════════════════════════════════════════
header("6. GOVERNANCE TABLES — Keys, Rate Limits, Budgets")

section("governance_virtual_keys — Scoped API keys per team/project")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    "SELECT id, name, description, is_active, created_at FROM governance_virtual_keys LIMIT 5;",
    "Virtual keys (empty = none created yet)")
info("Example: create 'team-analytics' key with 50k tokens/day limit.")
info("App uses this key -> Bifrost enforces the limit -> logs which key was used per request.")

section("governance_rate_limits — Token and request rate limits")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    """SELECT
         token_max_limit,
         token_reset_duration,
         token_current_usage,
         request_max_limit,
         request_reset_duration,
         request_current_usage
       FROM governance_rate_limits LIMIT 5;""",
    "Rate limits (empty = none created yet)")
info("token_reset_duration: 'minute', 'hour', 'day', 'month'")
info("token_current_usage is updated in real-time as requests come through.")

section("governance_model_pricing — Built-in pricing for cost calculation")
sql(BIFROST_CONTAINER, "bifrost", "bifrost",
    """SELECT COUNT(*) AS total_models_priced FROM governance_model_pricing;""",
    "How many models have pricing data?")
info("Bifrost ships with pricing for 1000s of models.")
info("This is how the 'cost' column in logs gets populated automatically.")
info("You can override prices via governance_model_pricing for enterprise agreements.")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7 — LANGFUSE DB (Comparison)
# ══════════════════════════════════════════════════════════════════════════════
header("7. LANGFUSE DATABASE — The Application Layer (Comparison)")

section("What Langfuse stores that Bifrost does NOT")
sql(LANGFUSE_CONTAINER, "langfuse", "langfuse",
    "SELECT id, name, version, prompt FROM prompts ORDER BY created_at DESC LIMIT 5;",
    "Prompt versions in Langfuse")
info("Langfuse owns prompt versioning — Bifrost has no concept of 'version 1 vs version 2'.")

section("Langfuse key tables")
print("""
    traces           -> top-level trace per request (name, session, tags, metadata)
    observations     -> the actual LLM call span (tokens, latency, model, input/output)
    scores           -> numeric evals: latency_ms, word_count, quality (you set these)
    prompts          -> prompt text + version history
    trace_sessions   -> groups all traces by session_id (for A/B comparison)
    datasets         -> eval datasets and benchmark runs
    score_configs    -> define custom scoring criteria
""")

note("Bifrost sees: tokens and HTTP. Langfuse sees: prompt version, scores, sessions.")
note("They are complementary — Bifrost at the network layer, Langfuse at the app layer.")

pause()

# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
header("SUMMARY — Key Points for Manager")

print(f"""
  {BOLD}Storage Architecture:{RESET}
    - Config (providers, plugins, settings) -> Postgres config_* tables
    - Every request log                     -> Postgres logs table
    - Semantic cache vectors                -> Redis (TTL controlled)

  {BOLD}Retention Window:{RESET}
    - Default: 30 days (auto-purge via scheduled job)
    - Configurable: 1 day to forever (0 = keep forever)
    - Change via: Bifrost UI / direct SQL / REST API

  {BOLD}Storage Control (3 modes):{RESET}
    - Full logging    -> prompts + responses + metadata stored
    - Privacy mode    -> metadata only (no prompts/responses) for GDPR/HIPAA
    - Logging off     -> nothing stored (realtime metrics only)

  {BOLD}Cost Tracking:{RESET}
    - Built-in pricing for 1000s of models (governance_model_pricing)
    - Cost auto-calculated per request and stored in logs.cost
    - Set budgets per team/key via governance_budgets

  {BOLD}Databases at a glance:{RESET}
    - Bifrost DB  (39 tables) -> infrastructure: who, what model, how long, cost
    - Langfuse DB (64 tables) -> application: which prompt version, scores, sessions
    - Redis                   -> semantic cache vectors (short TTL, ephemeral)

  {BOLD}URLs:{RESET}
    Bifrost UI   -> http://localhost:8080
    Langfuse UI  -> http://localhost:3001
    Adminer DB   -> http://localhost:8081
                    Server: bifrost-db | User: bifrost | Pass: bifrost | DB: bifrost
""")
