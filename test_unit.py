"""Unit and integration tests (WP6). Run from the project folder:

    python -m unittest discover -s tests -v

The language model is replaced by a fake one, so no API key, internet or quota is needed.
"""
import os
import random
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

for _name in ("chromadb", "anthropic"):  # allow running the tests even if these packages are missing
    try:
        __import__(_name)
    except ImportError:
        sys.modules[_name] = types.ModuleType(_name)
if not hasattr(sys.modules["anthropic"], "Anthropic"):
    sys.modules["anthropic"].Anthropic = object

import adaptive_engine as ae  # noqa: E402
import nlp_core as nlp  # noqa: E402
import profile_service as ps  # noqa: E402
from dialogue_manager import DialogueManager  # noqa: E402
from lexicon import LEXICON, lookup, normalize  # noqa: E402
from service import LinguaBotService  # noqa: E402


def fake_llm(system, messages, max_tokens=900):
    if "vocabulary teacher" in system:  # translation prompt
        return ('{"english": "shoe", "alternatives": ["footwear"], "pos": "noun", "example_en": "My shoe is new.",'
                ' "example_fr": "Ma chaussure est neuve.", "note": null, "from_reference": false}')
    return '{"reply": "Great sentence!", "corrected": null, "errors": [], "grounded": true}'


class TestLexicon(unittest.TestCase):
    def test_unique_keys(self):
        keys = [normalize(e["fr"]) for e in LEXICON]
        self.assertEqual(len(keys), len(set(keys)))

    def test_lookup_ignores_case_accents_article(self):
        for q in ("maison", "La Maison", "  BIBLIOTHEQUE ", "l'école"):
            self.assertIsNotNone(lookup(q), q)
        self.assertIsNone(lookup("chaussure"))

    def test_check_answer(self):
        self.assertTrue(nlp.check_answer(lookup("manger"), "To eat!"))
        self.assertTrue(nlp.check_answer(lookup("j'ai faim"), "I'm hungry"))
        self.assertFalse(nlp.check_answer(lookup("manger"), "drink"))


class TestAdaptiveEngine(unittest.TestCase):
    def test_bkt_direction_and_bounds(self):
        p = 0.3
        self.assertGreater(ae.bkt_update(p, True), p)
        self.assertLess(ae.bkt_update(p, False), ae.bkt_update(p, True))
        for correct in (True, False):
            q = 0.5
            for _ in range(50):
                q = ae.bkt_update(q, correct)
                self.assertTrue(0.0 <= q <= 1.0)

    def test_level_needs_enough_observations(self):
        st = ae.default_state()
        st["vocabulary"] = {"p": 0.99, "n": 3}
        self.assertEqual(ae.estimate_level(st, "A1"), "A1")
        st["vocabulary"]["n"] = 10
        self.assertEqual(ae.estimate_level(st, "A1"), "B1")

    def test_simulated_learners_are_ordered(self):
        weak = [ae.simulate(0.2, 30, s) for s in range(50)]
        strong = [ae.simulate(0.9, 30, s) for s in range(50)]
        mean = lambda sts: sum(v["p"] for st in sts for v in st.values()) / (3 * len(sts))  # noqa: E731
        self.assertLess(mean(weak), 0.4)
        self.assertGreater(mean(strong), 0.8)

    def test_choose_skill_prefers_weak_skill(self):
        st = ae.default_state()
        st["vocabulary"]["p"] = 0.99
        st["grammar"]["p"] = 0.99
        st["listening"]["p"] = 0.05
        rng = random.Random(1)
        picks = [ae.choose_skill(st, rng) for _ in range(300)]
        self.assertGreater(picks.count("listening"), 150)


