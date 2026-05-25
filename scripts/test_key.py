"""OpenAI API anahtar doğrulama."""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"


def load_key() -> str:
    load_dotenv(ENV_FILE)
    import os

    return os.getenv("OPENAI_API_KEY", "").strip()


def mask_key(key: str) -> str:
    if len(key) <= 12:
        return "*" * len(key)
    return f"{key[:8]}...{key[-4:]}"


def test_key(api_key: str) -> None:
    if not api_key:
        print("HATA: OPENAI_API_KEY bulunamadi.")
        print(f".env dosyasini kontrol edin: {ENV_FILE}")
        sys.exit(1)

    print("OpenAI API Key Test")
    print("-" * 50)
    print(f".env: {ENV_FILE}")
    print(f"Key : {mask_key(api_key)}")
    print("-" * 50)

    try:
        from openai import OpenAI
    except ImportError:
        print("HATA: openai paketi yuklu degil.")
        print("Calistirin: pip install openai python-dotenv")
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    try:
        response = client.models.list()
        print(f"Gecerli — {len(response.data)} model erisilebilir")
    except Exception as exc:
        print(f"Gecersiz — {exc}")
        sys.exit(1)

    try:
        chat = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Sadece 'ok' yaz."}],
            max_tokens=10,
        )
        print(f"Chat testi basarili: {chat.choices[0].message.content}")
    except Exception as exc:
        print(f"Chat testi basarisiz: {exc}")
        sys.exit(1)


def main() -> None:
    test_key(load_key())


if __name__ == "__main__":
    main()
