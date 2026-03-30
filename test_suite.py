"""
test_suite.py — Langfuse observability + prompt versioning + Bifrost vs LiteLLM benchmark

What this script does:
  1. TRACE TEST       — single traced call through Bifrost, visible in Langfuse with full metrics
  2. PROMPT VERSIONS  — runs the same question against every published version of a prompt,
                        scores each response, lets you compare in Langfuse
  3. GATEWAY BENCH    — sends identical calls through Bifrost and LiteLLM, records latency +
                        token usage as Langfuse scores so you can compare side-by-side

Run:
  pip install -r requirements.txt litellm
  python test_suite.py
"""

import os
import sys
import time
import statistics
from dotenv import load_dotenv

load_dotenv()

# ── Config ─────────────────────────────────────────────────────────────────────
LANGFUSE_HOST    = "http://localhost:3000"
BIFROST_BASE_URL = "http://localhost:8080/openai"
LITELLM_MODEL    = "openrouter/openai/gpt-4o-mini"   # LiteLLM uses provider/model format
BIFROST_MODEL    = "openrouter/openai/gpt-4o-mini"   # Bifrost: provider-name/openai-model
PROMPT_NAME      = "demo-assistant"
BENCH_REPEATS    = 3   # calls per gateway for the benchmark

TEST_QUESTIONS = [
    "What is an LLM gateway and why would I use one?",
    "Explain prompt versioning in two sentences.",
    "What is observability in AI systems?",
]

# ── Shared clients ─────────────────────────────────────────────────────────────

def get_langfuse():
    from langfuse import Langfuse
    return Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=LANGFUSE_HOST,
    )

def get_bifrost_client():
    from openai import OpenAI
    return OpenAI(base_url=BIFROST_BASE_URL, api_key="dummy")

def get_litellm_direct_client():
    """LiteLLM calling OpenRouter directly (no gateway)."""
    from openai import OpenAI
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.getenv("OPENROUTER_API_KEY"),
    )

# ── Helpers ────────────────────────────────────────────────────────────────────

def separator(title: str):
    print(f"\n{'═' * 60}")
    print(f"  {title}")
    print('═' * 60)

def fetch_all_prompt_versions(langfuse) -> list[dict]:
    """Return list of {version, prompt} dicts for all versions of PROMPT_NAME."""
    versions = []
    v = 1
    while True:
        try:
            obj = langfuse.get_prompt(PROMPT_NAME, version=v)
            versions.append({"version": v, "prompt": obj.prompt})
            v += 1
        except Exception:
            break
    return versions

# ══════════════════════════════════════════════════════════════════════════════
# TEST 1: Single traced call via Bifrost → see full metrics in Langfuse
# ══════════════════════════════════════════════════════════════════════════════

def test_traced_call(langfuse, bifrost_client):
    separator("TEST 1 — Single traced call (Bifrost → Langfuse)")

    question = TEST_QUESTIONS[0]
    system_prompt = "You are a concise AI assistant."

    # Create a Langfuse trace manually so we can attach metadata + scores
    trace = langfuse.trace(
        name="test-traced-call",
        input={"question": question},
        metadata={"gateway": "bifrost", "model": BIFROST_MODEL},
        tags=["test", "bifrost"],
    )

    # Langfuse generation span — records token usage, latency, prompt/response
    generation = trace.generation(
        name="bifrost-completion",
        model=BIFROST_MODEL,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": question},
        ],
    )

    t0 = time.time()
    response = bifrost_client.chat.completions.create(
        model=BIFROST_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": question},
        ],
    )
    latency_ms = (time.time() - t0) * 1000
    answer = response.choices[0].message.content

    # End generation with output + token counts
    generation.end(
        output=answer,
        usage={
            "input":  response.usage.prompt_tokens,
            "output": response.usage.completion_tokens,
        },
    )

    # Attach a numeric score (length heuristic as a stand-in for quality)
    trace.score(name="response_length", value=len(answer), comment="character count")
    trace.update(output={"answer": answer})

    print(f"  Question : {question}")
    print(f"  Answer   : {answer[:120]}...")
    print(f"  Latency  : {latency_ms:.0f} ms")
    print(f"  Tokens   : {response.usage.prompt_tokens} in / {response.usage.completion_tokens} out")
    print(f"\n  → View trace: {LANGFUSE_HOST}/traces")

    langfuse.flush()
    return trace.id


