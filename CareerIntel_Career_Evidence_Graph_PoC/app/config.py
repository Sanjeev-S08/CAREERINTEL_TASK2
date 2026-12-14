import os
from dotenv import load_dotenv

load_dotenv()


def _get_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"true", "1", "yes", "on"}


EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or None

DUPLICATE_SIMILARITY_THRESHOLD = os.getenv(
    "DUPLICATE_SIMILARITY_THRESHOLD"
) or None

MOCK_MODE = _get_bool_env("MOCK_MODE", default=False)