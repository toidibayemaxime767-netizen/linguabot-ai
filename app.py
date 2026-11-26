"""LinguaBot AI - prototype interface (Streamlit).

Run with:  streamlit run app.py
"""
import html
import json
import uuid
from datetime import datetime
import os

import streamlit as st
import streamlit.components.v1 as components

from tutor import (LEVELS, LOG_PATH, MODEL, PROVIDER, Tracker, check_answer, format_translation,
                   get_collection, get_lexicon_collection, has_api_key, key_env_name, log_turn,
                   next_quiz_word, retrieve, translate_word, tutor_turn)

st.set_page_config(page_title="LinguaBot AI (prototype)", page_icon="💬", layout="wide")

if not has_api_key():
    st.error(f"{key_env_name()} is not set. See README.md, step 3.")
    st.stop()

MODE_T = "Translate (French → English)"
MODE_Q = "Quiz"
MODE_C = "Conversation practice"


@st.cache_resource(show_spinner="Loading the knowledge bases (first launch can take a minute)...")
def load_collections():
    return get_collection(), get_lexicon_collection()


rules_col, lex_col = load_collections()

GREETING = ("Hello! 👋 Write a **French word or phrase** and I will translate it into English, "
            "with an example and a tip.\n\n"
            "Bonjour ! Écrivez un mot ou une phrase en français et je le traduis en anglais. "
            "Essayez : *maison*, *bibliothèque*, *j'ai faim*.\n\n"
            "You can also switch to **Quiz** mode in the sidebar.")


def new_session(level):
    st.session_state.tracker = Tracker(level)
    st.session_state.api_history = []
    st.session_state.display = [{"role": "assistant", "content": GREETING, "meta": None}]
    st.session_state.session_id = uuid.uuid4().hex[:8]
    st.session_state.pending_toast = None
    st.session_state.quiz_current = None
    st.session_state.quiz_recent = []
    st.session_state.quiz_failed = []
    st.session_state.quiz_asked = 0
    st.session_state.quiz_correct = 0
    st.session_state.vocab = {}


if "tracker" not in st.session_state:
    new_session("A1")


def speak_html(text):
    """Small 'Listen' button using the browser's built-in speech synthesis (no API needed)."""
    safe = html.escape(json.dumps(text), quote=True)
    return ('<button onclick="var u=new SpeechSynthesisUtterance(' + safe + ');u.lang=\'en-US\';u.rate=0.85;'
            'window.speechSynthesis.cancel();window.speechSynthesis.speak(u);" '
            'style="padding:6px 12px;border:1px solid #ccc;border-radius:8px;background:#f6f6f6;'
            'cursor:pointer;font-size:14px">🔊 Listen</button>')


def ask_next_quiz():
    t = st.session_state.tracker
    e = next_quiz_word(t.level, st.session_state.quiz_recent, set(st.session_state.quiz_failed))
    st.session_state.quiz_current = e
    st.session_state.quiz_recent = (st.session_state.quiz_recent + [e["fr"]])[-10:]
    st.session_state.display.append({
        "role": "assistant", "content": f"How do you say **{e['fr']}** in English?", "meta": None})


# ------------------------------------------------------------------ Sidebar
with st.sidebar:
    st.header("Settings")
    mode = st.radio("Mode", [MODE_T, MODE_Q, MODE_C])
    start_level = st.selectbox("Starting level", LEVELS, index=0)
    explain_lang = st.radio("Explanations in (conversation mode)", ["English", "French"], horizontal=True)
    use_rag = st.checkbox("Use verified knowledge base (RAG)", value=True)
    show_refs = st.checkbox("Show retrieved entries", value=True)
    if st.button("Start a new session"):
        new_session(start_level)
        st.rerun()

    st.divider()
    t = st.session_state.tracker
    st.subheader("Learner model (simple)")
    st.metric("Current level", t.level)
    rows = [("Overall", None), ("Vocabulary", "vocabulary")]
    if mode == MODE_C:
        rows.insert(1, ("Grammar", "grammar"))
    for label, skill in rows:
        acc = t.accuracy(skill)
        text = f"{label}: {'-' if acc is None else format(acc, '.0%')}"
        st.progress(0.0 if acc is None else float(acc), text=text)
    if st.session_state.quiz_asked:
        st.caption(f"Quiz score: {st.session_state.quiz_correct}/{st.session_state.quiz_asked}")
    if t.error_counts:
        st.caption("Errors so far: " + ", ".join(
            f"{k} ({v})" for k, v in sorted(t.error_counts.items(), key=lambda kv: -kv[1])))
    if st.session_state.vocab:
        with st.expander(f"My words ({len(st.session_state.vocab)})"):
            for fr, en in st.session_state.vocab.items():
                st.markdown(f"- {fr} → **{en}**")
    st.caption(f"Session: {st.session_state.session_id}")
    st.caption(f"Model: {PROVIDER} / {MODEL}")

    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "rb") as f:
            st.download_button("Download session log (CSV)", f.read(),
                               file_name="sessions_v2.csv", mime="text/csv")