# ══════════════════════════════════════════════════════════════════════════════
# TEST 2: Prompt versioning — compare every version of "demo-assistant"
# ══════════════════════════════════════════════════════════════════════════════

def test_prompt_versioning(langfuse, bifrost_client):
    separator("TEST 2 — Prompt versioning comparison")

    versions = fetch_all_prompt_versions(langfuse)

    if not versions:
        print(f"  [Skip] No versions found for prompt '{PROMPT_NAME}'.")
        print(f"  Create at least one version in Langfuse → Prompts → New Prompt")
        print(f"  Name: {PROMPT_NAME}")
        return

    print(f"  Found {len(versions)} version(s) of '{PROMPT_NAME}'")
    question = TEST_QUESTIONS[0]

    results = []

    for v in versions:
        trace = langfuse.trace(
            name=f"prompt-version-{v['version']}",
            input={"question": question},
            metadata={"prompt_version": v["version"], "gateway": "bifrost"},
            tags=["prompt-versioning", f"v{v['version']}"],
        )

        generation = trace.generation(
            name="completion",
            model=BIFROST_MODEL,
            prompt=langfuse.get_prompt(PROMPT_NAME, version=v["version"]),  # links trace to prompt
            input=[
                {"role": "system", "content": v["prompt"]},
                {"role": "user",   "content": question},
            ],
        )

        t0 = time.time()
        response = bifrost_client.chat.completions.create(
            model=BIFROST_MODEL,
            messages=[
                {"role": "system", "content": v["prompt"]},
                {"role": "user",   "content": question},
            ],
        )
        latency_ms = (time.time() - t0) * 1000
        answer = response.choices[0].message.content

        generation.end(
            output=answer,
            usage={
                "input":  response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
            },
        )

        # Score: word count as a rough "verbosity" metric per version
        word_count = len(answer.split())
        trace.score(name="word_count",    value=word_count)
        trace.score(name="latency_ms",    value=round(latency_ms))
        trace.score(name="output_tokens", value=response.usage.completion_tokens)
        trace.update(output={"answer": answer})

        results.append({
            "version":  v["version"],
            "latency":  latency_ms,
            "words":    word_count,
            "tokens":   response.usage.completion_tokens,
            "answer":   answer,
        })

        print(f"\n  ── Version {v['version']} ──────────────────────────────")
        print(f"  System  : {v['prompt'][:80]}...")
        print(f"  Answer  : {answer[:100]}...")
        print(f"  Latency : {latency_ms:.0f} ms | Words: {word_count} | Tokens out: {response.usage.completion_tokens}")

    print(f"\n  → Compare versions in Langfuse: {LANGFUSE_HOST}/prompts/{PROMPT_NAME}")
    print(f"    Filter traces by tag 'prompt-versioning' to see all runs side-by-side.")

    langfuse.flush()
    return results


# ══════════════════════════════════════════════════════════════════════════════
# TEST 3: Bifrost vs LiteLLM benchmark
# ══════════════════════════════════════════════════════════════════════════════

