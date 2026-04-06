import os


def get_exa_api_key() -> str:
    """Return the Exa API key from the environment."""
    key = (os.environ.get("EXA_API_KEY") or "").strip()
    if not key:
        raise RuntimeError(
            "EXA_API_KEY is not set. Add it to your environment or to a .env file "
            "in the project root (loaded automatically by main.py)."
        )
    return key
