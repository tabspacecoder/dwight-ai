import json
import logging
import re
import time
from urllib.error import URLError

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from . import rag, safety, tracing

logger = logging.getLogger(__name__)
SESSION_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def clean_history(raw):
    """Keep only well-formed recent turns from the browser."""
    turns = []
    for turn in raw if isinstance(raw, list) else []:
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant") and isinstance(turn.get("text"), str):
            item = {"role": turn["role"], "text": turn["text"].strip()[:500]}
            ids = turn.get("scene_ids")
            if turn["role"] == "assistant" and isinstance(ids, list):
                item["scene_ids"] = [i for i in ids if isinstance(i, str) and rag.SCENE_ID.match(i)][:5]
                item["asked"] = str(turn.get("asked", ""))[:300]
            turns.append(item)
    return [t for t in turns if t["text"]][-rag.HISTORY_TURNS:]


@require_GET
@ensure_csrf_cookie
def home(request):
    return render(request, "chat/home.html", {"model": settings.CHAT_MODEL, "analytics": settings.PRODUCTION})


@require_GET
def healthz(request):
    """For the load balancer: the search index is loadable. Does not call the model server."""
    try:
        rag.load_index()
    except FileNotFoundError:
        return JsonResponse({"status": "no index"}, status=503)
    return JsonResponse({"status": "ok"})


@require_POST
def ask(request):
    started = time.monotonic()
    if not safety.limiter.allow(safety.client_id(request), settings.RATE_LIMIT, settings.RATE_WINDOW):
        response = JsonResponse({"error": "Too many questions. Wait a minute and try again."}, status=429)
        response["Retry-After"] = str(settings.RATE_WINDOW)
        return response
    try:
        body = json.loads(request.body)
        question = str(body.get("question", "")).strip()[:300]
        history = clean_history(body.get("history"))
        session = str(body.get("session_id", ""))
        session = session if SESSION_ID.match(session) else None
    except (ValueError, AttributeError):
        question, history, session = "", [], None
    if not question:
        return JsonResponse({"error": "Please type a question."}, status=400)
    try:
        has_anchor = any(t["role"] == "assistant" and t.get("scene_ids") for t in history)
        follow = rag.is_followup(question, has_anchor)
        route = "followup" if follow else "scenes" if rag.is_factual(question) else "chat"
        with tracing.request(question, route, session) as trace:
            if route == "followup":
                answer, sources = rag.followup(question, history)
            elif route == "scenes":
                answer, sources = rag.answer(question)
            else:
                answer, sources = rag.chat(question, history), []
            follow = follow and bool(sources)
            answer, blocked = safety.filter_answer(answer)
            if blocked:
                sources = []
            # The generation keeps the model's raw text; the trace output is what the user saw.
            trace.update(output=answer, metadata={"route": route, "blocked": blocked,
                                                  "scene_ids": [s["id"] for s in sources]})
    except FileNotFoundError:
        error = "No search index yet. Run: uv run python manage.py build_index"
        return JsonResponse({"error": error}, status=503)
    except (URLError, TimeoutError):
        logger.exception("LM Studio request failed")
        error = "Could not get a reply from LM Studio. Is its server running?"
        return JsonResponse({"error": error}, status=503)
    logger.info(json.dumps({
        "event": "ask", "route": route, "question": question, "scenes": [s["id"] for s in sources],
        "blocked": blocked, "ms": round((time.monotonic() - started) * 1000),
    }))
    fields = ("season", "episode", "title", "text")
    return JsonResponse({
        "answer": answer,
        "sources": [{f: source[f] for f in fields} for source in sources],
        # Only a fresh scene answer starts a new anchor; follow-ups keep the original one.
        "scene_ids": [] if follow else [source["id"] for source in sources],
    })