def bench_gateway(name: str, client, model: str, messages: list, langfuse, session_id: str):
    """Run BENCH_REPEATS calls through one gateway, return list of latency_ms."""
    latencies = []
    for i in range(BENCH_REPEATS):
        trace = langfuse.trace(
            name=f"bench-{name}-{i+1}",
            session_id=session_id,
            input={"messages": messages},
            metadata={"gateway": name, "run": i + 1},
            tags=["benchmark", name],
        )
        generation = trace.generation(
            name="completion",
            model=model,
            input=messages,
        )

        t0 = time.time()
        response = client.chat.completions.create(model=model, messages=messages)
        latency_ms = (time.time() - t0) * 1000
        answer = response.choices[0].message.content

        generation.end(
            output=answer,
            usage={
                "input":  response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
            },
        )
        trace.score(name="latency_ms",    value=round(latency_ms))
        trace.score(name="output_tokens", value=response.usage.completion_tokens)
        trace.update(output={"answer": answer})

        latencies.append(latency_ms)
        print(f"    [{name}] run {i+1}/{BENCH_REPEATS}: {latency_ms:.0f} ms — {response.usage.completion_tokens} tok out")

    return latencies


def test_gateway_benchmark(langfuse):
    separator("TEST 3 — Bifrost vs LiteLLM (direct) benchmark")

    try:
        import litellm  # noqa: F401 — just checking it's installed
    except ImportError:
        print("  [Skip] litellm not installed. Run:  pip install litellm")
        print("         Then re-run this script.")
        return

    bifrost_client = get_bifrost_client()
    litellm_client  = get_litellm_direct_client()

    messages = [
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user",   "content": "Explain what an LLM gateway does in one paragraph."},
    ]

    # Use a shared session_id so both sets of traces group together in Langfuse
    session_id = f"bench-{int(time.time())}"
    print(f"\n  Session ID (filter by this in Langfuse): {session_id}")
    print(f"  Repeats per gateway: {BENCH_REPEATS}\n")

    print("  ── Bifrost ──────────────────────────────────────────")
    bifrost_latencies = bench_gateway(
        "bifrost", bifrost_client, BIFROST_MODEL, messages, langfuse, session_id
    )

    print("\n  ── LiteLLM (direct to OpenRouter) ───────────────────")
    litellm_latencies = bench_gateway(
        "litellm", litellm_client, "openai/gpt-4o-mini", messages, langfuse, session_id
    )

    # Summary
    print("\n  ── Results ──────────────────────────────────────────")
    def stats(label, lats):
        print(f"  {label:12s}  avg={statistics.mean(lats):.0f}ms  "
              f"min={min(lats):.0f}ms  max={max(lats):.0f}ms  "
              f"p50={statistics.median(lats):.0f}ms")

    stats("Bifrost",  bifrost_latencies)
    stats("LiteLLM",  litellm_latencies)

    overhead = statistics.mean(bifrost_latencies) - statistics.mean(litellm_latencies)
    print(f"\n  Gateway overhead (Bifrost − LiteLLM avg): {overhead:+.0f} ms")
    print(f"\n  → Filter Langfuse by session '{session_id}' to compare traces:")
    print(f"    {LANGFUSE_HOST}/sessions")

    langfuse.flush()


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════

def main():
    # Preflight
    missing = [v for v in ["LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "OPENROUTER_API_KEY"]
               if not os.getenv(v)]
    if missing:
        print(f"[ERROR] Missing env vars: {', '.join(missing)}")
        sys.exit(1)

    langfuse       = get_langfuse()
    bifrost_client = get_bifrost_client()

    print("\n  Starting test suite — all results will appear in Langfuse")
    print(f"  Dashboard: {LANGFUSE_HOST}\n")

    # Run all three tests
    test_traced_call(langfuse, bifrost_client)
    test_prompt_versioning(langfuse, bifrost_client)
    test_gateway_benchmark(langfuse)

    separator("ALL TESTS COMPLETE")
    print(f"""
  What to look at in Langfuse ({LANGFUSE_HOST}):

  Traces page    → see every call, latency, token cost, model
  Sessions page  → filter by session ID to compare gateway runs side-by-side
  Prompts page   → click '{PROMPT_NAME}' → Metrics tab to see per-version stats
  Scores         → latency_ms / word_count / output_tokens recorded on every trace

  Tip: in Traces, add columns "latency_ms" and "output_tokens" from the score
       filter to build an instant comparison table between Bifrost and LiteLLM.
""")


if __name__ == "__main__":
    main()
