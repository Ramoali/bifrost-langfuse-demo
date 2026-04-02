"""
prompts/setup.py
Creates (or skips if already existing) all Langfuse prompt families
required by the HR Talent Platform.

Run once before starting the demo:
    python prompts/setup.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from langfuse import Langfuse

from hr_platform.config import LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, PROMPT_DEFINITIONS

load_dotenv()


def check_and_create(lf: Langfuse, name: str, version_number: int, content: str, label: str):
    """Create a prompt version only if it does not already exist."""
    try:
        lf.get_prompt(name, version=version_number)
        print(f"  v{version_number} already exists — skipping")
    except Exception:
        labels = [label] if label else []
        lf.create_prompt(name=name, prompt=content, labels=labels)
        print(f"  v{version_number} created (label: {label or 'none'})")


def main():
    print("\n" + "=" * 60)
    print("  HR Platform — Langfuse Prompt Setup")
    print("=" * 60)

    lf = Langfuse(
        public_key=LANGFUSE_PUBLIC_KEY or os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=LANGFUSE_SECRET_KEY or os.getenv("LANGFUSE_SECRET_KEY"),
        host=LANGFUSE_HOST,
    )

    for prompt_name, definition in PROMPT_DEFINITIONS.items():
        print(f"\n[{prompt_name}]  {definition['description']}")
        for i, version in enumerate(definition["versions"], start=1):
            check_and_create(
                lf,
                name=prompt_name,
                version_number=i,
                content=version["content"],
                label=version["label"],
            )

    lf.flush()
    print("\n" + "=" * 60)
    print("  All prompts ready.")
    print(f"  View at {LANGFUSE_HOST}/prompts")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
