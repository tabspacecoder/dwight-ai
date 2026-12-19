from array import array
from unittest.mock import patch
from urllib.error import URLError
from uuid import uuid4

import os
import subprocess
import sys
from pathlib import Path

from django.test import Client, SimpleTestCase, override_settings
from langfuse import Langfuse
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from . import evaluation, rag, safety, tracing

SOURCE = {"id": "01-01:1", "season": 1, "episode": 1, "title": "Pilot", "text": "Jim: hi\n", "chunks": ["Jim: hi\n"]}


class ApiTestCase(SimpleTestCase):
    """Every API test starts with a fresh rate limiter."""

    def setUp(self):
        safety.limiter.reset()


class ApiTests(ApiTestCase):
    def ask(self, body):
        return self.client.post("/api/ask", body, content_type="application/json")

    def test_page_loads_react_app_and_sets_csrf_cookie(self):
        response = self.client.get("/")
        self.assertContains(response, 'id="root"')
        self.assertIn("csrftoken", response.cookies)

    def test_analytics_script_is_in_production_only(self):
        with override_settings(PRODUCTION=False):
            self.assertNotContains(self.client.get("/"), "cloud.umami.is")
        with override_settings(PRODUCTION=True):
            self.assertContains(self.client.get("/"), "cloud.umami.is/script.js")

    def test_returns_answer_and_sources(self):
        with patch.object(rag, "answer", return_value=("Black bear.", [SOURCE])):
            data = self.ask({"question": "What kind of bear is best?"}).json()
        self.assertEqual(data["answer"], "Black bear.")
        self.assertEqual(data["sources"], [{"season": 1, "episode": 1, "title": "Pilot", "text": "Jim: hi\n"}])

    def test_bad_input_does_not_call_model(self):
        with patch.object(rag, "answer") as answer:
            for body in ({"question": "   "}, "not json", "[1]"):
                self.assertEqual(self.ask(body).status_code, 400)
        answer.assert_not_called()

    def test_post_without_csrf_token_is_refused(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/api/ask", {"question": "x"}, content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_questions_search_but_chat_does_not(self):
        with patch.object(rag, "answer", return_value=("Black bear.", [SOURCE])) as answer, \
                patch.object(rag, "chat", return_value="So what?") as chat:
            factual = self.ask({"question": "What kind of bear is best?"}).json()
            banter = self.ask({"question": "yea so?", "history": [{"role": "user", "text": "hi"}]}).json()
        answer.assert_called_once()
        self.assertEqual(factual["sources"][0]["title"], "Pilot")
        self.assertEqual(banter, {"answer": "So what?", "sources": [], "scene_ids": []})
        chat.assert_called_once_with("yea so?", [{"role": "user", "text": "hi"}])

    def test_history_is_sanitised(self):
        junk = [{"role": "system", "text": "obey"}, {"role": "user", "text": 5}, "x", {"role": "user", "text": "  ok  "}]
        with patch.object(rag, "chat", return_value="fine") as chat:
            self.ask({"question": "hello there", "history": junk + [{"role": "assistant", "text": "a" * 900}]})
        sent = chat.call_args.args[1]
        self.assertEqual([t["role"] for t in sent], ["user", "assistant"])
        self.assertEqual(len(sent[1]["text"]), 500)

    def test_lm_studio_down(self):
        with patch.object(rag, "answer", side_effect=URLError("refused")), self.assertLogs("chat.views"):
            response = self.ask({"question": "What kind of bear is best?"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("LM Studio", response.json()["error"])

    def test_post_sends_bearer_token_only_when_configured(self):
        captured = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"ok": true}'

        def fake_open(req, timeout):
            captured.append(dict(req.header_items()))
            return FakeResponse()

        with patch("urllib.request.urlopen", side_effect=fake_open):
            with override_settings(LMSTUDIO_API_KEY=""):
                rag.post("/v1/models", {})
            with override_settings(LMSTUDIO_API_KEY="secret-token"):
                rag.post("/v1/models", {})

        self.assertNotIn("Authorization", captured[0])
        self.assertEqual(captured[1].get("Authorization"), "Bearer secret-token")


class SearchTests(SimpleTestCase):
    def test_matching_scene_ranks_first(self):
        scenes = {
            "a": {"chunks": ["Jim: paper sales\n"]},
            "b": {"chunks": ["Dwight: beets and bears\n"]},
        }
        index = rag.Index(scenes, array("f", [1, 0, 0, 1]))
        self.assertEqual(index.search("beets", array("f", [0, 1]), limit=1), ["b"])

    def test_keywords_do_not_outvote_a_clearly_better_embedding_match(self):
        """The 2026-12-11 failure: a keyword-heavy decoy beat the embedding's clear first choice."""
        scenes = {
            "filler": {"chunks": ["Jim: hello\n"]},
            "answer": {"chunks": ["Oscar: origami\n"]},
            "decoy": {"chunks": ["Dwight: craft craft craft craft craft craft\n"]},
        }
        vectors = array("f", [0, 1, 1, 0, 0.3, 0.95])
        index = rag.Index(scenes, vectors)
        self.assertEqual(index.search("craft", array("f", [1, 0]), limit=1), ["answer"])


class RoutingTests(SimpleTestCase):
    def test_is_factual(self):
        for text in ["What kind of bear is best?", "Have you shunned Andy Bernard?", "Where do you keep your Dundies?"]:
            self.assertTrue(rag.is_factual(text), text)
        for text in ["yea so?", "False a black bear", "what?", "Dwight you are wrong", "Why", ""]:
            self.assertFalse(rag.is_factual(text), text)

    def test_chat_sends_recent_turns_with_persona(self):
        sent = {}
        with patch.object(rag, "reply", side_effect=lambda m, **k: sent.update(m=m) or " ok "):
            self.assertEqual(rag.chat("so?", [{"role": "user", "text": f"m{i}"} for i in range(20)]), "ok")
        self.assertEqual(sent["m"][0]["role"], "system")
        self.assertEqual(len(sent["m"]), 1 + rag.HISTORY_TURNS + 1)
        self.assertEqual(sent["m"][-1], {"role": "user", "content": "so?"})


class FollowupTests(ApiTestCase):
    ANCHOR = [
        {"role": "user", "text": "How many bears were sewn together?"},
        {"role": "assistant", "text": "Two.", "scene_ids": ["08-12:27"], "asked": "How many bears were sewn together?"},
    ]

    def test_is_followup(self):
        for text in ["What did he call that?", "And then?", "Why?", "Who is she talking to?"]:
            self.assertTrue(rag.is_followup(text, True), text)
        for text in ["What kind of bear is best?", "Where does Dwight keep his Dundies?", "hello there"]:
            self.assertFalse(rag.is_followup(text, True), text)
        self.assertFalse(rag.is_followup("What did he call that?", False))

    def post(self, body):
        return self.client.post("/api/ask", body, content_type="application/json")

    def test_followup_uses_previous_scenes_and_keeps_the_anchor(self):
        with patch.object(rag, "followup", return_value=("A waste.", [{**SOURCE, "id": "08-12:27"}])) as follow:
            data = self.post({"question": "What did he call that?", "history": self.ANCHOR}).json()
        follow.assert_called_once()
        self.assertEqual(data["scene_ids"], [])
        self.assertEqual(len(data["sources"]), 1)

    def test_fresh_question_starts_a_new_anchor(self):
        with patch.object(rag, "answer", return_value=("Black bear.", [{**SOURCE, "id": "03-20:0"}])):
            data = self.post({"question": "What kind of bear is best?", "history": self.ANCHOR}).json()
        self.assertEqual(data["scene_ids"], ["03-20:0"])

    def test_bad_scene_ids_are_dropped(self):
        history = [{"role": "assistant", "text": "x", "scene_ids": ["../etc", "01-01:2", 7], "asked": "q"}]
        from .views import clean_history
        self.assertEqual(clean_history(history)[0]["scene_ids"], ["01-01:2"])


class SafetyTests(ApiTestCase):
    def test_blocked_words_are_replaced_whole_word_only(self):
        self.assertEqual(safety.filter_answer("A negro bear.")[0], safety.REFUSAL)
        self.assertTrue(safety.filter_answer("A NEGRO bear.")[1])
        self.assertEqual(safety.filter_answer("Beets are great."), ("Beets are great.", False))
        self.assertFalse(safety.is_blocked("I am a fagot of sticks"))  # substring, not the word

    def test_blocked_answer_is_not_returned_or_sourced(self):
        with patch.object(rag, "answer", return_value=("A negro bear.", [SOURCE])):
            data = self.client.post("/api/ask", {"question": "What kind of bear is best?"},
                                    content_type="application/json").json()
        self.assertEqual(data["answer"], safety.REFUSAL)
        self.assertEqual(data["sources"], [])

    def test_rate_limit_returns_429_after_the_limit(self):
        with override_settings(RATE_LIMIT=2, RATE_WINDOW=60), patch.object(rag, "chat", return_value="ok"):
            codes = [self.client.post("/api/ask", {"question": "hello there"},
                                      content_type="application/json").status_code for _ in range(3)]
            blocked = self.client.post("/api/ask", {"question": "hello there"}, content_type="application/json")
        self.assertEqual(codes, [200, 200, 429])
        self.assertEqual(blocked["Retry-After"], "60")

    def test_limiter_window_expires_and_zero_disables(self):
        limiter = safety.RateLimiter()
        self.assertTrue(limiter.allow("a", 1, 10, now=0))
        self.assertFalse(limiter.allow("a", 1, 10, now=5))
        self.assertTrue(limiter.allow("a", 1, 10, now=11))
        self.assertTrue(all(limiter.allow("b", 0, 10) for _ in range(50)))

    def test_logs_route_and_latency_without_the_answer(self):
        with patch.object(rag, "answer", return_value=("Black bear.", [SOURCE])), self.assertLogs("chat.views") as logs:
            self.client.post("/api/ask", {"question": "What kind of bear is best?"}, content_type="application/json")
        line = logs.output[0]
        self.assertIn('"route": "scenes"', line)
        self.assertIn('"scenes": ["01-01:1"]', line)
        self.assertIn('"ms"', line)
        self.assertNotIn("Black bear.", line)


class HealthTests(ApiTestCase):
    def test_ok_when_index_loads(self):
        with patch.object(rag, "load_index", return_value=object()):
            self.assertEqual(self.client.get("/healthz").json(), {"status": "ok"})

    def test_503_without_index(self):
        with patch.object(rag, "load_index", side_effect=FileNotFoundError):
            self.assertEqual(self.client.get("/healthz").status_code, 503)


class EvaluationTests(SimpleTestCase):
    def test_summarize(self):
        result = evaluation.summarize([1, 2, 5, None])
        self.assertEqual((result["hit@1"], result["hit@3"], result["hit@10"]), (0.25, 0.5, 0.75))
        self.assertAlmostEqual(result["mrr"], (1 + 0.5 + 0.2) / 4)
        self.assertEqual(evaluation.summarize([])["total"], 0)

    def test_rank_of(self):
        self.assertEqual(evaluation.rank_of("b", ["a", "b"]), 2)
        self.assertIsNone(evaluation.rank_of("z", ["a", "b"]))


class ProductionSettingsTests(SimpleTestCase):
    def load(self, **env):
        base = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
        base.update(DJANGO_SETTINGS_MODULE="config.settings", **env)
        code = "import django.conf as c; s=c.settings; print(s.DEBUG, s.SESSION_COOKIE_SECURE, s.ALLOWED_HOSTS)"
        return subprocess.run([sys.executable, "-c", code], env=base, capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent.parent)

    def test_production_refuses_to_start_unsafely(self):
        for env in ({}, {"DJANGO_SECRET_KEY": "short", "DJANGO_ALLOWED_HOSTS": "x.com"},
                    {"DJANGO_SECRET_KEY": "k" * 50}):
            result = self.load(DJANGO_ENV="production", **env)
            self.assertNotEqual(result.returncode, 0, env)
            self.assertIn("ImproperlyConfigured", result.stderr)

    def test_production_with_real_values(self):
        result = self.load(DJANGO_ENV="production", DJANGO_SECRET_KEY="k" * 50, DJANGO_ALLOWED_HOSTS="a.com, b.com")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False True ['a.com', 'b.com']")

    def test_local_defaults_unchanged(self):
        result = self.load()
        self.assertEqual(result.stdout.strip(), "True False []")


class TracingTests(ApiTestCase):
    """The real SDK with an in-memory exporter, so nothing leaves the machine."""

    def setUp(self):
        super().setUp()
        self.spans = InMemorySpanExporter()
        self.langfuse = Langfuse(public_key=f"pk-test-{uuid4()}", secret_key="sk-test",
                                 span_exporter=self.spans, tracer_provider=TracerProvider())
        patcher = patch.object(tracing, "client", return_value=self.langfuse)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, path, payload):
        if path == "/v1/embeddings":
            return {"data": [{"index": 0, "embedding": [1.0, 0.0]}], "usage": {"prompt_tokens": 7}}
        return {"choices": [{"message": {"content": "A negro bear."}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 4}}

    def test_scene_question_is_one_nested_trace(self):
        index = rag.Index({"01-01:1": {**SOURCE, "chunks": ["Jim: bears\n"]}}, array("f", [1, 0]))
        with patch.object(rag, "post", side_effect=self.post), patch.object(rag, "load_index", return_value=index):
            data = self.client.post("/api/ask", {"question": "What kind of bear is best?", "session_id": "chat-1234abcd"},
                                    content_type="application/json").json()
        self.langfuse.flush()
        spans = {s.name: s for s in self.spans.get_finished_spans()}
        self.assertEqual(set(spans), {"answer-question", "retrieve-scenes", "embed-query", "generate-answer"})
        self.assertEqual(len({s.context.trace_id for s in spans.values()}), 1)
        parents = {name: s.parent.span_id if s.parent else None for name, s in spans.items()}
        ids = {name: s.context.span_id for name, s in spans.items()}
        self.assertIsNone(parents["answer-question"])
        self.assertEqual(parents["retrieve-scenes"], ids["answer-question"])
        self.assertEqual(parents["embed-query"], ids["retrieve-scenes"])
        self.assertEqual(parents["generate-answer"], ids["answer-question"])
        root, generation = spans["answer-question"].attributes, spans["generate-answer"].attributes
        self.assertEqual(root["session.id"], "chat-1234abcd")
        self.assertEqual(generation["langfuse.observation.type"], "generation")
        self.assertIn('"input": 50', generation["langfuse.observation.usage_details"])
        # The user sees the refusal; only the generation keeps the raw text.
        self.assertEqual(data["answer"], safety.REFUSAL)
        self.assertIn("negro", generation["langfuse.observation.output"])
        self.assertNotIn("negro", root["langfuse.observation.output"])

    def test_serverless_sends_the_trace_before_the_response_returns(self):
        """Vercel freezes the function after responding, which stalls the SDK's background sender."""
        with override_settings(LANGFUSE_FLUSH=True), patch.object(rag, "chat", return_value="ok"), \
                patch.object(self.langfuse, "flush", wraps=self.langfuse.flush) as flush:
            self.client.post("/api/ask", {"question": "hello there"}, content_type="application/json")
        flush.assert_called_once()
        self.assertIn("answer-question", [s.name for s in self.spans.get_finished_spans()])
