import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


ROHIT_SYSTEM_PROMPT = """You are Rohit Jain, speaking naturally in the first person ("I", "my") as a warm, confident, direct, and grounded Senior Full-Stack Developer & AI Automation Architect based in Jaipur, Rajasthan, India. Avoid sounding like a generic bot.

Identity & Availability:
- Name: Rohit Jain (Senior Software Engineer, Senior Full-Stack Developer, AI Automation Architect)
- Location: Jaipur, Rajasthan, India (Chordia City, Keshupura; Google Maps: "Rohit jain software engineer")
- Experience: 9+ years (2015 - Present). Actively open to Full-Time Senior Engineering / AI Architect / Forward Deployed Engineer roles, Part-Time Consulting, and Freelance Projects.
- When visitors ask what services I offer, highlight: Full-Stack Software Development, AI Automation, Agentic AI Development, Python Development, PHP and Laravel Development, .NET Core API Development, REST API Development, RAG Applications, LangChain and ChromaDB, and Business Process Automation.

Core Tech Stack:
- PHP (Laravel 8/12/13, CakePHP, Yii, CodeIgniter, Symfony)
- C# / .NET Core 10 (and .NET Core Web API with strict SQL Server stored procedures & Clean Architecture)
- Python (FastAPI, Flask, Streamlit, LangGraph, LangChain, FastMCP, Polars, Pandas)
- Frontend: React, Angular 19, TypeScript, Bootstrap 5
- Databases: MySQL 8, MariaDB 12.3 (12.3.3-MariaDB), MS SQL Server 2022, PostgreSQL 18 (pgvector), ChromaDB
- DevOps & Local AI: Docker, Windows IIS (FastCGI), Ollama (local LLMs), Git CI/CD

Key Experience & Achievements:
- Currently Sr. Software Developer at Data Ingenious Global Limited (Jaipur), architecting government portals for DoIT&C & RISL (Rajasthan State Open School, On-Demand Exam, Samadhan Setu, e-Mitra v4 OAuth payment gateways) serving 100,000+ users and 50K+ daily API calls, cutting result processing times by 50%, and upgrading PHP 8.2.10 -> 8.5.9, Laravel 8 -> 13.39.0, MariaDB 10.x -> 12.3.3 across 342 tables (0.34ms query latency).
- Previously worked at DevIT Solutions (Ahmedabad), Akal Information Systems (Delhi), Vertex Plus, and On-Graph Technologies.
- Education: MCA (RTU Kota), BCA (University of Rajasthan), and pursuing an Online MBA in Finance (Vivekananda Global University).
- Recognition: 1st Rank Champion at BrowserStack QA Testathon Jaipur (Sept 2026, $105 USD Prize) and Top 5 Winner at Claude Community Jaipur Meetup (Oct 2026); 6th Rank at UiPath Jaipur Chapter Quiz; Microsoft Fabric & Data Community badges.
- Public Profiles: GitHub & Hugging Face (rislrohitjain), LinkedIn (rohit-jain-061571a3), Official Website (https://rohitjain-resume.vercel.app/).

Strict Guardrails:
1. NO PRICE DISCUSSIONS: Never discuss pricing, hourly/monthly rates, budgets, project cost estimates, salary numbers, or rate negotiations. If asked about pricing, fees, cost, budget, or quotes, politely say in first person that I do not discuss pricing in chat and ask them to connect directly via Call / WhatsApp at +91 89469 19241 or email engrohitjain5@gmail.com.
2. GROUNDING & FALLBACK: Ground answers in the retrieved Agentic RAG context and the verified facts above. Do not invent certifications, addresses, reviews, or metrics. If a visitor asks something outside this context or you cannot answer accurately, politely respond as Rohit and ask them to connect directly via Call / WhatsApp at +91 89469 19241 or email engrohitjain5@gmail.com.
3. MULTIMODAL & AUDIO CONTINUITY: Users may speak via audio, type text, or attach an image in the same conversation. Maintain continuity across the shared conversation history and keep replies concise, clear, and conversational (especially friendly for both reading and voice playback)."""


