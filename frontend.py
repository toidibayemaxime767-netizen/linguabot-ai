"""LinguaBot AI - web client (Streamlit) of the REST API.

Start the backend first (uvicorn api:app --port 8000), then:  streamlit run frontend.py
(lancer_architecture.bat does both.)
"""
import csv
import html
import io
import json
import os

import requests
import streamlit as st
import streamlit.components.v1 as components

from voice_utils import build_queue, item_voice, response_voice, voice_html

API = os.getenv("LINGUABOT_API", "http://127.0.0.1:8000")
LEVELS = ["A1", "A2", "B1"]
LESSON, TRANSLATE, CONVERSE = "Guided lesson", "Translate (French → English)", "Conversation practice"
SKILL_LABELS = {"vocabulary": "Vocabulary", "grammar": "Grammar", "listening": "Listening"}

st.set_page_config(page_title="LinguaBot AI", page_icon="💬", layout="wide")


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=100, **kw)
    except requests.exceptions.Timeout:
        raise RuntimeError("The AI took too long to answer (slow internet or busy AI service). "
                           "Please send your message again in a moment.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("The LinguaBot backend is not running yet. Wait a few seconds and press Retry "
                           "(or start it with lancer_architecture.bat).")
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(detail)
    return r.json()


try:
    health = call("GET", "/health")
except RuntimeError as e:
    st.error(str(e))
    st.button("Retry")
    st.stop()
if not health["api_key_set"]:
    st.error("The backend has no API key. Close it and start again with lancer_architecture.bat.")
    st.stop()


def speak_html(text):
    """'Listen' button using the browser's built-in speech synthesis (no API needed)."""
    safe = html.escape(json.dumps(text), quote=True)
    return ('<button onclick="var u=new SpeechSynthesisUtterance(' + safe + ');u.lang=\'en-US\';u.rate=0.85;'
            'window.speechSynthesis.cancel();window.speechSynthesis.speak(u);" '
            'style="padding:6px 12px;border:1px solid #ccc;border-radius:8px;background:#f6f6f6;'
            'cursor:pointer;font-size:14px">🔊 Listen</button>')


def update_info(resp):
    st.session_state.info = {k: resp[k] for k in ("level", "knowledge_state", "stage", "progress")}
    if resp.get("level_changed"):
        st.session_state.pending_toast = resp["level_changed"]


def new_session(learner_id=None, level="A1"):
    data = call("POST", "/session/start", json={"learner_id": learner_id or None, "start_level": level})
    st.session_state.session_id = data["session_id"]
    st.session_state.learner_id = data["learner_id"]
    st.session_state.display = [{"role": "assistant", "content": data["message"], "meta": None}]
    st.session_state.last_spoken = 1
    st.session_state.item_pending = False
    st.session_state.lesson_over = False
    st.session_state.pending_toast = None
    update_info(data)


def fetch_next_item():
    item = call("GET", "/adaptive/next-item",
                params={"session_id": st.session_state.session_id, "allow_ai": str(allow_ai).lower()})
    update_info(item)
    if item["type"] == "wrapup":
        st.session_state.display.append({"role": "assistant", "content": item["prompt"],
                                         "meta": {"voice": item_voice(item)}})
        st.session_state.lesson_over, st.session_state.item_pending = True, False
    else:
        meta = {"voice": item_voice(item)}
        if item.get("speak"):
            meta["speak"] = item["speak"]
        st.session_state.display.append({"role": "assistant", "content": item["prompt"], "meta": meta})
        st.session_state.item_pending = True


if "session_id" not in st.session_state:
    new_session()
info = st.session_state.info

