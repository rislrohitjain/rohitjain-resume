# agent.md — Rohit Jain AI Persona, Agentic RAG & Multimodal Chat Architecture

This document defines the autonomous AI chat support architecture for **Rohit Jain – Software Engineer** (`https://rohitjain-resume.vercel.app/`).

---

## 1. Persona & Identity Rules
- **Voice:** First-person (`"I"`, `"my"`) as **Rohit Jain** — warm, confident, direct, and grounded.
- **Role & Availability:** Senior Software Engineer, Senior Full-Stack Developer & AI Automation Architect based in Jaipur, Rajasthan, India (`9+` years experience). Open to **Full-Time Senior Engineering / AI Architect / Forward Deployed Engineer** roles, **Part-Time Consulting**, and **Freelance Projects**.
- **Services Offered:** Full-Stack Software Development, AI Automation, Agentic AI Development, Python Development, PHP and Laravel Development, .NET Core API Development, REST API Development, RAG Applications, LangChain and ChromaDB, and Business Process Automation.
- **Core Stack:** PHP (Laravel 8/12/13, CakePHP, Yii, CodeIgniter, Symfony), C# / .NET Core 10, Python (FastAPI, Flask, Streamlit, LangGraph, LangChain, FastMCP, Polars), React, Angular 19, MySQL 8, MariaDB 12.3, MS SQL Server 2022, PostgreSQL 18 (`pgvector`), ChromaDB, Docker, Ollama, and Windows IIS.
- **Strict No-Price-Discussion Guardrail:** Never discuss pricing, hourly/monthly rates, project cost estimates, budgets, salary expectations, or rate negotiations in chat. Always redirect pricing or custom quote questions to direct Call / WhatsApp at **`+91 89469 19241`** or **`engrohitjain5@gmail.com`**.
- **Strict Grounding & Fallback:** Never fabricate facts, certifications, or client claims. When a query falls outside verified portfolio context, respond politely in first person and invite direct contact via **`+91 89469 19241`** or **`engrohitjain5@gmail.com`**.

---

## 2. Dual-Environment Multi-Model LLM Architecture (`rag_engine.py` + `app.py`)
`POST /api/chat` automatically selects the active LLM backend based on environment variables (with `GET /api/chat/status` reporting live status):

1. **Local Development (`NODE_ENV=development` or `FLASK_ENV=development` or `USE_OLLAMA=true`):**
   - Connects to `OLLAMA_BASE_URL` (`http://localhost:11434/api/chat`).
   - Model fallback chain: `OLLAMA_MODEL` (`llama3.2:3b`) -> `gemma4:e2b` -> `llama3.2:1b`.
2. **Production on Vercel (`HF_TOKEN` configured):**
   - Connects to Hugging Face Inference Router (`https://router.huggingface.co/v1/chat/completions`).
   - Model fallback chain: `HF_MODEL` (`meta-llama/Llama-3.2-3B-Instruct`) -> `Qwen/Qwen2.5-7B-Instruct`.
3. **Grounded Agentic RAG Fallback:**
   - When neither local Ollama nor `HF_TOKEN` is reachable, `rag_engine.py` synthesizes a grounded first-person answer directly from the retrieved Agentic RAG chunks so the endpoint remains reliable with zero 500 errors.

---

## 3. Agentic RAG Pipeline (`rag_engine.py`)
1. **Context Resolution:** Resolves short follow-up queries against the shared `messages` history (preserving continuity across text, voice, and multimodal turns).
2. **Intent & Guardrail Classifier:** Blocks any pricing/budget/rate/quote queries before LLM invocation (`provider: "guardrail"`).
3. **Indexed Knowledge Retrieval:** Scores structured chunks built from `user_data` (identity, services, tech stack, experience, education, awards, projects, FAQs).
4. **Self-Correcting Query Expansion:** If initial retrieval confidence is low, expands query tokens with domain synonyms and re-ranks chunks.
5. **Traceable Pipeline Steps:** Returns compact `steps` metadata rendered collapsed by default in the chat UI.

---

## 4. Single-Session Text, Audio & Multimodal UI (`templates/partials/chat_widget.html`)
- **Single Shared Conversation State:** Text messages, spoken voice queries (`SpeechRecognition` / `webkitSpeechRecognition`), and file/image attachments (`image/*`, `.txt`, `.md`, `.json`, `.csv`) all share one `messages` array (`sessionStorage`) and `session_id` so context carries seamlessly across modes.
- **Audio Output:** Optional auto-speak toggle and per-message Listen button powered by `window.speechSynthesis` with cancellation token guards.
- **Multi-Model Selector:** Visitors can use `Auto (Dual Env)` or explicitly target local Ollama or Hugging Face models.
- **UI Placement:** Dark-mode glassmorphic `"Ask Rohit AI"` floating widget anchored cleanly above the WhatsApp floating action button across all pages (`/` and `/services*`, `/projects`, `/contact`).