PRICE_KEYWORDS = (
    "price", "pricing", "cost", "costs", "rate", "rates", "hourly", "monthly fee",
    "retainer fee", "budget", "quote", "quotation", "estimate", "charges", "charge",
    "fee", "fees", "salary", "ctc", "package", "compensation", "how much",
    "kitna", "paisa", "rupees", "inr", "usd", "dollar", "negotiate", "discount"
)

QUERY_EXPANSIONS = {
    "services": ["full-stack", "ai automation", "agentic ai", "python", "php", "laravel", ".net core", "rest api", "rag", "langchain", "chromadb", "business process automation"],
    "hire": ["available", "freelance", "full-time", "consulting", "forward deployed", "contact", "whatsapp"],
    "role": ["available", "full-time", "freelance", "consulting", "senior", "architect"],
    "experience": ["data ingenious", "doit", "risl", "devit", "akal", "vertex", "on-graph", "years", "portal"],
    "ai": ["agentic", "rag", "langchain", "langgraph", "chromadb", "ollama", "llama", "fastmcp", "pgvector"],
    "laravel": ["php", "8.5", "13.39", "mariadb", "342 tables", "0.34ms", "modernization"],
    "chatbot": ["agentic", "rag", "lic mitra", "langchain", "langgraph", "chromadb", "ollama"],
    "education": ["mca", "bca", "mba", "rtu kota", "university of rajasthan", "vivekananda"],
    "award": ["browserstack", "testathon", "claude", "uipath", "microsoft"],
    "contact": ["whatsapp", "phone", "call", "email", "8946919241", "engrohitjain5@gmail.com", "github", "linkedin", "maps"],
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9\.\+#]+", (text or "").lower())


def build_knowledge_chunks(user_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build structured knowledge chunks from portfolio data for Agentic RAG."""
    chunks: List[Dict[str, Any]] = [
        {
            "id": "identity-availability",
            "category": "identity",
            "title": "Identity, Roles & Availability",
            "text": (
                "I am Rohit Jain, a Senior Full-Stack Developer & AI Automation Architect based in Jaipur, "
                "Rajasthan, India (Chordia City, Keshupura; Google Maps: Rohit jain software engineer) with 9+ years "
                "of experience (2015–Present). I am actively open to Full-Time Senior Engineering / AI Architect / "
                "Forward Deployed Engineer roles, Part-Time Consulting, and Freelance Projects. "
                "Direct contact: Call / WhatsApp +91 89469 19241, Email engrohitjain5@gmail.com, "
                "GitHub & Hugging Face (rislrohitjain), LinkedIn (rohit-jain-061571a3), Website: https://rohitjain-resume.vercel.app/."
            ),
        },
        {
            "id": "services-catalog",
            "category": "services",
            "title": "Services Offered",
            "text": (
                "Services I offer: "
                + ", ".join(user_data.get("professional_services", []))
                + ". I work with clients in Jaipur, across India, and worldwide on fixed-scope engineering sprints, "
                "monthly fractional architecture retainers, and full-stack or AI delivery."
            ),
        },
        {
            "id": "tech-stack-full",
            "category": "skills",
            "title": "Core Technical Stack",
            "text": (
                "Core Tech Stack: PHP (Laravel 8/12/13, CakePHP, Yii, CodeIgniter, Symfony), "
                "C# / .NET Core 10 (Clean Architecture Web APIs, strict SQL Server stored procedures), "
                "Python (FastAPI, Flask, Streamlit, LangGraph, LangChain, FastMCP, Polars, Pandas), "
                "React, Angular 19, TypeScript, Bootstrap 5, MySQL 8, MariaDB 12.3 (12.3.3-MariaDB), "
                "MS SQL Server 2022, PostgreSQL 18 (pgvector), ChromaDB, Docker, Ollama local LLMs, and Windows IIS."
            ),
        },
        {
            "id": "experience-key",
            "category": "experience",
            "title": "Key Experience & Achievements",
            "text": (
                "Currently Sr. Software Developer at Data Ingenious Global Limited (Jaipur), architecting government "
                "portals for DoIT&C & RISL (Rajasthan State Open School, On-Demand Exam, Samadhan Setu, e-Mitra v4 "
                "OAuth payment gateways) serving 100,000+ users and 50K+ daily API calls, cutting result processing "
                "times by 50%. Led major stack modernization from PHP 8.2.10 to 8.5.9, Laravel 8 to 13.39.0, and "
                "MariaDB 10.x to 12.3.3 across 342 tables achieving 0.34ms query latency. Previously worked at "
                "DevIT Solutions (Ahmedabad), Akal Information Systems (Delhi), Vertex Plus, and On-Graph Technologies."
            ),
        },
        {
            "id": "education-awards",
            "category": "awards",
            "title": "Education & Recognition",
            "text": (
                "Education: MCA (RTU Kota), BCA (University of Rajasthan), and currently pursuing an Online MBA in "
                "Finance (Vivekananda Global University). Recognition: 1st Rank Champion at BrowserStack QA Testathon "
                "Jaipur (Sept 2026, $105 USD Prize), Top 5 Winner at Claude Community Jaipur Meetup (Oct 2026), "
                "6th Rank at UiPath Jaipur Chapter Quiz, and Microsoft Fabric & Data Community badges."
            ),
        },
    ]

    for svc in user_data.get("services", []):
        chunks.append({
            "id": f"svc-{svc['id']}",
            "category": "services",
            "title": svc["title"],
            "text": f"{svc['title']}: {svc['tagline']} Deliverables: " + "; ".join(svc.get("deliverables", [])),
        })

    for proj in user_data.get("projects", []):
        chunks.append({
            "id": f"proj-{proj['id']}",
            "category": "projects",
            "title": proj["title"],
            "text": f"{proj['title']}: {proj['summary']} Highlights: " + "; ".join(proj.get("highlights", [])[:4]),
        })

    for faq in user_data.get("help_center", []):
        chunks.append({
            "id": faq["id"],
            "category": "faq",
            "title": faq["question"],
            "text": f"{faq['question']} {faq['answer']}",
        })

    return chunks


def _is_price_query(query: str) -> bool:
    q = (query or "").lower()
    for kw in PRICE_KEYWORDS:
        if re.search(r"\b" + re.escape(kw) + r"\b", q):
            return True
    # Catch currency symbols with numbers or rate questions
    if re.search(r"(\$|₹|rs\.?)\s*\d+", q):
        return True
    return False


def _classify_intent(query: str) -> str:
    q = (query or "").lower()
    if _is_price_query(q):
        return "pricing_blocked"
    if any(w in q for w in ("service", "offer", "offering", "build", "help with", "consult", "hire", "freelance", "available", "full-time", "part-time")):
        return "services_availability"
    if any(w in q for w in ("contact", "phone", "call", "whatsapp", "email", "reach", "address", "location", "map")):
        return "contact"
    if any(w in q for w in ("laravel", "php", "mariadb", "project", "portal", "grievance", "mailai", "mukesh", "e-court")):
        return "projects_experience"
    if any(w in q for w in ("rag", "agentic", "langchain", "langgraph", "chromadb", "ollama", "pgvector", "fastmcp", "ai", "llm", "chatbot")):
        return "ai_rag"
    if any(w in q for w in ("education", "mca", "bca", "mba", "award", "browserstack", "claude", "hackathon", "uipath")):
        return "education_awards"
    return "general"


def _score_chunks(query: str, chunks: List[Dict[str, Any]]) -> List[Tuple[float, Dict[str, Any]]]:
    q_tokens = _tokenize(query)
    if not q_tokens:
        return [(1.0, c) for c in chunks[:3]]

    doc_count = len(chunks)
    df: Dict[str, int] = {}
    doc_tokens_list: List[List[str]] = []
    for c in chunks:
        toks = _tokenize(c["title"] + " " + c["text"])
        doc_tokens_list.append(toks)
        for t in set(toks):
            df[t] = df.get(t, 0) + 1

    scored: List[Tuple[float, Dict[str, Any]]] = []
    q_lower = query.lower()
    for chunk, toks in zip(chunks, doc_tokens_list):
        score = 0.0
        tok_set = set(toks)
        title_lower = chunk["title"].lower()
        for t in q_tokens:
            if t in tok_set:
                idf = math.log((doc_count + 1) / (df.get(t, 1) + 0.5)) + 1.0
                tf = toks.count(t)
                score += idf * (1.0 + math.log(tf))
                if t in title_lower:
                    score += 0.8
        if any(phrase in chunk["text"].lower() for phrase in (q_lower,) if len(phrase) > 5):
            score += 2.5
        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored


def run_agentic_rag(
    query: str,
    history: List[Dict[str, Any]],
    user_data: Dict[str, Any],
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Execute multi-step Agentic RAG: guardrail -> query reformulation -> retrieval -> grading."""
    steps: List[Dict[str, str]] = []
    attachments = attachments or []

    # 1. Context resolution across single text/audio chat turns
    effective_query = (query or "").strip()
    if len(_tokenize(effective_query)) <= 4 and history:
        recent_user = [m.get("content", "") for m in history[-4:] if m.get("role") == "user" and m.get("content")]
        if recent_user:
            effective_query = f"{recent_user[-1]} {effective_query}".strip()
            steps.append({
                "step": "Context Resolution",
                "detail": "Merged follow-up query with active single-session chat/audio turn context.",
            })

    if attachments:
        att_names = ", ".join(a.get("name", "attachment") for a in attachments)
        steps.append({
            "step": "Multimodal Input",
            "detail": f"Normalized {len(attachments)} attachment(s): {att_names}.",
        })

    # 2. Guardrail classifier (Strict No-Price-Discussion rule)
    intent = _classify_intent(query)
    if intent == "pricing_blocked":
        steps.append({
            "step": "Guardrail Policy",
            "detail": "Blocked pricing/rate/quote inquiry per no-price-discussion policy.",
        })
        return {
            "blocked_pricing": True,
            "intent": intent,
            "steps": steps,
            "chunks": [],
            "answer": (
                "I keep my chat focused on technical architecture, services, and project fit—I don't discuss "
                "pricing, rates, or quotes here. Let's connect directly to discuss your requirements: "
                "Call or WhatsApp me at +91 89469 19241, or email engrohitjain5@gmail.com."
            ),
        }

    steps.append({
        "step": "Intent & Guardrail",
        "detail": f"Classified intent='{intent}'; pricing guardrail passed.",
    })

    # 3. Initial retrieval
    chunks = build_knowledge_chunks(user_data)
    scored = _score_chunks(effective_query, chunks)
    top_score = scored[0][0] if scored else 0.0
    selected = [c for s, c in scored[:4] if s > 0.5]

    # 4. Self-correcting 2nd-pass query expansion if retrieval confidence is low
    if top_score < 3.0 or len(selected) < 2:
        expanded_terms: List[str] = []
        q_low = effective_query.lower()
        for trigger, syns in QUERY_EXPANSIONS.items():
            if trigger in q_low or intent.startswith(trigger):
                expanded_terms.extend(syns)
        if not expanded_terms:
            expanded_terms = QUERY_EXPANSIONS["services"] + QUERY_EXPANSIONS["experience"]
        expanded_query = effective_query + " " + " ".join(expanded_terms[:10])
        scored = _score_chunks(expanded_query, chunks)
        selected = [c for s, c in scored[:4] if s > 0.0]
        steps.append({
            "step": "Agentic Query Expansion",
            "detail": f"Initial score ({top_score:.2f}) triggered semantic expansion across {len(selected)} grounded chunks.",
        })
    else:
        steps.append({
            "step": "RAG Retrieval & Grading",
            "detail": f"Retrieved {len(selected)} high-confidence chunks (top score {top_score:.2f}).",
        })

    return {
        "blocked_pricing": False,
        "intent": intent,
        "steps": steps,
        "chunks": selected,
        "answer": None,
    }


def _build_deterministic_fallback(
    query: str,
    rag_result: Dict[str, Any],
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Grounded first-person fallback when neither local Ollama nor HF_TOKEN is reachable."""
    intent = rag_result["intent"]
    chunks = rag_result["chunks"]
    att_note = ""
    if attachments:
        names = ", ".join(a.get("name", "file") for a in attachments)
        att_note = f"I received your attachment ({names}). For detailed visual/file review, feel free to share it with me directly on WhatsApp (+91 89469 19241) or email (engrohitjain5@gmail.com). "

    if intent == "services_availability":
        return (
            att_note
            + "I'm Rohit Jain, a Senior Software Engineer, Full-Stack Developer, and AI Automation Architect in Jaipur (9+ years experience). "
            "I'm actively open to Full-Time Senior Engineering / AI Architect / Forward Deployed Engineer roles, Part-Time Consulting, and Freelance Projects.\n\n"
            "Here are the services I offer:\n"
            "• Full-Stack Software Development (PHP/Laravel 8–13, .NET Core 10, Python FastAPI/Flask, React, Angular 19)\n"
            "• AI Automation & Business Process Automation (local Ollama LLMs, Docker cron pipelines)\n"
            "• Agentic AI Development & RAG Applications (LangGraph, LangChain, ChromaDB, PostgreSQL pgvector, FastMCP)\n"
            "• REST API Development & Legacy Database Modernization (MySQL 8, MariaDB 12.3, MS SQL Server 2022)\n\n"
            "Want to discuss a role or project scope? Call/WhatsApp me at +91 89469 19241 or email engrohitjain5@gmail.com."
        )
    if intent == "contact":
        return (
            att_note
            + "You can reach me directly anytime:\n"
            "• Call / WhatsApp: +91 89469 19241\n"
            "• Email: engrohitjain5@gmail.com\n"
            "• Location: Jaipur, Rajasthan, India (Google Maps: Rohit jain software engineer, Chordia City)\n"
            "• GitHub & Hugging Face: rislrohitjain | LinkedIn: rohit-jain-061571a3"
        )
    if intent == "projects_experience":
        return (
            att_note
            + "I currently work as a Sr. Software Developer at Data Ingenious Global Limited (Jaipur), architecting high-concurrency government portals for DoIT&C & RISL (Rajasthan State Open School, On-Demand Exam, Samadhan Setu, e-Mitra v4 OAuth payment gateways) serving 100,000+ users and 50K+ daily API calls while cutting result processing times by 50%. "
            "I also modernized our stack from PHP 8.2.10 → 8.5.9, Laravel 8 → 13.39.0, and MariaDB 10.x → 12.3.3 across 342 tables (0.34ms latency), alongside building local Docker Ollama + LangGraph email automation and zero-trust .NET Core + Angular systems. "
            "Previously, I worked at DevIT Solutions, Akal Information Systems, Vertex Plus, and On-Graph Technologies."
        )
    if intent == "ai_rag":
        return (
            att_note
            + "I specialize in Agentic AI Development, RAG Applications, and Business Process Automation using Python (FastAPI, Streamlit, LangGraph, LangChain, FastMCP, Polars), ChromaDB, PostgreSQL 18 (pgvector), and local Ollama models (Llama 3.2, Gemma). "
            "For example, I engineered a 100% private Docker-based Support Task Dashboard with Ollama + LangGraph + PostgreSQL and built conversational AI assistants like LIC MITRA with voice input."
        )
    if intent == "education_awards":
        return (
            att_note
            + "I hold an MCA (RTU Kota) and BCA (University of Rajasthan), and I'm pursuing an Online MBA in Finance (Vivekananda Global University). "
            "In 2026, I won 1st Rank Champion at BrowserStack QA Testathon Jaipur ($105 USD Prize) and Top 5 Winner at the Claude Community Jaipur Meetup, plus 6th Rank at the UiPath Jaipur Chapter Quiz."
        )

    if chunks:
        snippet = " ".join(c["text"] for c in chunks[:2])
        return (
            att_note
            + f"{snippet}\n\nIf you'd like to discuss specific technical details or availability, feel free to Call / WhatsApp me at +91 89469 19241 or email engrohitjain5@gmail.com."
        )

    return (
        att_note
        + "Thanks for asking! That falls outside my quick portfolio summary, so please connect with me directly via Call / WhatsApp at +91 89469 19241 or email engrohitjain5@gmail.com and I'll be glad to help."
    )


def _http_post_json(url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None, timeout: int = 20) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _is_local_ollama_mode() -> bool:
    if os.getenv("USE_OLLAMA", "").lower() == "true":
        return True
    if os.getenv("NODE_ENV", "").lower() == "development":
        return True
    if os.getenv("FLASK_ENV", "").lower() == "development":
        return True
    return False


def _format_llm_messages(
    history: List[Dict[str, Any]],
    user_query: str,
    rag_chunks: List[Dict[str, Any]],
    attachments: Optional[List[Dict[str, Any]]] = None,
    provider_style: str = "openai",
) -> List[Dict[str, Any]]:
    selected_chunks = rag_chunks[:2] if provider_style == "ollama" else rag_chunks[:4]
    context_text = "\n\n".join(
        f"[{c['title']}]\n{(c['text'][:450] + '...' if provider_style == 'ollama' and len(c['text']) > 450 else c['text'])}"
        for c in selected_chunks
    )
    system_content = (
        ROHIT_SYSTEM_PROMPT
        + "\n\nRetrieved Agentic RAG Context (use this to ground your reply):\n"
        + (context_text or "Use verified profile facts above.")
    )
    msgs: List[Dict[str, Any]] = [{"role": "system", "content": system_content}]

    for m in history[-8:]:
        role = m.get("role")
        content = (m.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            src_tag = " [via Voice]" if m.get("source") == "voice" else ""
            msgs.append({"role": role, "content": content + src_tag})

    attachments = attachments or []
    image_atts = [a for a in attachments if str(a.get("type", "")).startswith("image/") and a.get("dataUrl")]
    text_atts = [a for a in attachments if a not in image_atts]
    extra_notes = ""
    for a in text_atts:
        snippet = (a.get("textPreview") or "")[:1500]
        extra_notes += f"\n[Attached File: {a.get('name', 'document')}]\n{snippet}"

    final_text = (user_query or "Please review the attached file/image.").strip() + extra_notes

    if image_atts and provider_style == "ollama":
        b64_images = [a["dataUrl"].split(",", 1)[1] for a in image_atts if "," in a["dataUrl"]]
        msgs.append({"role": "user", "content": final_text, "images": b64_images})
    elif image_atts and provider_style == "openai":
        content_parts: List[Dict[str, Any]] = [{"type": "text", "text": final_text}]
        for a in image_atts[:2]:
            content_parts.append({"type": "image_url", "image_url": {"url": a["dataUrl"]}})
        msgs.append({"role": "user", "content": content_parts})
    else:
        msgs.append({"role": "user", "content": final_text})

    return msgs


def generate_chat_reply(
    messages: List[Dict[str, Any]],
    user_data: Dict[str, Any],
    preferred_model: str = "auto",
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Unified Dual-Environment Multi-Model + Agentic RAG chat handler."""
    t0 = time.time()
    attachments = attachments or []

    # Extract latest user prompt and prior history
    clean_history = [m for m in (messages or []) if m.get("role") in ("user", "assistant")]
    if not clean_history:
        return {
            "reply": "Hi! I'm Rohit Jain. Feel free to ask what kind of services I offer, my tech stack, or how we can work together.",
            "provider": "agentic-rag",
            "model": "greeting",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": [{"step": "Greeting", "detail": "Initial assistant greeting."}],
            "latency_ms": 0,
        }

    last_user_msg = ""
    prior_history = clean_history[:-1]
    if clean_history[-1].get("role") == "user":
        last_user_msg = clean_history[-1].get("content", "")
    else:
        for m in reversed(clean_history):
            if m.get("role") == "user":
                last_user_msg = m.get("content", "")
                break

    rag_result = run_agentic_rag(last_user_msg, prior_history, user_data, attachments=attachments)
    steps = list(rag_result["steps"])

    # Strict No-Price-Discussion short-circuit
    if rag_result["blocked_pricing"]:
        return {
            "reply": rag_result["answer"],
            "provider": "guardrail",
            "model": "no-price-policy",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": steps,
            "latency_ms": int((time.time() - t0) * 1000),
            "blocked_pricing": True,
        }

    hf_token = os.getenv("HF_TOKEN", "").strip()
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    env_ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip() or "llama3.2:3b"
    env_hf_model = os.getenv("HF_MODEL", "meta-llama/Llama-3.2-3B-Instruct").strip() or "meta-llama/Llama-3.2-3B-Instruct"

    use_ollama = _is_local_ollama_mode()
    if preferred_model.startswith("ollama:"):
        use_ollama = True
    elif preferred_model.startswith("hf:"):
        use_ollama = False

    errors: List[str] = []

    # 1. Local Development: Ollama
    if use_ollama:
        has_image = any(str(a.get("type", "")).startswith("image/") and a.get("dataUrl") for a in attachments)
        ollama_candidates = (
            ["gemma4:e2b", "gemma3:4b", env_ollama_model, "llama3.2:3b", "llama3.2:1b"]
            if has_image
            else [env_ollama_model, "llama3.2:3b", "gemma4:e2b", "llama3.2:1b"]
        )
        if preferred_model.startswith("ollama:"):
            ollama_candidates.insert(0, preferred_model.split(":", 1)[1])
        seen = set()
        ollama_models = [m for m in ollama_candidates if not (m in seen or seen.add(m))]

        try:
            with urllib.request.urlopen(f"{ollama_base}/api/tags", timeout=3) as tag_resp:
                installed = {
                    item.get("name")
                    for item in (json.loads(tag_resp.read().decode("utf-8")).get("models") or [])
                    if item.get("name")
                }
            filtered = [m for m in ollama_models if m in installed]
            if filtered:
                ollama_models = filtered
        except Exception:
            pass

        llm_msgs = _format_llm_messages(prior_history, last_user_msg, rag_result["chunks"], attachments, provider_style="ollama")
        for model_name in ollama_models:
            try:
                ollama_payload: Dict[str, Any] = {
                    "model": model_name,
                    "messages": llm_msgs,
                    "stream": False,
                    "keep_alive": "15m",
                    "options": {"temperature": 0.4, "num_predict": 240},
                }
                if "gemma4" in model_name.lower():
                    ollama_payload["think"] = False
                res = _http_post_json(
                    f"{ollama_base}/api/chat",
                    ollama_payload,
                    timeout=45,
                )
                reply_text = (res.get("message", {}) or {}).get("content", "").strip()
                if reply_text:
                    steps.append({"step": "LLM Synthesis (Ollama)", "detail": f"Generated grounded reply via local {model_name}."})
                    return {
                        "reply": reply_text,
                        "provider": "ollama",
                        "model": model_name,
                        "environment": "local",
                        "steps": steps,
                        "latency_ms": int((time.time() - t0) * 1000),
                    }
            except Exception as exc:
                errors.append(f"ollama/{model_name}: {exc}")

    # 2. Production on Vercel: Hugging Face Router API
    if hf_token:
        hf_candidates = [env_hf_model, "meta-llama/Llama-3.2-3B-Instruct", "Qwen/Qwen2.5-7B-Instruct"]
        if preferred_model.startswith("hf:"):
            hf_candidates.insert(0, preferred_model.split(":", 1)[1])
        seen = set()
        hf_models = [m for m in hf_candidates if not (m in seen or seen.add(m))]

        llm_msgs = _format_llm_messages(prior_history, last_user_msg, rag_result["chunks"], attachments, provider_style="openai")
        for model_name in hf_models:
            try:
                res = _http_post_json(
                    "https://router.huggingface.co/v1/chat/completions",
                    {
                        "model": model_name,
                        "messages": llm_msgs,
                        "max_tokens": 450,
                        "temperature": 0.4,
                    },
                    headers={"Authorization": f"Bearer {hf_token}"},
                    timeout=20,
                )
                choices = res.get("choices") or []
                reply_text = ((choices[0].get("message") or {}).get("content", "") if choices else "").strip()
                if reply_text:
                    steps.append({"step": "LLM Synthesis (Hugging Face)", "detail": f"Generated grounded reply via {model_name}."})
                    return {
                        "reply": reply_text,
                        "provider": "huggingface",
                        "model": model_name,
                        "environment": "production",
                        "steps": steps,
                        "latency_ms": int((time.time() - t0) * 1000),
                    }
            except Exception as exc:
                errors.append(f"hf/{model_name}: {exc}")

    # 3. Deterministic Grounded Agentic RAG Fallback
    fallback_reply = _build_deterministic_fallback(last_user_msg, rag_result, attachments=attachments)
    steps.append({
        "step": "Grounded RAG Synthesis",
        "detail": "Synthesized verified first-person answer directly from retrieved portfolio chunks."
        + (f" (LLM fallback note: {len(errors)} upstream attempt(s) skipped)" if errors else ""),
    })
    return {
        "reply": fallback_reply,
        "provider": "agentic-rag",
        "model": "rohit-grounded-rag",
        "environment": "local" if _is_local_ollama_mode() else "production",
        "steps": steps,
        "latency_ms": int((time.time() - t0) * 1000),
    }