class TestDialogueManager(unittest.TestCase):
    def test_full_path_with_failures(self):
        dm = DialogueManager()
        self.assertEqual(dm.stage, "warmup")
        dm.record(False, "maison")
        self.assertEqual(dm.stage, "guided_practice")
        for _ in range(6):
            dm.record(True, "eau")
        self.assertEqual(dm.stage, "consolidation")
        self.assertEqual(dm.next_review_word(), "maison")
        dm.record(True, "maison")
        self.assertEqual(dm.stage, "wrapup")

    def test_skips_consolidation_without_failures(self):
        dm = DialogueManager()
        dm.record(True, "a")
        for _ in range(6):
            dm.record(True, "b")
        self.assertEqual(dm.stage, "wrapup")


class TestProfileService(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        ps.DB_PATH = os.path.join(self.tmp, "t.db")
        ps.init_db()

    def test_crud(self):
        lid = ps.create_learner("A2")
        self.assertEqual(ps.get_learner(lid)["start_level"], "A2")
        ps.save_knowledge_state(lid, "vocabulary", 0.4, 3)
        self.assertEqual(ps.get_knowledge_state(lid)["vocabulary"]["n"], 3)
        sid = ps.create_session(lid, "A2", {"stage": "warmup"})
        ps.set_pending(sid, {"type": "translate"})
        self.assertEqual(ps.get_session(sid)["pending_item"]["type"], "translate")
        ps.record_word(lid, "maison", attempted=True, correct=False)
        self.assertEqual(ps.weak_words(lid), ["maison"])
        ps.log_interaction(sid, lid, "answer", "translate", "vocabulary", "A2", "p", "r", True, "lexicon", 0.0)
        self.assertEqual(ps.session_stats(sid), {"answered": 1, "correct": 1})
        self.assertEqual(ps.analytics()["scored_answers"], 1)


class _HttpError(Exception):
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status_code = status


class TestLlmRetries(unittest.TestCase):
    def setUp(self):
        self._saved = (nlp._complete_once, nlp.MODEL, nlp.FALLBACK_MODELS, nlp.time.sleep)
        nlp.MODEL, nlp.FALLBACK_MODELS = "primary", ["backup"]
        nlp.time.sleep = lambda s: None
        nlp._cooldown.clear()  # no model is paused when a test starts
        self.calls = []

    def tearDown(self):
        nlp._complete_once, nlp.MODEL, nlp.FALLBACK_MODELS, nlp.time.sleep = self._saved
        nlp._cooldown.clear()  # do not leak pauses into the next test

    def test_falls_back_to_backup_model_on_503(self):
        def once(model, system, messages, max_tokens):
            self.calls.append(model)
            if model == "primary":
                raise _HttpError(503)
            return "OK"
        nlp._complete_once = once
        self.assertEqual(nlp._complete("s", [], 10), "OK")
        self.assertEqual(self.calls, ["primary", "primary", "backup"])
        self.assertEqual(nlp.last_model_used(), "backup")

    def test_recovers_on_second_attempt(self):
        def once(model, system, messages, max_tokens):
            self.calls.append(model)
            if len(self.calls) == 1:
                raise _HttpError(503)
            return "OK"
        nlp._complete_once = once
        self.assertEqual(nlp._complete("s", [], 10), "OK")
        self.assertEqual(self.calls, ["primary", "primary"])

    def test_does_not_retry_permanent_errors(self):
        def once(model, system, messages, max_tokens):
            self.calls.append(model)
            raise _HttpError(400)
        nlp._complete_once = once
        with self.assertRaises(RuntimeError) as cm:
            nlp._complete("s", [], 10)
        self.assertIn("primary", str(cm.exception))
        self.assertEqual(self.calls, ["primary"])

    def test_unknown_model_name_skips_to_next_model(self):
        def once(model, system, messages, max_tokens):
            self.calls.append(model)
            if model == "primary":
                raise _HttpError(404)
            return "OK"
        nlp._complete_once = once
        self.assertEqual(nlp._complete("s", [], 10), "OK")
        self.assertEqual(self.calls, ["primary", "backup"])

    def test_raises_last_error_when_everything_fails(self):
        def once(model, system, messages, max_tokens):
            raise _HttpError(503)
        nlp._complete_once = once
        with self.assertRaises(RuntimeError) as cm:
            nlp._complete("s", [], 10)
        self.assertIn("primary", str(cm.exception))
        self.assertIn("backup", str(cm.exception))


class TestServiceEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        ps.DB_PATH = os.path.join(self.tmp, "t.db")
        self._old = (nlp._complete, nlp.retrieve)
        nlp._complete = fake_llm
        nlp.retrieve = lambda col, q, k=3: []
        self.svc = LinguaBotService(load_collections=False, rng=random.Random(3))
        self.svc.rules_col = object()

    def tearDown(self):
        nlp._complete, nlp.retrieve = self._old

    def test_translate_lexicon_and_ai(self):
        sid = self.svc.start_session(None, "A1")["session_id"]
        r = self.svc.handle_message(sid, "la maison", "translate")
        self.assertEqual(r["source"], "lexicon")
        self.assertIn("house", r["reply"])
        r = self.svc.handle_message(sid, "chaussure", "translate")
        self.assertEqual(r["source"], "ai")
        self.assertIn("AI translation", r["reply"])

    def test_conversation_updates_grammar(self):
        start = self.svc.start_session(None, "A1")
        r = self.svc.handle_message(start["session_id"], "I like football.", "conversation")
        self.assertTrue(r["correct"])
        self.assertEqual(r["knowledge_state"]["grammar"]["n"], 1)

    def test_answer_without_item(self):
        sid = self.svc.start_session(None, "A1")["session_id"]
        self.assertEqual(self.svc.handle_message(sid, "x", "answer")["kind"], "info")

    def test_unknown_session_and_mode(self):
        with self.assertRaises(ValueError):
            self.svc.next_item("S-unknown")
        sid = self.svc.start_session(None, "A1")["session_id"]
        with self.assertRaises(ValueError):
            self.svc.handle_message(sid, "x", "bogus")

    def test_no_ai_exercises_when_disabled(self):
        sid = self.svc.start_session(None, "A1")["session_id"]
        ps.set_dm_state(sid, {"stage": "guided_practice", "failed": [], "recent": [],
                              "done": {"warmup": 1, "guided_practice": 0, "consolidation": 0}})
        for _ in range(60):
            self.assertNotEqual(self.svc.next_item(sid, allow_ai=False)["type"], "sentence")

    def test_full_lesson_reaches_wrapup(self):
        start = self.svc.start_session(None, "A1")
        sid, lid = start["session_id"], start["learner_id"]
        stages, wrong_given = [], 0
        for _ in range(40):
            item = self.svc.next_item(sid)
            stages.append(item["stage"])
            if item["type"] == "wrapup":
                break
            pend = ps.get_session(sid)["pending_item"]
            if item["type"] == "dictation":
                self.assertNotIn(pend["english"], item["prompt"])  # the heard word must not be written
            if item["type"] == "sentence":
                answer = "I like it."
            elif wrong_given < 2:
                answer, wrong_given = "zzz", wrong_given + 1
            else:
                answer = pend["english"]
            res = self.svc.handle_message(sid, answer, "answer")
            self.assertEqual(res["kind"], "feedback")
        self.assertEqual(item["type"], "wrapup")
        for st in ("warmup", "guided_practice", "consolidation", "wrapup"):
            self.assertIn(st, stages)
        self.assertIsNotNone(ps.get_session(sid)["ended_at"])
        hist = self.svc.history(lid)
        self.assertGreater(len(hist["interactions"]), 5)
        self.assertGreater(self.svc.analytics()["scored_answers"], 5)
        # the knowledge state persists: a new session of the same learner starts from it
        again = self.svc.start_session(lid)
        self.assertGreater(sum(v["n"] for v in again["knowledge_state"].values()), 5)


if __name__ == "__main__":
    unittest.main()