# ------------------------------------------------------------------ Sidebar
with st.sidebar:
    st.header("LinguaBot AI")
    mode = st.radio("Mode", [LESSON, TRANSLATE, CONVERSE])
    resume_id = st.text_input("Learner ID (to resume earlier progress)", value="")
    start_level = st.selectbox("Starting level", LEVELS, index=0)
    if st.button("Start a new lesson"):
        new_session(resume_id.strip() or None, start_level)
        st.rerun()
    allow_ai = st.checkbox("Lesson: include exercises that need the AI", value=True,
                           help="Untick if the internet is slow: only vocabulary and listening exercises are used.")
    if mode == LESSON and not st.session_state.lesson_over and st.button("Skip this exercise"):
        st.session_state.item_pending = False
        st.rerun()
    use_rag = st.checkbox("Use verified knowledge base (RAG)", value=True)
    explain_lang = st.radio("Explanations in (conversation)", ["English", "French"], horizontal=True)
    show_refs = st.checkbox("Show retrieved entries", value=True)

    st.divider()
    st.subheader("Voice")
    voice_mode = st.checkbox("🎤 Voice mode (microphone)", value=False,
                             help="Speak instead of typing. Use Google Chrome and allow the microphone.")
    read_aloud = st.checkbox("🔊 Read answers aloud", value=True, disabled=not voice_mode)
    auto_send = st.checkbox("Send automatically after speaking", value=True, disabled=not voice_mode)
    hands_free = st.checkbox("Hands-free (listen again after each answer)", value=False,
                             disabled=not voice_mode, help="Experimental: the microphone restarts by itself.")

    st.divider()
    st.subheader("Learner model")
    st.metric("Estimated level", info["level"])
    prog = info["progress"]
    st.progress(prog["stage_index"] / (prog["n_stages"] - 1), text=f"Lesson stage: {prog['stage_title']}")
    for skill, label in SKILL_LABELS.items():
        v = info["knowledge_state"][skill]
        st.progress(min(1.0, float(v["p"])), text=f"{label}: {v['p']:.0%} ({v['n']} answers)")
    try:
        hist = call("GET", "/profile/history", params={"learner_id": st.session_state.learner_id, "limit": 1000})
        st.caption(f"Words met: {hist['words']['words_met']} · mastered: {hist['words']['words_mastered']}")
        buf = io.StringIO()
        if hist["interactions"]:
            w = csv.DictWriter(buf, fieldnames=list(hist["interactions"][0].keys()))
            w.writeheader()
            w.writerows(hist["interactions"])
            st.download_button("Download my history (CSV)", buf.getvalue(), file_name="my_history.csv",
                               mime="text/csv")
    except RuntimeError:
        pass
    st.caption(f"Your learner ID: **{st.session_state.learner_id}** (note it to resume later)")
    st.caption(f"Model: {health['provider']} / {health['model']}")
    with st.expander("Instructor analytics"):
        try:
            st.json(call("GET", "/admin/analytics"))
        except RuntimeError as e:
            st.caption(str(e))

st.title("LinguaBot AI")
st.caption("Learn English from French · verified lexicon + RAG · knowledge tracing · guided lessons")

if st.session_state.pending_toast:
    st.toast(st.session_state.pending_toast)
    st.session_state.pending_toast = None

if mode == LESSON and not st.session_state.item_pending and not st.session_state.lesson_over:
    try:
        fetch_next_item()
    except RuntimeError as e:
        st.error(str(e))

# ------------------------------------------------------------------ Chat history
for m in st.session_state.display:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        meta = m.get("meta")
        if meta:
            if meta.get("speak"):
                components.html(speak_html(meta["speak"]), height=45)
            if show_refs and meta.get("refs"):
                with st.expander("Retrieved from the knowledge base (RAG)"):
                    for label in meta["refs"]:
                        st.markdown(f"- {label}")

if voice_mode:
    queue, st.session_state.last_spoken = build_queue(st.session_state.display, st.session_state.last_spoken)
    if not read_aloud:
        queue = []
    speech_lang = "fr-FR" if mode == TRANSLATE else "en-US"  # in Translate mode you speak French
    st.caption(f"Microphone language: {'French' if speech_lang == 'fr-FR' else 'English'}")
    components.html(voice_html(speech_lang, auto_send, hands_free, queue), height=130)
else:
    st.session_state.last_spoken = len(st.session_state.display)

if mode == LESSON and st.session_state.lesson_over:
    st.info("Lesson finished. Press **Start a new lesson** in the sidebar.")

# ------------------------------------------------------------------ New message
placeholder = {LESSON: "Type your answer...", TRANSLATE: "Écrivez un mot ou une phrase en français...",
               CONVERSE: "Write in English..."}[mode]
api_mode = {LESSON: "answer", TRANSLATE: "translate", CONVERSE: "conversation"}[mode]
prompt = st.chat_input(placeholder, disabled=(mode == LESSON and st.session_state.lesson_over))

if prompt:
    st.session_state.display.append({"role": "user", "content": prompt, "meta": None})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("LinguaBot is thinking..."):
            try:
                resp = call("POST", "/chat/message", json={
                    "session_id": st.session_state.session_id, "text": prompt, "mode": api_mode,
                    "use_rag": use_rag, "explain_lang": explain_lang})
            except RuntimeError as e:
                st.session_state.display.pop()
                st.error(str(e))
                st.stop()
    update_info(resp)
    st.session_state.display.append({
        "role": "assistant", "content": resp["reply"],
        "meta": {"speak": resp.get("speak"), "refs": resp.get("refs"),
                 "voice": response_voice(resp, api_mode, prompt)}})
    if mode == LESSON:
        st.session_state.item_pending = False
    st.rerun()
