"""Langfuse tracing. Off unless both Langfuse keys are set (see .env.example)."""

from contextlib import contextmanager
from functools import lru_cache

from django.conf import settings
from langfuse import Langfuse, propagate_attributes


@lru_cache(maxsize=1)
def client():
    """Created on first use, so each gunicorn worker gets its own after forking.

    The SDK sends from a background thread and flushes itself when the process exits.
    """
    if not settings.LANGFUSE_ENABLED:
        return Langfuse(public_key="disabled", secret_key="disabled", tracing_enabled=False)
    return Langfuse(environment=settings.LANGFUSE_ENVIRONMENT)


def observe(name, as_type, **details):
    return client().start_as_current_observation(name=name, as_type=as_type, **details)


@contextmanager
def request(question, route, session_id=None):
    """One trace per question; the browser's chat id groups a conversation into a session."""
    client()
    with propagate_attributes(trace_name="answer-question", session_id=session_id, tags=[f"route:{route}"]):
        with observe("answer-question", "chain", input=question) as root:
            yield root
