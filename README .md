# LinguaBot AI

**Development of an Intelligent Chatbot for Personalized Foreign Language Learning (English Language)**

Prototype developed for COEN872: AI Systems Development, M.Sc (2025/26), Department of Computer Engineering, Ahmadu Bello University, Zaria. Case Study 10 (Offline-First Generative AI for Low-Connectivity Learning).

Author: Toidibaye Moudengar

LinguaBot AI is a chatbot that helps French-speaking learners practise English at CEFR levels A1 to B1 (grammar, vocabulary, listening and speaking). It runs on a standard laptop without a GPU.

## What it does

- **Translate mode**: French to English translation with examples and tips for French speakers. Words in the verified lexicon are answered directly from curated entries; other inputs are translated by the language model and clearly labelled as AI translations.
- **Guided lesson** and **Conversation practice** modes with short, encouraging, non-punitive feedback.
- **Adaptive practice**: a Bayesian Knowledge Tracing engine estimates the learner's knowledge of vocabulary, grammar and listening and chooses the next skill to practise.
- **Voice mode** (speech input and spoken answers) through the browser's Web Speech API (Chrome).

## AI components

| Component | Technology |
|---|---|
| Language model | Google Gemini API (cloud, used through prompts, no fine-tuning) |
| Retrieval-augmented generation | ChromaDB with all-MiniLM-L6-v2 embeddings; 152 lexicon entries and 38 grammar rules |
| Learner model | Bayesian Knowledge Tracing per skill |

Other components: FastAPI and Uvicorn (service layer), Streamlit (interface), SQLite (learner profiles), a finite-state machine for lesson flow.

## Repository contents

```
api.py                   FastAPI service layer (5 REST endpoints)
service.py               Core service logic coordinating the components
nlp_core.py              NLP core: language-model calls (Gemini, Anthropic or any OpenAI-compatible server), prompts, retries and backup models
knowledge_base.py        Retrieval-augmented knowledge base (ChromaDB)
lexicon.py               Verified lexicon (152 entries)
dialogue_manager.py      Finite-state machine for lesson flow
adaptive_engine.py       Bayesian Knowledge Tracing engine and simulation function
profile_service.py       Learner profiles (SQLite)
voice_utils.py           Voice input and spoken answers
frontend.py, app.py      Streamlit web interface
tutor.py                 Tutor logic
lancer_linguabot.bat     Batch launcher (starts the application)
lancer_architecture.bat  Batch launcher for the architecture variant
requirements.txt         Python dependencies
data/                    Knowledge-base data (lexicon and grammar rules)
tests/, test_unit.py     21 unit tests
evaluate.py              Grammar-explanation test (RAG vs no RAG, 15 sentences)
evaluate_translation.py  Translation test (RAG vs no RAG, 25 prompts)
rerun_missing.py         Re-runs evaluation items that failed
load_test.py             Load and latency test
test_sentences.txt       Grammar test sentences
test_words*.txt          Translation test prompts
results.csv, translation_results*.csv   Evaluation outputs (including rated results)
pilot/, PILOT_GUIDE.md   Protocol and materials prepared for a future pilot study
```

## Requirements

- Python 3.14 (developed on Windows 10; no GPU needed)
- An internet connection (needed for the Gemini model and for voice input)
- A Google Gemini API key (the free tier is enough for testing)
- Google Chrome (voice input only works in Chrome)

## Installation

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

# 2. Install dependencies
pip install -r requirements.txt
```

## Configuration

The language model is chosen with environment variables (read in `nlp_core.py`). **Never write the API key in the code or commit it to the repository.**

```bash
set LLM_PROVIDER=gemini                   # Windows (cmd)
set GEMINI_API_KEY=your_key_here
# export LLM_PROVIDER=gemini              # Linux / macOS
# export GEMINI_API_KEY=your_key_here
```

`LLM_PROVIDER` must be set to `gemini` to use Gemini: if it is not set, the code defaults to `anthropic` and expects `ANTHROPIC_API_KEY` instead.

| Variable | Purpose | Default |
|---|---|---|
| `LLM_PROVIDER` | `anthropic`, `gemini` or `custom` (any OpenAI-compatible server) | `anthropic` |
| `GEMINI_API_KEY` | API key for the `gemini` provider | none |
| `ANTHROPIC_API_KEY` | API key for the `anthropic` provider | none |
| `LLM_BASE_URL`, `LLM_API_KEY` | Server address and key for the `custom` provider | none |
| `LLM_MODEL` | Main model name | `gemini-3.8-flash` for Gemini |
| `LLM_FALLBACK_MODELS` | Backup models, comma separated, tried if the main model is overloaded | none |
| `LLM_TIMEOUT` | Seconds to wait for the model, per attempt | `30` |
| `LLM_FORCE_IPV4` | Connect over IPv4 only (set `0` behind a proxy) | `1` |

`lancer_linguabot.bat` may already set some of these variables for you.

## Running the application

Using the launcher (double-click it, or run it from the project folder):

```bash
lancer_linguabot.bat
```

Or manually, in two terminals:

```bash
# Terminal 1: back end
uvicorn api:app --reload

# Terminal 2: interface
streamlit run frontend.py
```

Then open the address shown by Streamlit (usually http://localhost:8501).

## Running the tests

```bash
python -m unittest test_unit
```

The evaluation scripts (`evaluate.py`, `evaluate_translation.py`, `load_test.py`) call the language model or the running service and need the API key and, for the load test, a running back end.

## Evaluation summary

| Check | Result |
|---|---|
| Unit tests | 21 of 21 pass |
| RAG vs no RAG (translation, 25 prompts) | Main translation identical in 24 of 25; 2 outputs rated incorrect without RAG, 0 with |
| RAG vs no RAG (grammar, 15 sentences) | 14 of 15 acceptable with RAG, 13 of 15 without |
| BKT engine | Behaves as the model predicts; optimistic on simulated learners |
| Load test | Median latency below 1 s up to 20 learners; saturation near 5 requests/s on one laptop |

These are small, single-run technical tests rated by the author. They are indicative, not conclusive.

## Limitations

- No pilot study with learners was carried out, so learning gains, acceptance and anxiety effects are untested.
- The knowledge base was written with an AI assistant and has not been reviewed by a qualified English teacher.
- BKT parameters are fixed values, not fitted to real learner data.
- The system needs the internet for the language model and for voice input. An offline mode and a local quantized model are planned but not implemented.
- Text typed by the learner is sent to the Gemini API, and speech is processed by the browser's online recognition service.

## Documentation

The full report is available as `LinguaBot_COEN872_Case_Study_Report.pdf` (add it to the repository if you wish).

## Licence

<Choose a licence, for example MIT, or write "All rights reserved" if you prefer.>
