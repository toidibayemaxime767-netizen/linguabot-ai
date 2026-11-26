"""Voice helpers for the LinguaBot web client (pure Python, no Streamlit needed).

Speech recognition and speech synthesis use the browser's built-in Web Speech API (free, no API key):
- Google Chrome is recommended (Microsoft Edge may work too; Firefox does not support recognition).
- Recognition needs an internet connection and the permission to use the microphone.
"""
import json
import re

EN, FR = "en-US", "fr-FR"


def strip_md(text):
    """Remove markdown marks and emojis so that the text can be read aloud."""
    text = re.sub(r"[\u2600-\u27BF\U0001F300-\U0001FAFF\uFE0F]", "", text or "")
    text = re.sub(r"[*_`#>]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def item_voice(item):
    """Segments (text, language) read aloud for a new lesson exercise."""
    kind, prompt = item.get("type"), item.get("prompt", "")
    if kind == "translate":
        m = re.search(r"\*\*(.+?)\*\*", prompt)
        return [("How do you say", EN), (m.group(1) if m else "", FR), ("in English?", EN)]
    if kind == "dictation":
        return [("Listen and type what you hear.", EN), (item.get("speak") or "", EN)]
    if kind == "sentence":
        m = re.search(r"using \*\*(.+?)\*\* \((.+?)\)", prompt)
        if m:
            return [("Write one short English sentence using", EN), (m.group(1), EN), (m.group(2), FR)]
    return [(strip_md(prompt), EN)]


def response_voice(resp, api_mode, typed=""):
    """Segments (text, language) read aloud for the bot's answer to a message."""
    reply = strip_md(resp.get("reply", ""))
    if api_mode == "translate":
        return [(resp.get("speak") or "", EN)]  # only the English translation (the learner knows the French word)
    if api_mode == "answer" and resp.get("kind") == "feedback" and resp.get("source") != "ai":
        if resp.get("correct"):
            return [("Correct!", EN)]  # do not repeat what the learner has just said
        return [("Not quite. The answer is", EN), (resp.get("speak") or "", EN)]
    return [(reply, EN)]


def build_queue(display, last_spoken):
    """Segments of the assistant messages not read yet, and the new 'last spoken' position."""
    queue = []
    for m in display[last_spoken:]:
        meta = m.get("meta") or {}
        if m.get("role") == "assistant" and meta.get("voice"):
            queue += [[s[0], s[1]] for s in meta["voice"] if s[0] and s[0].strip()]
    return queue, len(display)


_TEMPLATE = r"""
<style>
  body { font-family: sans-serif; margin: 0; }
  button { padding: 8px 14px; border: 1px solid #bbb; border-radius: 10px; background: #f6f6f6;
           cursor: pointer; font-size: 15px; }
  button.on { background: #ffe3e3; border-color: #e66; }
  #st { font-size: 13px; color: #555; margin-left: 8px; }
  #tx { margin-top: 6px; font-size: 14px; min-height: 20px; }
</style>
<button id="mic">🎤 Speak</button><span id="st"></span>
<div id="tx"></div>
<script>
const LANG = "__LANG__", AUTO_SEND = __AUTO_SEND__, AUTOLISTEN = __AUTOLISTEN__, QUEUE = __QUEUE__;
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const mic = document.getElementById('mic'), st = document.getElementById('st'), tx = document.getElementById('tx');
let rec = null, listening = false, finalText = "", userStopped = false;

function say(seg, done) {
  const text = (seg[0] || "").trim();
  if (!text || !window.speechSynthesis) { done(); return; }
  const u = new SpeechSynthesisUtterance(text);
  u.lang = seg[1] || "en-US"; u.rate = 0.9;
  let over = false;
  const fin = () => { if (!over) { over = true; done(); } };
  u.onend = fin; u.onerror = fin;
  setTimeout(fin, Math.min(20000, 1500 + text.length * 90));
  window.speechSynthesis.speak(u);
}
function playQueue(i, done) {
  if (i >= QUEUE.length) { done(); return; }
  say(QUEUE[i], () => playQueue(i + 1, done));
}

function send(text) {
  try {
    const doc = window.parent.document;
    const ta = doc.querySelector('textarea[data-testid="stChatInputTextArea"]') ||
               doc.querySelector('[data-testid="stChatInput"] textarea');
    if (!ta) throw new Error("chat box not found");
    const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLTextAreaElement.prototype, 'value').set;
    setter.call(ta, text);
    ta.dispatchEvent(new Event('input', { bubbles: true }));
    if (AUTO_SEND) {
      setTimeout(() => {
        const btn = doc.querySelector('[data-testid="stChatInputSubmitButton"]') ||
                    doc.querySelector('[data-testid="stChatInput"] button');
        if (btn) btn.click();
      }, 200);
    }
  } catch (err) {
    st.textContent += " (could not fill the chat box: type your message instead)";
  }
}

function startRec() {
  if (!SR || listening) return;
  rec = new SR();
  rec.lang = LANG; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
  finalText = "";
  rec.onstart = () => { listening = true; mic.classList.add('on'); mic.textContent = "⏹ Stop"; st.textContent = "Listening... speak now"; };
  rec.onresult = (e) => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) finalText += r[0].transcript; else interim += r[0].transcript;
    }
    tx.textContent = (finalText + interim).trim();
  };
  rec.onerror = (e) => {
    if (e.error === "no-speech") { st.textContent = "No speech detected."; return; }
    if (e.error === "aborted") { return; }
    userStopped = true;
    st.textContent = "Voice error: " + e.error + (e.error === "not-allowed" ? " (allow the microphone for this site)" : "");
  };
  rec.onend = () => {
    listening = false; mic.classList.remove('on'); mic.textContent = "🎤 Speak";
    const t = finalText.trim();
    if (t) { st.textContent = "Heard: " + t; send(t); }
    else if (AUTOLISTEN && !userStopped) { setTimeout(startRec, 500); }
    else if (!st.textContent.startsWith("Voice error")) { st.textContent = "Nothing heard. Click the microphone to try again."; }
  };
  try { rec.start(); } catch (e) {}
}

if (!SR) {
  st.textContent = "Voice input is not supported in this browser. Use Google Chrome.";
  mic.disabled = true;
} else {
  mic.onclick = () => {
    if (listening) { userStopped = true; rec.stop(); }
    else { userStopped = false; if (window.speechSynthesis) window.speechSynthesis.cancel(); startRec(); }
  };
}

if (window.speechSynthesis && QUEUE.length) window.speechSynthesis.cancel();
if (QUEUE.length) { playQueue(0, () => { if (AUTOLISTEN) startRec(); }); }
else if (AUTOLISTEN) { startRec(); }
</script>
"""


def voice_html(lang, auto_send, autolisten, queue):
    """HTML/JS component: microphone button, speech recognition, and reading the bot's answers aloud."""
    return (_TEMPLATE
            .replace("__LANG__", lang)
            .replace("__AUTO_SEND__", "true" if auto_send else "false")
            .replace("__AUTOLISTEN__", "true" if autolisten else "false")
            .replace("__QUEUE__", json.dumps(queue).replace("</", "<\\/")))
