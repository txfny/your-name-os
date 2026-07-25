"""
Supabase client — OPTIONAL in {{YOUR_NAME}} OS.

{{YOUR_NAME}} OS runs fully local: the source of truth is the JSON files under
`data/`. Supabase is not used unless SUPABASE_URL + SUPABASE_KEY are set in the
environment. If they're not (the default), everything degrades to local files
and nothing 500s.
"""

import os


def supabase_enabled() -> bool:
    """True only if Supabase is configured AND the package is importable."""
    if not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_KEY")):
        return False
    try:
        import supabase  # noqa: F401
        return True
    except Exception:
        return False


def get_client():
    """Return a Supabase client. Only call this when supabase_enabled() is True."""
    from supabase import create_client  # imported lazily so it's optional
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")
    return create_client(url, key)
