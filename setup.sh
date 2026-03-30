#!/usr/bin/env bash
set -euo pipefail

LANGFUSE_URL="http://localhost:3000"
MAX_ATTEMPTS=24
SLEEP_SEC=5

# ── Colours ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()    { echo -e "${CYAN}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# ── 1. Preflight checks ────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║        Bifrost + Langfuse Demo — Setup Script            ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

command -v docker &>/dev/null || error "Docker is not installed. Install Docker Desktop first."
docker compose version &>/dev/null || error "'docker compose' (v2) not available. Update Docker Desktop."
success "Docker and docker compose found."

# ── 2. Create .env if missing ──────────────────────────────────────────────────
if [ ! -f .env ]; then
    cp .env.example .env
    warn ".env created from .env.example — please fill in your API keys."
else
    info ".env already exists, skipping copy."
fi

# ── 3. Start the stack ─────────────────────────────────────────────────────────
info "Starting Docker Compose stack..."
docker compose up -d
echo ""

# ── 4. Wait for Langfuse ───────────────────────────────────────────────────────
info "Waiting for Langfuse to become ready (this can take ~3 min on first boot)..."
printf "    Progress: "
attempt=0
until curl -sf "${LANGFUSE_URL}" -o /dev/null; do
    attempt=$((attempt + 1))
    printf "."
    if [ "$attempt" -ge "$MAX_ATTEMPTS" ]; then
        echo ""
        error "Langfuse did not start after $((MAX_ATTEMPTS * SLEEP_SEC)) seconds. Check logs: docker compose logs langfuse-web"
    fi
    sleep "$SLEEP_SEC"
done
echo ""
success "Langfuse is up at ${LANGFUSE_URL}"
echo ""

# ── 5. Manual step instructions ───────────────────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}MANUAL STEPS REQUIRED — please complete these now:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "  ${CYAN}Step A:${NC} Create your Langfuse account"
echo "          → Open: http://localhost:3000/auth/sign-up"
echo "          → Fill in name, email, password and submit."
echo ""
echo -e "  ${CYAN}Step B:${NC} Generate API keys"
echo "          → In Langfuse: Settings → API Keys → Create new key pair"
echo "          → Copy LANGFUSE_PUBLIC_KEY  (starts with pk-lf-...)"
echo "          → Copy LANGFUSE_SECRET_KEY  (starts with sk-lf-...)"
echo "          → Paste both into .env"
echo ""
echo -e "  ${CYAN}Step C:${NC} Generate LANGFUSE_AUTH for Bifrost"
echo "          → Run this command (replace with your actual keys):"
echo ""
echo -e "            ${GREEN}echo -n \"pk-lf-xxx:sk-lf-xxx\" | base64${NC}"
echo ""
echo "          → In .env, set:  LANGFUSE_AUTH=Basic <paste-result-here>"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
read -rp "Press [Enter] once you have updated .env with all three values..."
echo ""

# ── 6. Restart Bifrost with updated credentials ────────────────────────────────
info "Restarting Bifrost with updated credentials..."
docker compose restart bifrost
success "Bifrost restarted."
echo ""

# ── 7. Bifrost UI configuration instructions ───────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}Configure Bifrost UI — http://localhost:8080${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  1. Open http://localhost:8080 in your browser."
echo ""
echo "  2. Add a provider:"
echo "       Type:     OpenAI-compatible"
echo "       Base URL: https://openrouter.ai/api/v1"
echo "       API Key:  (paste your OPENROUTER_API_KEY from .env)"
echo "       Name:     openrouter"
echo ""
echo "  3. Enable the OTel plugin with this JSON config:"
echo ""
cat <<'OTEL_JSON'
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
OTEL_JSON
echo ""

# ── 8. Langfuse prompt creation instructions ───────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}Create the demo prompt in Langfuse${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  1. Go to http://localhost:3000 → Prompts → New Prompt"
echo "  2. Name:    demo-assistant"
echo "  3. Content: You are a helpful assistant for an AI demo. Be concise and clear."
echo "  4. Save and publish the prompt."
echo ""
echo "  (If you skip this step the app will use a hardcoded fallback — that's fine too.)"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
read -rp "Press [Enter] when you have finished the Bifrost and Langfuse setup..."
echo ""

# ── 9. Run the Python demo ─────────────────────────────────────────────────────
info "Installing Python dependencies..."
pip install -r requirements.txt -q
echo ""
info "Running the demo app..."
echo ""
python app.py