st.title("LinguaBot AI")
st.caption("Prototype: learn English from French | verified lexicon + RAG + simple adaptive level (CEFR A1-B1)")

if st.session_state.pending_toast:
    st.toast(st.session_state.pending_toast)
    st.session_state.pending_toast = None

if mode == MODE_Q and st.session_state.quiz_current is None:
    ask_next_quiz()

# ------------------------------------------------------------------ Chat history
for m in st.session_state.display:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        meta = m.get("meta")
        if meta:
            if meta.get("errors"):
                st.caption("Detected: " + ", ".join(sorted({e["category"] for e in meta["errors"]})))
            if meta.get("speak"):
                components.html(speak_html(meta["speak"]), height=45)
            if show_refs and meta.get("rules"):
                with st.expander("Retrieved rules (RAG)"):
                    for r in meta["rules"]:
                        st.markdown(f"**{r['id']} · {r['level']} · {r['title']}** — {r['text']}")
            if show_refs and meta.get("refs"):
                with st.expander("Closest verified lexicon entries (RAG)"):
                    for e in meta["refs"]:
                        st.markdown(f"- {e['fr']} → **{e['en']}**")

# ------------------------------------------------------------------ New message
placeholder = {MODE_T: "Écrivez un mot ou une phrase en français...",
               MODE_Q: "Type the English translation...",
               MODE_C: "Write in English..."}[mode]
prompt = st.chat_input(placeholder)

if prompt:
    st.session_state.display.append({"role": "user", "content": prompt, "meta": None})
    with st.chat_message("user"):
        st.markdown(prompt)

    t = st.session_state.tracker
    level_used = t.level
    log = {"timestamp": datetime.now().isoformat(timespec="seconds"),
           "session_id": st.session_state.session_id, "mode": mode,
           "level": level_used, "use_rag": use_rag, "input": prompt}

    if mode == MODE_T:
        with st.chat_message("assistant"):
            with st.spinner("Translating..."):
                try:
                    result = translate_word(prompt, level_used, lex_col, use_rag)
                except Exception as e:  # network, key, quota...
                    st.session_state.display.pop()
                    st.error(f"API error: {e}")
                    st.stop()
        st.session_state.display.append({
            "role": "assistant", "content": format_translation(result),
            "meta": {"speak": result["english"], "refs": result["refs"]}})
        st.session_state.vocab[result["french"]] = result["english"]
        log.update(output=result["english"], source=result["source"], grounded=result["from_reference"],
                   rules_retrieved=";".join(e["id"] for e in result["refs"]), latency_s=result["latency"])

    elif mode == MODE_Q:
        e = st.session_state.quiz_current
        ok = check_answer(e, prompt)
        st.session_state.quiz_asked += 1
        if ok:
            st.session_state.quiz_correct += 1
            if e["fr"] in st.session_state.quiz_failed:
                st.session_state.quiz_failed.remove(e["fr"])
            msg = f"✅ Correct! **{e['fr']}** = **{e['en']}**"
        else:
            if e["fr"] not in st.session_state.quiz_failed:
                st.session_state.quiz_failed.append(e["fr"])
            msg = f"❌ Not quite. **{e['fr']}** = **{e['en']}**"
        msg += f"\n\nExample: *{e['ex_en']}*"
        if e.get("note"):
            msg += f"\n\n💡 {e['note']}"
        errors = [] if ok else [{"category": "lexical_choice", "skill": "vocabulary", "rule_id": None}]
        change = t.update(errors)
        if change:
            st.session_state.pending_toast = change
        st.session_state.display.append({"role": "assistant", "content": msg, "meta": {"speak": e["en"]}})
        log.update(output=e["en"], source="lexicon", correct=int(ok), error_categories="" if ok else "lexical_choice")
        ask_next_quiz()

    else:  # conversation practice
        rules = retrieve(rules_col, prompt) if use_rag else []
        with st.chat_message("assistant"):
            with st.spinner("LinguaBot is thinking..."):
                try:
                    parsed, raw, latency = tutor_turn(
                        st.session_state.api_history, prompt, level_used, rules, explain_lang)
                except Exception as e:
                    st.session_state.display.pop()
                    st.error(f"API error: {e}")
                    st.stop()
        st.session_state.api_history += [{"role": "user", "content": prompt},
                                         {"role": "assistant", "content": raw}]
        st.session_state.display.append({
            "role": "assistant", "content": parsed["reply"],
            "meta": {"errors": parsed["errors"], "rules": rules}})
        change = t.update(parsed["errors"])
        if change:
            st.session_state.pending_toast = change
        log.update(output=parsed["corrected"] or "", source="ai", grounded=parsed["grounded"],
                   error_categories=";".join(e["category"] for e in parsed["errors"]),
                   rules_retrieved=";".join(r["id"] for r in rules), latency_s=round(latency, 2),
                   correct=int(not parsed["errors"]))

    log_turn(log)
    st.rerun()
