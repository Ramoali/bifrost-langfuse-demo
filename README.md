# Bifrost + Langfuse Demo Stack

A fully self-hosted AI observability demo: **Langfuse** (prompt management & tracing) + **Bifrost** (LLM gateway) + **OpenRouter** (model provider), wired together with Docker Compose and a Python demo app.

---

## Prerequisites

| Requirement | Notes |
|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Engine + Compose v2 included |
| Python 3.8+ | For the demo app |
| [OpenRouter API key](https://openrouter.ai/keys) | Free tier available |

---

## Quick Start

```bash
cd bifrost-langfuse-demo
./setup.sh
```

The script handles everything automatically and pauses to guide you through the three steps that require human input.

---

## Manual Steps

The script will prompt you at the right time, but here is the full picture:

### Step A — Create a Langfuse account
1. Open <http://localhost:3000/auth/sign-up>
2. Fill in your name, email, and password.

### Step B — Generate Langfuse API keys
1. In Langfuse: **Settings → API Keys → Create new key pair**
2. Copy the **Public Key** (`pk-lf-...`) and **Secret Key** (`sk-lf-...`)
3. Paste both into `.env`:
   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   ```

### Step C — Generate the Bifrost auth token
Run this (replacing with your actual keys):
```bash
echo -n "pk-lf-xxx:sk-lf-xxx" | base64
```
Set the result in `.env`:
```
LANGFUSE_AUTH=Basic <base64-output>
```

> **Important:** use `echo -n` (no trailing newline) or the base64 value will be wrong.

---

## Service URLs

| URL | Service |
|---|---|
| <http://localhost:3000> | Langfuse — traces, prompts, dashboards |
| <http://localhost:8080> | Bifrost — LLM gateway, provider config, OTel plugin |

---

## Bifrost UI Configuration

After running `./setup.sh` and restarting Bifrost, open <http://localhost:8080> and:

1. **Add provider** — OpenAI-compatible, Base URL `https://openrouter.ai/api/v1`, key from `OPENROUTER_API_KEY`, name it `openrouter`.
2. **Enable OTel plugin** with this config:

```json
{
  "enabled": true,
  "name": "otel",
  "config": {
    "service_name": "bifrost-demo",
    "collector_url": "http://langfuse-web:3000/api/public/otel",
    "trace_type": "genai_extension",
    "protocol": "http",
    "headers": {
      "Authorization": "env.LANGFUSE_AUTH"
    }
  }
}
```

---

## Demo Talking Points

Show your audience these highlights:

- **Prompt versioning in Langfuse** — edit the `demo-assistant` prompt, publish a new version, re-run `app.py`, and show how the new version is picked up instantly with zero code changes.
- **Live traces** — after running `app.py`, open <http://localhost:3000/traces> to see the full request/response, latency, token counts, and model metadata captured automatically via OTel.
- **Bifrost gateway dashboard** — show <http://localhost:8080> to demonstrate centralised provider management: swap models, add rate limits, or rotate keys without touching application code.

---

## Troubleshooting

**Bifrost can't reach Langfuse / OTel traces not arriving**
Bifrost runs inside Docker and must reach Langfuse by its service name, not `localhost`. The OTel `collector_url` must be `http://langfuse-web:3000/api/public/otel` — not `http://localhost:3000/...`.

**No traces appearing in Langfuse**
The most common cause is a bad `LANGFUSE_AUTH` value. Regenerate it with:
```bash
echo -n "pk-lf-xxx:sk-lf-xxx" | base64
```
Make sure you use `-n` to suppress the trailing newline — without it the base64 will be invalid and Langfuse will reject the request silently.

**OpenRouter model not found**
Use the full Bifrost model path format: `openrouter/openai/gpt-4o-mini`. The prefix `openrouter/` tells Bifrost which provider to route through.

**Langfuse UI not loading / 502 errors**
ClickHouse runs database migrations on first boot which can take around 3 minutes. Wait for the setup script's health-check polling to complete before accessing the UI. You can also watch progress with:
```bash
docker compose logs -f langfuse-web
```
