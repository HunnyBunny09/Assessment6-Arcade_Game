"""Restricted traces: full prompts and replies go to Arize Phoenix, never to the ordinary log files.

Tracing is OFF unless PHOENIX_COLLECTOR_ENDPOINT is set, and it only sends to this machine
(localhost / 127.0.0.1). Phoenix keeps traces for PHOENIX_DEFAULT_RETENTION_POLICY_DAYS (7) days.
"""
import os
from contextlib import nullcontext
from urllib.parse import urlparse

import logs

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
_started = False


def trace_endpoint():
    return os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "").strip()


def is_local(endpoint):
    return (urlparse(endpoint).hostname or "") in LOCAL_HOSTS


def start_tracing(service):
    global _started
    endpoint = trace_endpoint()
    if _started or not endpoint:
        return False
    if not is_local(endpoint):
        logs.log_event("warning", "tracing_refused", reason="trace endpoint must be on this machine")
        return False
    try:
        from phoenix.otel import register
    except ImportError:
        logs.log_event("warning", "tracing_unavailable", reason="arize-phoenix-otel is not installed")
        return False
    register(project_name=f"ai-arcade-{service}", endpoint=endpoint, batch=True, auto_instrument=True,
             verbose=False)
    _started = True
    logs.REQUEST_SCOPE = request_scope
    logs.log_event("info", "tracing_on", project=f"ai-arcade-{service}")
    return True


def request_scope(request_id):
    """Every span made while handling this request gets session.id = the request ID (Phoenix: Sessions tab)."""
    try:
        from openinference.instrumentation import using_session
    except ImportError:
        return nullcontext()
    return using_session(request_id)
