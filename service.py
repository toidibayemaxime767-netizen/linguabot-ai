"""LinguaBot service layer: orchestrates the five components of Table 3.1.

  NLP Core Engine  -> nlp_core.py   (LLM + RAG: translation, corrections)
  Knowledge Base   -> lexicon.py, knowledge_base.py (+ ChromaDB in nlp_core.py)
  Dialogue Manager -> dialogue_manager.py (lesson stages)
  Adaptive Engine  -> adaptive_engine.py (knowledge tracing, level, next skill)
  User Profile     -> profile_service.py (SQLite)

api.py only wraps these methods in REST endpoints (Table 3.2).
"""
import random

import adaptive_engine as ae
import nlp_core as nlp
import profile_service as ps
from dialogue_manager import STAGES, DialogueManager
from lexicon import LEXICON, lookup

LEX_BY_ID = {e["id"]: e for e in LEXICON}
ITEM_TYPE = {"vocabulary": "translate", "listening": "dictation", "grammar": "sentence"}

GREETING = ("Hello! 👋 I am LinguaBot. Start a **guided lesson**, translate a **French word** into English, "
            "or practise in **conversation**.\n\n"
            "Bonjour ! Commencez une leçon guidée, traduisez un mot français en anglais, "
            "ou pratiquez en conversation.")


