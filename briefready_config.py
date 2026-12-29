"""Load supported Streamlit deployment secrets into the process environment."""
from __future__ import annotations
from collections.abc import Mapping, MutableMapping

RUNTIME_SECRET_KEYS = (
    "DATABASE_URL",
    "BRIEFREADY_REQUIRE_AUTH",
    "BRIEFREADY_DEMO_EMAIL",
    "BRIEFREADY_DEMO_PASSWORD",
    "BRIEFREADY_LLM_BASE_URL",
    "BRIEFREADY_LLM_API_KEY",
    "BRIEFREADY_LLM_MODEL",
)


def apply_streamlit_secrets(secret_values: Mapping, environ: MutableMapping[str, str]) -> None:
    """Copy configured Streamlit secrets into env vars without overriding env vars.

    Streamlit Community Cloud exposes secrets through ``st.secrets`` rather than
    guaranteeing that they are present in ``os.environ``. The rest of BriefReady
    reads configuration from the environment, so this adapter bridges the two.
    """
    if not hasattr(secret_values, "get"):
        return
    for key in RUNTIME_SECRET_KEYS:
        if str(environ.get(key, "")).strip():
            continue
        value = secret_values.get(key)
        if value is None:
            continue
        normalized = str(value).strip()
        if normalized:
            environ[key] = normalized
