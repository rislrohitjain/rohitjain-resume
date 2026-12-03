---
name: rohitjain-portfolio-ai
description: >-
  Guides development, SEO/GEO optimization, Agentic RAG chat enhancements,
  dual-environment Ollama/Hugging Face LLM routing, and unified text/audio/multimodal
  chat widget updates for the rohitjain-resume Flask & Vercel application.
---

# Rohit Jain Portfolio & Agentic AI Skill

Use this skill whenever modifying the portfolio application in `d:\projects\python\rohitjain-resume` (`app.py`, `rag_engine.py`, `templates/`, `static/`, `public/`).

## 1. Architecture & Key Files
- **`app.py`**: Flask entrypoint, `user_data`, SEO/landing routes (`/`, `/services`, `/services/<slug>`, `/projects`, `/contact`, `/images/<filename>`), and AI chat endpoints (`POST /api/chat`, `GET /api/chat/status`).
- **`rag_engine.py`**: Agentic RAG indexing, no-price-discussion guardrail classifier, 2-step self-correcting query expansion, multimodal attachment normalization, and dual-environment multi-model router (Ollama local -> Hugging Face Router -> grounded RAG fallback).
- **`templates/index.html` & `templates/landing.html`**: Main Bento portfolio and dedicated crawlable service/project/contact landing pages, both including `templates/partials/chat_widget.html`.
- **`templates/partials/chat_widget.html`**: Dark-mode glassmorphic `"Ask Rohit AI"` floating widget sharing one `messages` history across text, Web Speech mic input, TTS output, and image/file attachments.
- **`agent.md`**: Persona, guardrails, and Agentic RAG architectural specification.

## 2. Hard Rules & Guardrails
1. **No Price Discussions in AI Chat:** Any pricing, hourly/monthly rate, quote, budget, or salary question must be intercepted by the guardrail/prompt and redirected to `+91 89469 19241` or `engrohitjain5@gmail.com`.
2. **Single Unified Chat & Audio State:** Text inputs, voice transcripts (`source: "voice"`), and multimodal attachments must stay in the exact same `chatHistory` / `messages` payload sent to `/api/chat`.
3. **Zero Heavy Dependencies for Vercel:** Keep `requirements.txt` minimal (`flask`, `gunicorn`); use Python standard library (`urllib.request`, `json`) in `rag_engine.py` for Ollama and Hugging Face Router calls.
4. **Asset & Metadata Sync:** Mirror updates to `robots.txt`, `sitemap.xml`, `llms.txt`, `llms-full.txt`, and `/images/*` across `static/`, `public/`, and `public/static/`, keeping explicit `image/webp` MIME handling in `app.py`.

## 3. Verification Checklist
1. Run local Python verification against `app.app.test_client()`:
   - All HTML pages (`/`, `/services`, `/services/*`, `/projects`, `/contact`) return `200`.
   - `/api/chat/status` returns `200` and `/api/chat` handles services queries, no-price guardrail blocking, multi-turn text+voice history, multimodal image attachments, and SSE `stream: true`.
   - WebP images return `200` with `Content-Type: image/webp`.
2. Verify `git status` and ensure no `.env` secrets or tokens are committed.
3. Push to `origin/main` and deploy/verify via `npx vercel --prod --yes`.