class LinguaBotService:
    def __init__(self, rules_col=None, lex_col=None, rng=None, load_collections=True):
        self.rng = rng or random.Random()
        ps.init_db()
        if load_collections and rules_col is None and lex_col is None:
            rules_col, lex_col = nlp.get_collection(), nlp.get_lexicon_collection()
        self.rules_col, self.lex_col = rules_col, lex_col
        self._histories = {}  # conversation memory per session (in memory only)

    # ------------------------------------------------------------ helpers
    def _ks(self, learner_id):
        ks = ps.get_knowledge_state(learner_id)
        for s in ae.SKILLS:
            ks.setdefault(s, {"p": ae.P_INIT, "n": 0})
        return ks

    def _context(self, session_id):
        sess = ps.get_session(session_id)
        if sess is None:
            raise ValueError("Unknown session")
        learner = ps.get_learner(sess["learner_id"])
        ks = self._ks(learner["id"])
        level = ae.estimate_level(ks, learner["start_level"])
        return sess, learner, ks, level, DialogueManager(sess["dm_state"])

    def _summary(self, learner, ks, dm, level_before=None):
        level = ae.estimate_level(ks, learner["start_level"])
        changed = None
        if level_before and level != level_before:
            changed = f"Level changed {level_before} → {level}"
        return {"level": level, "level_changed": changed,
                "knowledge_state": {s: {"p": round(v["p"], 3), "n": v["n"]} for s, v in ks.items()},
                "stage": dm.stage, "progress": dm.progress()}

    def _update_skill(self, learner_id, ks, skill, correct):
        ks = ae.update_state(ks, skill, correct)
        ps.save_knowledge_state(learner_id, skill, ks[skill]["p"], ks[skill]["n"])
        return ks

    # ------------------------------------------------------------ POST /session/start
    def start_session(self, learner_id=None, start_level="A1"):
        if start_level not in ae.LEVELS:
            start_level = "A1"
        learner = ps.get_learner(learner_id) if learner_id else None
        if learner is None:
            learner = ps.get_learner(ps.create_learner(start_level))
        ks = self._ks(learner["id"])
        level = ae.estimate_level(ks, learner["start_level"])
        dm = DialogueManager()
        sid = ps.create_session(learner["id"], level, dm.to_dict())
        return {"session_id": sid, "learner_id": learner["id"], "message": GREETING,
                **self._summary(learner, ks, dm)}

    # ------------------------------------------------------------ POST /chat/message
    def handle_message(self, session_id, text, mode="translate", use_rag=True, explain_lang="English"):
        sess, learner, ks, level, dm = self._context(session_id)
        lid = learner["id"]
        text = (text or "").strip()
        if not text:
            raise ValueError("Empty message")

        if mode == "translate":
            res = nlp.translate_word(text, level, self.lex_col, use_rag)
            ps.record_word(lid, res["french"], attempted=False)
            ps.log_interaction(session_id, lid, "translate", "lookup", "vocabulary", level, text,
                               res["english"], None, res["source"], res["latency"], "")
            out = {"reply": nlp.format_translation(res), "kind": "translation", "source": res["source"],
                   "correct": None, "speak": res["english"],
                   "refs": [f"{e['fr']} → {e['en']}" for e in res["refs"]], "latency_s": res["latency"]}

        elif mode == "conversation":
            rules = nlp.retrieve(self.rules_col, text) if (use_rag and self.rules_col is not None) else []
            hist = self._histories.setdefault(session_id, [])
            parsed, raw, latency = nlp.tutor_turn(hist, text, level, rules, explain_lang)
            hist += [{"role": "user", "content": text}, {"role": "assistant", "content": raw}]
            correct = None if parsed.get("parse_failed") else (len(parsed["errors"]) == 0)
            if correct is not None:
                ks = self._update_skill(lid, ks, "grammar", correct)
            cats = ";".join(e["category"] for e in parsed["errors"])
            ps.log_interaction(session_id, lid, "conversation", "free", "grammar", level, text,
                               parsed["corrected"] or "", correct, "ai", round(latency, 2), cats)
            out = {"reply": parsed["reply"], "kind": "conversation", "source": "ai", "correct": correct,
                   "speak": None, "refs": [f"{r['id']} · {r['title']}" for r in rules],
                   "errors": [e["category"] for e in parsed["errors"]], "latency_s": round(latency, 2)}

        elif mode == "answer":
            out, ks = self._answer(sess, learner, ks, level, dm, text, use_rag, explain_lang)

        else:
            raise ValueError(f"Unknown mode '{mode}'")

        return {**out, **self._summary(learner, ks, dm, level)}

    def _answer(self, sess, learner, ks, level, dm, text, use_rag, explain_lang):
        sid, lid = sess["id"], learner["id"]
        item = sess["pending_item"]
        if not item:
            return ({"reply": "No exercise is waiting. Press **Next exercise** to get one.", "kind": "info",
                     "source": "", "correct": None, "speak": None, "refs": [], "latency_s": 0.0}, ks)
        entry = LEX_BY_ID[item["entry_id"]]
        latency, source, cats, refs = 0.0, "lexicon", "", []

        if item["type"] in ("translate", "dictation"):
            ok = nlp.check_answer(entry, text)
            head = "✅ Correct!" if ok else "❌ Not quite."
            reply = f"{head} **{entry['fr']}** = **{entry['en']}**\n\nExample: *{entry['ex_en']}*"
            if entry.get("note"):
                reply += f"\n\n💡 {entry['note']}"
        else:  # "sentence": the LLM checks the learner's sentence
            rules = nlp.retrieve(self.rules_col, text) if (use_rag and self.rules_col is not None) else []
            parsed, _raw, latency = nlp.tutor_turn([], text, level, rules, explain_lang)
            ok = None if parsed.get("parse_failed") else (len(parsed["errors"]) == 0)
            reply, source = parsed["reply"], "ai"
            cats = ";".join(e["category"] for e in parsed["errors"])
            refs = [f"{r['id']} · {r['title']}" for r in rules]

        if ok is not None:
            ks = self._update_skill(lid, ks, item["skill"], ok)
        ps.record_word(lid, item["french"], attempted=True, correct=bool(ok))
        dm.record(ok is not False, item["french"])
        ps.set_dm_state(sid, dm.to_dict())
        ps.set_pending(sid, None)
        ps.log_interaction(sid, lid, "answer", item["type"], item["skill"], level, item["prompt"], text,
                           ok, source, round(latency, 2), cats)
        return ({"reply": reply, "kind": "feedback", "source": source, "correct": ok,
                 "speak": entry["en"] if item["type"] != "sentence" else None,
                 "refs": refs, "latency_s": round(latency, 2)}, ks)

    # ------------------------------------------------------------ GET /adaptive/next-item
    def next_item(self, session_id, allow_ai=True):
        sess, learner, ks, level, dm = self._context(session_id)
        lid = learner["id"]
        if sess["ended_at"] or dm.stage == "wrapup":
            return self._wrapup(sess, learner, ks, level, dm)

        recent = dm.state["recent"]
        weak = set(ps.weak_words(lid))
        if dm.stage == "warmup":
            skill, entry = "vocabulary", nlp.next_quiz_word("A1", recent, weak, self.rng)
        elif dm.stage == "guided_practice":
            skill = ae.choose_skill(ks, self.rng)
            if not allow_ai and skill == "grammar":  # grammar sentences need the language model
                skill = self.rng.choice(["vocabulary", "listening"])
            entry = nlp.next_quiz_word(level, recent, weak, self.rng)
        else:  # consolidation: review a missed word
            skill = "vocabulary"
            word = dm.next_review_word()
            entry = lookup(word) if word else None
            entry = entry or nlp.next_quiz_word(level, recent, weak, self.rng)

        itype = ITEM_TYPE[skill]
        if itype == "translate":
            prompt, speak = f"How do you say **{entry['fr']}** in English?", None
        elif itype == "dictation":
            prompt, speak = "🎧 Listen and type the English word or phrase you hear.", entry["en"]
        else:
            prompt, speak = f"Write one short English sentence using **{entry['en']}** ({entry['fr']}).", None

        item = {"type": itype, "skill": skill, "entry_id": entry["id"], "french": entry["fr"],
                "english": entry["en"], "prompt": prompt, "level": entry["level"]}
        dm.state["recent"] = (recent + [entry["fr"]])[-10:]
        ps.set_dm_state(sess["id"], dm.to_dict())
        ps.set_pending(sess["id"], item)
        return {"kind": "item", "type": itype, "skill": skill, "item_level": entry["level"],
                "prompt": prompt, "speak": speak, **self._summary(learner, ks, dm)}

    def _wrapup(self, sess, learner, ks, level, dm):
        stats = ps.session_stats(sess["id"])
        ps.end_session(sess["id"], level)
        n, ok = stats["answered"], stats["correct"]
        pct = f"{ok / n:.0%}" if n else "-"
        review = ", ".join(dm.state["failed"]) or "none"
        msg = (f"🎉 **Lesson complete!** You answered {n} exercises, {ok} correct ({pct}).\n\n"
               f"Words to review: {review}.\n\nYour estimated level: **{level}**. See you next time!")
        return {"kind": "wrapup", "type": "wrapup", "skill": None, "item_level": None, "prompt": msg,
                "speak": None, **self._summary(learner, ks, dm)}

    # ------------------------------------------------------------ GET /profile/history
    def history(self, learner_id, limit=50):
        learner = ps.get_learner(learner_id)
        if learner is None:
            raise ValueError("Unknown learner")
        ks = self._ks(learner_id)
        return {"learner_id": learner_id, "start_level": learner["start_level"],
                "level": ae.estimate_level(ks, learner["start_level"]),
                "knowledge_state": {s: {"p": round(v["p"], 3), "n": v["n"]} for s, v in ks.items()},
                "words": ps.word_summary(learner_id), "interactions": ps.history(learner_id, limit)}

    # ------------------------------------------------------------ GET /admin/analytics
    def analytics(self):
        return ps.analytics()

    # ------------------------------------------------------------ POST /session/end
    def end_session(self, session_id):
        sess, learner, ks, level, dm = self._context(session_id)
        return self._wrapup(sess, learner, ks, level, dm)
