import os
import sys
from dotenv import load_dotenv

load_dotenv()

REQUIRED_VARS = ["OPENROUTER_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"]
LANGFUSE_HOST = "http://localhost:3001"
BIFROST_BASE_URL = "http://localhost:8080/openai"
MODEL = "openrouter/openai/gpt-4o-mini"
FALLBACK_SYSTEM_PROMPT = "You are a helpful assistant for an AI demo. Be concise and clear."


def check_env():
    missing = [v for v in REQUIRED_VARS if not os.getenv(v)]
    if missing:
        print(f"[ERROR] Missing required environment variables: {', '.join(missing)}")
        print("        Please fill in your .env file and re-run.")
        sys.exit(1)


def get_langfuse_client():
    from langfuse import Langfuse
    return Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=LANGFUSE_HOST,
    )


def fetch_system_prompt(langfuse_client):
    try:
        prompt_obj = langfuse_client.get_prompt("demo-assistant")
        system_prompt = prompt_obj.prompt
        print(f"[Langfuse] Loaded prompt 'demo-assistant' (version {prompt_obj.version})")
        return system_prompt
    except Exception as e:
        print(f"[Warning] Could not fetch prompt 'demo-assistant' from Langfuse: {e}")
        print(f"[Warning] Using hardcoded fallback system prompt.")
        print(f"[Tip]     Create the prompt in Langfuse: http://localhost:3001 -> Prompts -> New Prompt")
        return FALLBACK_SYSTEM_PROMPT


def get_openai_client():
    from openai import OpenAI
    return OpenAI(
        base_url=BIFROST_BASE_URL,
        api_key="dummy",
    )


def run_demo(question: str):
    print("=" * 60)
    print("  Bifrost + Langfuse Demo")
    print("=" * 60)

    check_env()

    # Set up clients
    try:
        langfuse_client = get_langfuse_client()
    except Exception as e:
        print(f"[ERROR] Failed to initialise Langfuse client: {e}")
        print(f"        Is Langfuse running at {LANGFUSE_HOST}?")
        sys.exit(1)

    try:
        openai_client = get_openai_client()
    except Exception as e:
        print(f"[ERROR] Failed to initialise OpenAI/Bifrost client: {e}")
        sys.exit(1)

    # Fetch prompt from Langfuse (with fallback)
    system_prompt = fetch_system_prompt(langfuse_client)

    # Call Bifrost → OpenRouter → GPT-4o-mini
    print(f"\n[Bifrost] Sending request via {BIFROST_BASE_URL}")
    print(f"[Bifrost] Model: {MODEL}")
    print(f"[User]    {question}\n")

    try:
        response = openai_client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
        )
    except ConnectionRefusedError:
        print(f"[ERROR] Connection refused to Bifrost at {BIFROST_BASE_URL}")
        print("        Is the Bifrost container running? Try: docker compose ps")
        sys.exit(1)
    except Exception as e:
        err = str(e)
        if "401" in err or "Unauthorized" in err or "authentication" in err.lower():
            print(f"[ERROR] Authentication failed: {e}")
            print("        Check your OPENROUTER_API_KEY and LANGFUSE_AUTH in .env")
        elif "404" in err or "model" in err.lower():
            print(f"[ERROR] Model not found: {e}")
            print(f"        Ensure the model '{MODEL}' is available via OpenRouter.")
            print("        Also verify the 'openrouter' provider is configured in Bifrost UI.")
        elif "Connection" in err or "connect" in err.lower():
            print(f"[ERROR] Could not connect to Bifrost: {e}")
            print(f"        Make sure Bifrost is running: docker compose ps")
        else:
            print(f"[ERROR] Unexpected error calling Bifrost: {e}")
        sys.exit(1)

    answer = response.choices[0].message.content
    print("[Assistant]")
    print("-" * 60)
    print(answer)
    print("-" * 60)

    print("\n[Done] Check these URLs:")
    print(f"  Langfuse traces  -> {LANGFUSE_HOST}/traces")
    print("  Bifrost dashboard -> http://localhost:8080")


if __name__ == "__main__":
    run_demo("What is an LLM gateway and why would I use one?")
