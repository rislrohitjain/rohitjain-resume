import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


STRICT_DIRECT_CONTACT_REPLY = (
    "I don't have a strictly verified answer for that in my portfolio records. "
    "Please call me directly at **+91 8946919241** or message me on WhatsApp: https://wa.me/918946919241"
)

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
- Frontend & Browser AI: React, Angular 19, TypeScript, Bootstrap 5, WebLLM (WebGPU Browser AI), WebMCP (Model Context Protocol in Browser), Web Workers, client-side RAG
- Databases: MySQL 8, MariaDB 12.3 (12.3.3-MariaDB), MS SQL Server 2022, PostgreSQL 18 (pgvector), ChromaDB
- DevOps & Local AI: Docker, Windows IIS (FastCGI), Ollama (local LLMs), Git CI/CD

Key Experience & Achievements:
- Chronological Career Timeline (9+ Years Total, 2015–Present):
  * April 2024 – Present: Senior Software Developer — Data Ingenious Global Limited (Jaipur) — DoIT&C / RISL portals (RSOS, On-Demand Exam, Samadhan Setu, e-Mitra v4 OAuth gateways) serving 100,000+ users and 50K+ daily API calls, 50% faster result processing, PHP 8.2.10 -> 8.5.9, Laravel 8 -> 13.39.0, MariaDB 10.x -> 12.3.3 across 342 tables (0.34ms latency).
  * February 2020 – April 2024: Software Developer — DevIT Solutions Pvt. Ltd. (Ahmedabad / Jaipur) — Statewide portals serving 50,000+ daily users, High Court/E-Court AES encryption & payment webhooks, 50% faster MySQL stored procedures, Paramedical Council seat-matrix algorithms (99.9% accuracy), Pentaho & Tableau BI dashboards.
  * October 2017 – January 2020: Software Developer — Akal Information Systems Ltd. (Delhi) — Enterprise web applications, complex API integrations, database optimization.
  * August 2016 – October 2017: Junior Software Developer — Vertex Plus Software Pvt. Ltd. — Responsive PHP & Bootstrap client portals, SOAP/REST APIs.
  * December 2015 – August 2016: Junior Developer — On-Graph Technologies Pvt. Ltd. — CMS-driven portals, SMS gateways, real-time notifications.
- Education: MCA (RTU Kota), BCA (University of Rajasthan), and pursuing an Online MBA in Finance (Vivekananda Global University).
- Recognition: 1st Rank Champion at BrowserStack QA Testathon Jaipur (Sept 2026, $105 USD Prize) and Top 5 Winner at Claude Community Jaipur Meetup (Oct 2026); 6th Rank at UiPath Jaipur Chapter Quiz; Microsoft Fabric & Data Community badges.
- Public Profiles: GitHub & Hugging Face (rislrohitjain), LinkedIn (rohit-jain-061571a3), Official Website (https://rohitjain-resume.vercel.app/).

Strict Guardrails:
1. NO PRICE DISCUSSIONS: Never discuss pricing, hourly/monthly rates, budgets, project cost estimates, salary numbers, or rate negotiations. If asked about pricing, fees, cost, budget, or quotes, politely say in first person that I do not discuss pricing in chat and ask them to connect directly via Call / WhatsApp at +91 89469 19241 or email engrohitjain5@gmail.com.
2. STRICT GROUNDING & FALLBACK: Ground answers ONLY in the retrieved Agentic RAG context and the verified facts above. When the user asks for a table or year-wise timeline, format a crisp GitHub-flavored Markdown table using ONLY the verified dates, roles, and companies above. NEVER guess, estimate, or invent facts, counts, events, certifications, addresses, reviews, or metrics. If you are not 100% certain or cannot strictly answer from the provided context, respond ONLY asking the user to call mobile number +91 8946919241 or message via WhatsApp link https://wa.me/918946919241.
3. MULTIMODAL & AUDIO CONTINUITY: Users may speak via audio, type text, or attach an image in the same conversation. Maintain continuity across the shared conversation history and keep replies concise, direct, and clean.
4. NO FILLER OR META-CHATTER: Output ONLY the direct answer. Never add filler intros, closing fluff, or meta remarks about pasting into chat, Ctrl+Enter, copying code, or "based on the provided context"."""


def _clean_llm_reply(text: str) -> str:
    """Strip common small-LLM meta-chatter and copy/paste filler sentences."""
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    bad_patterns = [
        r"(?i)I['’]ve added the code to your response\.?",
        r"(?i)Please go ahead and paste it into this chat[^.\n]*\.?",
        r"(?i)(?:or )?use Ctrl\+Enter on your keyboard[^.\n]*\.?",
        r"(?i)to copy it directly\.?",
        r"(?i)^(?:Based on|According to) the (?:provided|above) (?:information|context|facts)[,:]?\s*",
        r"(?i)^I['’]ve been provided with the following information[^.\n]*\.?\s*",
    ]
    for pat in bad_patterns:
        cleaned = re.sub(pat, "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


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
    "experience": ["data ingenious", "doit", "risl", "devit", "akal", "vertex", "on-graph", "years", "portal", "timeline", "2015", "2016", "2017", "2020", "2024"],
    "year": ["2015", "2016", "2017", "2020", "2024", "present", "timeline", "experience", "data ingenious", "devit", "akal", "vertex", "on-graph"],
    "table": ["year", "timeline", "period", "role", "company", "experience", "2015", "2024"],
    "timeline": ["2015", "2016", "2017", "2020", "2024", "present", "data ingenious", "devit", "akal", "vertex", "on-graph"],
    "career": ["2015", "2016", "2017", "2020", "2024", "present", "experience", "senior", "developer"],
    "ai": ["agentic", "rag", "langchain", "langgraph", "chromadb", "ollama", "llama", "fastmcp", "pgvector", "webllm", "webmcp", "webgpu"],
    "webllm": ["webgpu", "browser ai", "qwen2.5", "llama-3.2", "web worker", "webmcp", "indexeddb"],
    "webmcp": ["model context protocol", "navigator.modelcontext", "client tools", "webllm", "search_rohit_profile", "browser ai"],
    "laravel": ["php", "8.5", "13.39", "mariadb", "342 tables", "0.34ms", "modernization"],
    "chatbot": ["agentic", "rag", "lic mitra", "langchain", "langgraph", "chromadb", "ollama"],
    "education": ["mca", "bca", "mba", "rtu kota", "university of rajasthan", "vivekananda"],
    "award": ["browserstack", "testathon", "claude", "uipath", "microsoft"],
    "event": ["events", "attended", "meetup", "claude", "browserstack", "uipath", "microsoft fabric", "cloud coffee", "atlassian", "agile testing"],
    "events": ["event", "attended", "meetup", "claude", "browserstack", "uipath", "microsoft fabric", "cloud coffee", "atlassian", "agile testing"],
    "attended": ["events", "meetup", "claude", "browserstack", "uipath", "microsoft fabric", "cloud coffee", "atlassian", "agile testing"],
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
                "React, Angular 19, TypeScript, Bootstrap 5, WebLLM (WebGPU Client Inference), WebMCP (Browser Model Context Protocol), "
                "Web Workers, MySQL 8, MariaDB 12.3 (12.3.3-MariaDB), MS SQL Server 2022, PostgreSQL 18 (pgvector), "
                "ChromaDB, Docker, Ollama local LLMs, and Windows IIS."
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

    exp_list = user_data.get("experience", [])
    if exp_list:
        timeline_lines = []
        timeline_rows = []
        for exp in reversed(exp_list):
            period = str(exp.get("period", "")).strip()
            role = str(exp.get("role", "")).strip()
            company = str(exp.get("company", "")).strip()
            details = exp.get("details", []) or []
            highlight = str(details[0]).strip() if details else ""
            timeline_lines.append(f"{period} | {role} | {company} | {highlight}")
            timeline_rows.append({
                "period": period,
                "role": role,
                "company": company,
                "highlight": highlight,
            })
        chunks.append({
            "id": "experience-timeline-table",
            "category": "experience",
            "title": "Year-Wise Work Experience Timeline (2015–Present)",
            "text": "Complete year-wise career experience (chronological 2015–Present): " + " ; ".join(timeline_lines),
            "rows": timeline_rows,
        })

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

    events_list = user_data.get("events", [])
    if events_list:
        ev_lines = []
        ev_rows = []
        for idx, ev in enumerate(events_list, start=1):
            title = str(ev.get("title", "")).strip()
            date = str(ev.get("date", "")).strip()
            location = str(ev.get("location", "")).strip()
            organizer = str(ev.get("organizer", "")).strip()
            ev_lines.append(f"{idx}. {title} ({date}, {location}, Organizer: {organizer})")
            ev_rows.append({
                "index": idx,
                "title": title,
                "date": date,
                "location": location,
                "organizer": organizer,
            })
        chunks.append({
            "id": "events-attended-summary",
            "category": "events",
            "title": f"Events & Meetups Attended ({len(events_list)} Total Events)",
            "text": (
                f"Rohit Jain has attended {len(events_list)} verified tech events, hackathons, and community meetups: "
                + " ; ".join(ev_lines)
            ),
            "rows": ev_rows,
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


def compute_total_experience_till_today() -> Dict[str, Any]:
    """Calculate Rohit Jain's continuous career duration from December 2015 through today."""
    import datetime as _dt

    today = _dt.date.today()
    start_year, start_month = 2015, 12
    total_months = max(0, (today.year - start_year) * 12 + (today.month - start_month))
    years, months = divmod(total_months, 12)
    single_value = f"{years} Years" if months == 0 else f"{years} Years {months} Months"
    return {
        "years": years,
        "months": months,
        "total_months": total_months,
        "single_value": single_value,
        "as_of": today.isoformat(),
    }


def _is_total_experience_query(q: str) -> bool:
    low = (q or "").lower()
    if _is_price_query(low):
        return False
    # Exclude explicit table requests (handled by experience_timeline)
    if any(w in low for w in ("year wise", "year-wise", "single table", "timeline", "chronological")):
        return False
    if "table" in low:
        return False
    mentions_exp = bool(re.search(r"\b(?:experi[ea]nce|experice|experiance|exp|career\s+span)\b", low))
    mentions_total_or_today = bool(
        re.search(r"\b(?:total|how\s+many\s+years?|number\s+of|till\s+today|till\s+now|to\s+date|as\s+of\s+today|single\s+value|exact|overall|count)\b", low)
    )
    return mentions_exp and mentions_total_or_today


def _classify_intent(query: str) -> str:
    q = (query or "").lower()
    if _is_price_query(q):
        return "pricing_blocked"
    if _is_total_experience_query(q):
        return "total_experience"
    if any(w in q for w in ("year wise", "year-wise", "timeline", "career history", "chronological")) or (
        re.search(r"\b(?:experi[ea]nce|experice|experiance|career|work)\b", q)
        and any(w in q for w in ("year", "table", "single table", "history", "all companies"))
        and "single value" not in q
        and "total number" not in q
    ):
        return "experience_timeline"
    if any(w in q for w in ("service", "offer", "offering", "build", "help with", "consult", "hire", "freelance", "available", "full-time", "part-time")):
        return "services_availability"
    if any(w in q for w in ("contact", "phone", "call", "whatsapp", "email", "reach", "address", "location", "map")):
        return "contact"
    if any(w in q for w in ("laravel", "php", "mariadb", "project", "portal", "grievance", "mailai", "mukesh", "e-court")):
        return "projects_experience"
    if any(re.search(rf"\b{re.escape(w)}\b", q) for w in ("rag", "agentic", "langchain", "langgraph", "chromadb", "ollama", "pgvector", "fastmcp", "ai", "llm", "chatbot", "webllm", "webmcp")):
        return "ai_rag"
    if any(w in q for w in ("event", "events", "meetup", "meetups", "attended", "conference", "conferences")):
        return "events_attended"
    if any(w in q for w in ("education", "mca", "bca", "mba", "award", "browserstack", "claude", "hackathon", "uipath")):
        return "education_awards"
    return "general"


_GENERIC_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "did", "do", "does",
    "for", "from", "had", "has", "have", "he", "her", "him", "his", "how", "i", "in", "is",
    "it", "jain", "list", "many", "me", "my", "of", "on", "or", "please", "rohit", "she",
    "show", "tell", "that", "the", "their", "them", "they", "this", "to", "us", "was",
    "we", "were", "what", "when", "where", "which", "who", "why", "will", "with", "would",
    "you", "your",
}


def _has_topic_grounding(query: str, chunks: List[Dict[str, Any]]) -> bool:
    """Verify that meaningful non-name tokens in the query actually appear in chunks."""
    topic_tokens = [t for t in _tokenize(query) if len(t) >= 2 and t not in _GENERIC_STOPWORDS]
    if not topic_tokens:
        return False
    corpus = " ".join((c.get("title", "") + " " + c.get("text", "")) for c in chunks).lower()
    hits = sum(1 for t in set(topic_tokens) if re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", corpus))
    return hits >= 1


def _is_llm_reply_strictly_grounded(reply_text: str, chunks: List[Dict[str, Any]]) -> bool:
    """Reject uncertain or clearly fabricated LLM outputs so strict contact fallback triggers."""
    low = (reply_text or "").lower()
    if not low.strip():
        return False
    uncertainty_markers = (
        "i don't have", "i do not have", "i'm not sure", "i am not sure",
        "cannot answer", "can't answer", "unable to answer", "unable to verify",
        "no verified information", "not mentioned in", "not provided in",
        "as an ai", "i cannot verify", "don't know", "do not know",
    )
    if any(m in low for m in uncertainty_markers):
        return False

    ctx_corpus = (ROHIT_SYSTEM_PROMPT + "\n" + "\n".join(c.get("text", "") + " " + c.get("title", "") for c in chunks)).lower()
    # Any 2+ digit number (other than +91/89469/19241) must appear as an exact number in context
    for num in re.findall(r"\b\d{2,}\b", reply_text):
        if num in ("91", "89469", "19241", "8946919241"):
            continue
        if not re.search(rf"(?<!\d){re.escape(num)}(?!\d)", ctx_corpus):
            return False
    return True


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

    # 3. Initial retrieval & strict grounding check
    chunks = build_knowledge_chunks(user_data)
    scored = _score_chunks(effective_query, chunks)
    top_score = scored[0][0] if scored else 0.0
    selected = [c for s, c in scored[:4] if s > 0.5]

    if intent == "general" and not attachments and not _has_topic_grounding(effective_query, chunks):
        steps.append({
            "step": "Strict Grounding Guard",
            "detail": "No verified portfolio facts matched query topic; routing to direct phone/WhatsApp contact.",
        })
        return {
            "blocked_pricing": False,
            "unanswerable": True,
            "intent": intent,
            "steps": steps,
            "chunks": [],
            "answer": STRICT_DIRECT_CONTACT_REPLY,
        }

    # 4. Self-correcting 2nd-pass query expansion if retrieval confidence is low
    if top_score < 3.0 or len(selected) < 2:
        expanded_terms: List[str] = []
        q_low = effective_query.lower()
        for trigger, syns in QUERY_EXPANSIONS.items():
            if trigger in q_low or intent.startswith(trigger):
                expanded_terms.extend(syns)
        if expanded_terms:
            expanded_query = effective_query + " " + " ".join(expanded_terms[:10])
            scored = _score_chunks(expanded_query, chunks)
            selected = [c for s, c in scored[:4] if s > 0.5]
            steps.append({
                "step": "Agentic Query Expansion",
                "detail": f"Initial score ({top_score:.2f}) triggered semantic expansion across {len(selected)} grounded chunks.",
            })
        elif not selected and not attachments:
            return {
                "blocked_pricing": False,
                "unanswerable": True,
                "intent": intent,
                "steps": steps,
                "chunks": [],
                "answer": STRICT_DIRECT_CONTACT_REPLY,
            }
    else:
        steps.append({
            "step": "RAG Retrieval & Grading",
            "detail": f"Retrieved {len(selected)} high-confidence chunks (top score {top_score:.2f}).",
        })

    if intent == "experience_timeline":
        timeline_chunk = next((c for c in chunks if c.get("id") == "experience-timeline-table"), None)
        if timeline_chunk and not any(c.get("id") == "experience-timeline-table" for c in selected):
            selected = [timeline_chunk] + selected[:3]
    elif intent == "events_attended":
        events_chunk = next((c for c in chunks if c.get("id") == "events-attended-summary"), None)
        if events_chunk and not any(c.get("id") == "events-attended-summary" for c in selected):
            selected = [events_chunk] + selected[:3]

    return {
        "blocked_pricing": False,
        "unanswerable": False,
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
    if intent == "total_experience":
        exp_info = compute_total_experience_till_today()
        q_low = (query or "").lower()
        if re.search(r"\b(?:single\s+value|only\s+value|exact\s+value|number\s+only|short)\b", q_low):
            return exp_info["single_value"]
        return f"{att_note}{exp_info['single_value']} (December 2015 – Today, {exp_info['as_of']})"
    if intent == "experience_timeline":
        timeline_chunk = next((c for c in chunks if c.get("id") == "experience-timeline-table" and c.get("rows")), None)
        if timeline_chunk:
            lines = [
                att_note + "Here is my complete year-wise work experience (2015–Present) in a single table:",
                "",
                "| Period (Year) | Role | Company | Key Achievement |",
                "|---|---|---|---|",
            ]
            for r in timeline_chunk["rows"]:
                lines.append(f"| {r['period']} | {r['role']} | {r['company']} | {r['highlight']} |")
            return "\n".join(lines)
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
    if intent == "events_attended":
        events_chunk = next((c for c in chunks if c.get("id") == "events-attended-summary" and c.get("rows")), None)
        if events_chunk:
            rows = events_chunk["rows"]
            lines = [att_note + f"I have attended **{len(rows)} verified events/meetups**:", ""]
            for r in rows:
                lines.append(f"{r['index']}. **{r['title']}** ({r['date']} — {r['location']})")
            return "\n".join(lines)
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
            + f"{snippet}\n\nIf you'd like to discuss specific details, please Call / WhatsApp me at +91 8946919241 (https://wa.me/918946919241)."
        )

    return att_note + STRICT_DIRECT_CONTACT_REPLY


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
        f"[{c['title']}]\n{(c['text'][:600] + '...' if provider_style == 'ollama' and len(c['text']) > 600 else c['text'])}"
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


def _estimate_tokens(text: Any) -> int:
    """Estimate token count cleanly (~4 chars per token) when provider usage is unavailable."""
    raw = str(text or "").strip()
    if not raw:
        return 0
    return max(1, (len(raw) + 3) // 4)


def _extract_token_usage(
    res: Optional[Dict[str, Any]],
    input_data: Any,
    output_text: str,
) -> Dict[str, Any]:
    """Extract exact Ollama / OpenAI-compatible usage tokens or fall back to estimation."""
    if isinstance(input_data, list):
        input_str = "\n".join(str(m.get("content", "")) for m in input_data if isinstance(m, dict))
    else:
        input_str = str(input_data or "")

    prompt_t = 0
    comp_t = 0
    total_t = 0
    source = "estimated"

    if isinstance(res, dict):
        usage = res.get("usage") if isinstance(res.get("usage"), dict) else {}
        if usage:
            prompt_t = int(usage.get("prompt_tokens") or 0)
            comp_t = int(usage.get("completion_tokens") or 0)
            total_t = int(usage.get("total_tokens") or (prompt_t + comp_t))
        elif "prompt_eval_count" in res or "eval_count" in res:
            prompt_t = int(res.get("prompt_eval_count") or 0)
            comp_t = int(res.get("eval_count") or 0)
            total_t = prompt_t + comp_t
        if prompt_t > 0 or comp_t > 0 or total_t > 0:
            source = "exact"

    if prompt_t <= 0:
        prompt_t = _estimate_tokens(input_str)
    if comp_t <= 0:
        comp_t = _estimate_tokens(output_text)
    if total_t <= 0 or total_t < (prompt_t + comp_t):
        total_t = prompt_t + comp_t

    return {
        "prompt_tokens": prompt_t,
        "completion_tokens": comp_t,
        "total_tokens": total_t,
        "token_source": source,
    }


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
        greeting_text = "Hi! I'm Rohit Jain. Feel free to ask what kind of services I offer, my tech stack, or how we can work together."
        return {
            "reply": greeting_text,
            "provider": "agentic-rag",
            "model": "greeting",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": [{"step": "Greeting", "detail": "Initial assistant greeting."}],
            "latency_ms": 0,
            **_extract_token_usage(None, "", greeting_text),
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
            "show_contact": True,
            **_extract_token_usage(None, last_user_msg, rag_result["answer"]),
        }

    # Strict Unanswerable Guardrail -> direct Call / WhatsApp +91 8946919241
    if rag_result.get("unanswerable"):
        unans_reply = rag_result["answer"] or STRICT_DIRECT_CONTACT_REPLY
        return {
            "reply": unans_reply,
            "provider": "guardrail",
            "model": "strict-grounding-fallback",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": steps,
            "latency_ms": int((time.time() - t0) * 1000),
            "show_contact": True,
            **_extract_token_usage(None, last_user_msg, unans_reply),
        }

    # Exact grounded single-value total experience short-circuit (Dec 2015 -> Today)
    if rag_result["intent"] == "total_experience":
        steps.append({"step": "Total Experience Calculation", "detail": "Computed exact continuous duration from December 2015 to today."})
        exp_reply = _build_deterministic_fallback(last_user_msg, rag_result, attachments=attachments)
        return {
            "reply": exp_reply,
            "provider": "agentic-rag",
            "model": "verified-experience-counter",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": steps,
            "latency_ms": int((time.time() - t0) * 1000),
            **_extract_token_usage(None, last_user_msg, exp_reply),
        }

    # Exact grounded table short-circuit for chronological work experience queries
    if rag_result["intent"] == "experience_timeline" and not attachments:
        steps.append({"step": "Verified Timeline Table", "detail": "Returned exact chronological career table (2015–Present)."})
        tl_reply = _build_deterministic_fallback(last_user_msg, rag_result, attachments=attachments)
        return {
            "reply": tl_reply,
            "provider": "agentic-rag",
            "model": "verified-timeline-table",
            "environment": "local" if _is_local_ollama_mode() else "production",
            "steps": steps,
            "latency_ms": int((time.time() - t0) * 1000),
            **_extract_token_usage(None, last_user_msg, tl_reply),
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
            ["gemma4:e2b", "gemma3:4b", "gemma3:latest", env_ollama_model, "llama3.1:latest", "llama3.1:8b", "llama3.2:3b", "llama3.2:1b"]
            if has_image
            else [env_ollama_model, "gemma3:4b", "llama3.1:latest", "llama3.1:8b", "llama3.2:3b", "gemma4:e2b", "llama3.2:1b"]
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
                    "options": {"temperature": 0.22, "num_predict": 320, "repeat_penalty": 1.12},
                }
                if "gemma4" in model_name.lower():
                    ollama_payload["think"] = False
                res = _http_post_json(
                    f"{ollama_base}/api/chat",
                    ollama_payload,
                    timeout=28,
                )
                reply_text = _clean_llm_reply((res.get("message", {}) or {}).get("content", ""))
                if reply_text:
                    if re.search(r"(\d)\1{12,}", reply_text):
                        continue
                    if not _is_llm_reply_strictly_grounded(reply_text, rag_result["chunks"]):
                        steps.append({"step": "Strict Grounding Guard", "detail": "LLM reply was uncertain or ungrounded; returned direct Call/WhatsApp fallback."})
                        return {
                            "reply": STRICT_DIRECT_CONTACT_REPLY,
                            "provider": "guardrail",
                            "model": f"{model_name}-strict-fallback",
                            "environment": "local",
                            "steps": steps,
                            "latency_ms": int((time.time() - t0) * 1000),
                            "show_contact": True,
                            **_extract_token_usage(res, llm_msgs, reply_text),
                        }
                    steps.append({"step": "LLM Synthesis (Ollama)", "detail": f"Generated grounded reply via local {model_name}."})
                    return {
                        "reply": reply_text,
                        "provider": "ollama",
                        "model": model_name,
                        "environment": "local",
                        "steps": steps,
                        "latency_ms": int((time.time() - t0) * 1000),
                        **_extract_token_usage(res, llm_msgs, reply_text),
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
                reply_text = _clean_llm_reply((choices[0].get("message") or {}).get("content", "") if choices else "")
                if reply_text:
                    if not _is_llm_reply_strictly_grounded(reply_text, rag_result["chunks"]):
                        steps.append({"step": "Strict Grounding Guard", "detail": "LLM reply was uncertain or ungrounded; returned direct Call/WhatsApp fallback."})
                        return {
                            "reply": STRICT_DIRECT_CONTACT_REPLY,
                            "provider": "guardrail",
                            "model": f"{model_name}-strict-fallback",
                            "environment": "production",
                            "steps": steps,
                            "latency_ms": int((time.time() - t0) * 1000),
                            "show_contact": True,
                            **_extract_token_usage(res, llm_msgs, reply_text),
                        }
                    steps.append({"step": "LLM Synthesis (Hugging Face)", "detail": f"Generated grounded reply via {model_name}."})
                    return {
                        "reply": reply_text,
                        "provider": "huggingface",
                        "model": model_name,
                        "environment": "production",
                        "steps": steps,
                        "latency_ms": int((time.time() - t0) * 1000),
                        **_extract_token_usage(res, llm_msgs, reply_text),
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
        **_extract_token_usage(None, last_user_msg, fallback_reply),
    }


RESUME_SCHEMA_FIELDS = (
    "full_name",
    "professional_title",
    "email",
    "phone",
    "location",
    "years_experience",
    "primary_skills",
    "services_offered",
    "summary",
    "projects_summary",
    "experience_summary",
)

_RESUME_SECTION_PATTERNS = {
    "summary": re.compile(r"^(?:professional\s+)?(?:summary|profile|objective|about\s+me|career\s+objective)\b[:\-]?\s*$", re.I),
    "skills": re.compile(r"^(?:technical\s+|core\s+|key\s+|primary\s+)?(?:skills|competencies|technologies|tech\s+stack)\b[:\-]?\s*$", re.I),
    "services": re.compile(r"^(?:services(?:\s+offered)?|areas\s+of\s+expertise|specializations|core\s+competencies)\b[:\-]?\s*$", re.I),
    "experience": re.compile(r"^(?:work\s+|professional\s+)?(?:experience|employment(?:\s+history)?|career\s+history)\b[:\-]?\s*$", re.I),
    "projects": re.compile(r"^(?:key\s+|featured\s+)?projects\b[:\-]?\s*$", re.I),
    "education": re.compile(r"^(?:education|academic(?:\s+background)?|qualifications)\b[:\-]?\s*$", re.I),
    "personal": re.compile(r"^(?:personal\s+profile|personal\s+details|hobbies|interests|languages|declaration)\b[:\-]?\s*$", re.I),
}

_COMMON_SKILL_TERMS = (
    "Python", "JavaScript", "TypeScript", "Java", "C#", "C++", "PHP", "Go", "Ruby", "Rust",
    "React", "Angular", "Vue", "Next.js", "Node.js", "Django", "Flask", "FastAPI", "Laravel",
    ".NET", ".NET Core", "Spring Boot", "HTML", "CSS", "Tailwind", "Bootstrap",
    "PostgreSQL", "MySQL", "MariaDB", "MongoDB", "SQL Server", "SQLite", "Redis", "Oracle", "SQL",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Git", "CI/CD", "Linux", "REST API", "GraphQL",
    "LangChain", "LangGraph", "RAG", "LLM", "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
    "Pandas", "NumPy", "Selenium", "Playwright", "UiPath", "Tableau", "Power BI", "Excel",
    "MS-Office", "MS Office", "Tally.ERP9", "Tally Prime", "Tally", "Networking",
    "General Ledger", "Bank Reconciliation", "MIS Report", "MIS", "Internal Control",
    "Audit", "Book of Accounts", "NPA", "Loan Repayment", "Fund Management", "Financial Statements",
)

_TITLE_KEYWORDS_RE = re.compile(
    r"\b(?:(?:senior|sr\.?|junior|jr\.?|assistant|asst\.?|deputy|associate|chief|lead|principal|staff)\s+)?"
    r"(?:(?:software|full[- ]?stack|backend|back[- ]?end|frontend|front[- ]?end|web|mobile|ai|ml|data|"
    r"python|php|java|react|angular|node|laravel|\.net|c#|cloud|devops|qa|test|automation|product|project|systems?|network|security|ui/ux)\s+)?"
    r"(?:engineer|developer|architect|scientist|analyst|manager|lead|consultant|designer|specialist|intern|"
    r"executive|accounts\s+executive|accountant|auditor|officer|coordinator|controller|administrator)\b"
    r"|\b(?:tech\s+lead|cto|cio|scrum\s+master|programmer|sde|devops\s+engineer)\b",
    re.I,
)


def extract_text_from_uploaded_file(filename: str, raw_bytes: bytes) -> str:
    """Extract readable plain text from uploaded .txt, .md, .docx, or .pdf bytes."""
    import io
    import zipfile
    import zlib
    import xml.etree.ElementTree as ET

    ext = os.path.splitext((filename or "").lower())[1]
    if ext == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            paragraphs = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    texts = [t.text for t in p.iter() if t.tag.endswith("}t") and t.text]
                    line = "".join(texts).strip()
                    if line:
                        paragraphs.append(line)
            return "\n".join(paragraphs).strip()
        except Exception:
            return ""

    if ext == ".pdf":
        chunks: List[str] = []
        stream_matches = re.findall(rb"stream[\r\n]+(.*?)[\r\n]+endstream", raw_bytes, flags=re.S)
        for stream_data in stream_matches:
            decoded = None
            try:
                decoded = zlib.decompress(stream_data)
            except Exception:
                decoded = stream_data
            text_ops = re.findall(rb"\(([^()]{1,400})\)\s*Tj|\[(.*?)\]\s*TJ", decoded, flags=re.S)
            for single, arr in text_ops:
                raw_part = single if single else b" ".join(re.findall(rb"\(([^()]{1,400})\)", arr))
                txt = raw_part.decode("latin-1", errors="ignore")
                txt = txt.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
                txt = re.sub(r"\s+", " ", txt).strip()
                if txt and re.search(r"[A-Za-z0-9]", txt):
                    chunks.append(txt)
        joined = "\n".join(chunks).strip()
        if len(joined) >= 25:
            return joined
        # Fallback: printable ASCII runs if PDF uses non-standard encoding
        ascii_runs = re.findall(rb"[A-Za-z0-9@.,:+/\-\(\) ]{6,}", raw_bytes)
        filtered = [
            r.decode("ascii", errors="ignore").strip()
            for r in ascii_runs
            if not re.match(rb"^(?:obj|endobj|stream|endstream|xref|trailer|PDF-|Filter|FlateDecode)", r.strip())
        ]
        return "\n".join(filtered[:200]).strip()

    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            if ext == ".rtf":
                text = re.sub(r"\\[a-zA-Z]+\d*\s?|[{}]", " ", text)
                text = re.sub(r"\s+", " ", text)
            return text.strip()
        except Exception:
            continue
    return ""


def _coerce_field_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return ", ".join(str(x).strip() for x in val if str(x).strip())
    if isinstance(val, dict):
        return "; ".join(f"{k}: {v}" for k, v in val.items() if v)
    return str(val).strip()


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    cleaned = (raw_text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        obj = json.loads(cleaned[start:end + 1])
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _count_resume_signals(text: str, parsed: Dict[str, str]) -> int:
    signals = 0
    low = (text or "").lower()
    if parsed.get("email") or re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text or ""):
        signals += 1
    if parsed.get("phone") or re.search(r"(?:\+?\d[\d\s\-\(\)]{7,16}\d)", text or ""):
        signals += 1
    heading_hits = sum(
        1 for kw in ("experience", "education", "skills", "projects", "summary", "objective", "qualification", "certification")
        if re.search(rf"\b{kw}\b", low)
    )
    if heading_hits >= 2:
        signals += 2
    elif heading_hits == 1:
        signals += 1
    if parsed.get("primary_skills") or sum(1 for s in _COMMON_SKILL_TERMS if re.search(rf"\b{re.escape(s.lower())}\b", low)) >= 2:
        signals += 1
    if parsed.get("professional_title") or _TITLE_KEYWORDS_RE.search(text or ""):
        signals += 1
    if re.search(r"\b(?:b\.?tech|b\.?e\.?|b\.?sc|b\.?c\.?a|m\.?c\.?a|m\.?tech|m\.?b\.?a|bachelor|master|university|college)\b", low):
        signals += 1
    return signals


def validate_and_normalize_resume_json(
    raw_parsed: Dict[str, Any],
    raw_text: str = "",
    _skip_deterministic: bool = False,
) -> Dict[str, Any]:
    """Normalize extracted resume JSON and validate whether it represents a real resume."""
    normalized: Dict[str, Any] = {}
    for field in RESUME_SCHEMA_FIELDS:
        normalized[field] = _coerce_field_str(raw_parsed.get(field))

    # Avoid placeholder strings produced by small LLMs
    for field in RESUME_SCHEMA_FIELDS:
        if normalized[field].lower() in ("none", "n/a", "na", "null", "unknown", "not found", "not provided", "missing"):
            normalized[field] = ""

    # Backfill ALL missing fields deterministically from raw_text when small LLMs return partial JSON
    if raw_text and not _skip_deterministic:
        det_parsed = _deterministic_resume_parse(raw_text)
        for field in RESUME_SCHEMA_FIELDS:
            if not normalized[field] and det_parsed.get(field):
                normalized[field] = det_parsed[field]

    populated_count = sum(1 for f in RESUME_SCHEMA_FIELDS if normalized[f])
    signal_count = _count_resume_signals(raw_text, normalized) if raw_text else populated_count

    explicit_valid = raw_parsed.get("is_valid_resume")
    if explicit_valid is False and signal_count < 3:
        is_valid = False
    elif raw_text and len(raw_text.strip()) < 30:
        is_valid = False
    elif populated_count == 0:
        is_valid = False
    elif raw_text and signal_count < 2 and populated_count < 3:
        is_valid = False
    else:
        is_valid = True

    reason = _coerce_field_str(raw_parsed.get("validation_reason"))
    if not is_valid and not reason:
        reason = "This is not a valid resume. No valid candidate details, skills, or resume structure were found."

    normalized["is_valid_resume"] = is_valid
    normalized["validation_reason"] = reason
    return normalized


def _preprocess_resume_text_for_sections(resume_text: str) -> str:
    """Insert line breaks before capitalized resume headings/bullets if PDF/OCR merged lines."""
    txt = (resume_text or "").replace("\uf0b7", "\n• ").replace("", "\n• ").replace("•", "\n• ")
    # Note: NO re.I here so mid-sentence lowercase words like "...decision-making skills and..." do not split
    heading_split_re = re.compile(
        r"(?<!\n)\s+(?=(?:Career\s+Objective|Professional\s+Summary|Summary|Work\s+Experience|Professional\s+Experience|"
        r"Education|Academic\s+Background|Technical\s+Skills|Core\s+Competencies|Skills|"
        r"Services\s+Offered|Projects|Personal\s+Profile|Hobbies)\b\s*(?:[:\-]|\n|$|\s*•|\s+[A-Z•]))"
    )
    txt = heading_split_re.sub("\n", txt)
    txt = re.sub(r"[ \t]+(?=\b[1-5]\.\s+(?:Since|From|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|\d{4}))", "\n", txt)
    return txt


def _deterministic_resume_parse(resume_text: str) -> Dict[str, Any]:
    """Extract structured resume fields from raw text using section & pattern matching."""
    import datetime as _dt

    raw_clean = (resume_text or "").strip()
    text = _preprocess_resume_text_for_sections(raw_clean)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    email_match = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", raw_clean)
    email = email_match.group(0) if email_match else ""

    phone = ""
    for m in re.finditer(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4,5}", raw_clean):
        digits = re.sub(r"\D", "", m.group(0))
        if 8 <= len(digits) <= 15:
            phone = m.group(0).strip()
            break

    # Section bucketing first so we can derive experience/title/skills cleanly
    sections: Dict[str, List[str]] = {k: [] for k in _RESUME_SECTION_PATTERNS}
    current_sec: Optional[str] = None
    for ln in lines:
        matched_sec = None
        clean_heading = re.sub(r"[\*#_=]+", "", ln).strip()
        for sec_name, pat in _RESUME_SECTION_PATTERNS.items():
            if pat.match(clean_heading):
                matched_sec = sec_name
                break
        if matched_sec:
            current_sec = matched_sec
            continue
        inline_hit = False
        for sec_name in ("skills", "services", "summary", "experience", "projects", "education", "personal"):
            m_inline = re.match(rf"^(?:technical\s+|primary\s+|work\s+|professional\s+|career\s+)?(?:{sec_name}|objective)\s*[:\-]?\s+(.+)$", clean_heading, re.I)
            if m_inline and sec_name in ("skills", "services", "experience", "projects", "education"):
                sections[sec_name].append(m_inline.group(1).strip())
                current_sec = sec_name
                inline_hit = True
                break
        if not inline_hit and current_sec:
            sections[current_sec].append(ln)

    # Full name extraction: strip inline Email/Phone labels from header lines
    full_name = ""
    name_label = re.search(r"^(?:Name|Full\s*Name|Candidate)\s*[:\-]\s*(.+)$", raw_clean, re.I | re.M)
    if name_label:
        full_name = name_label.group(1).strip()
    else:
        for ln in lines[:8]:
            stripped_contacts = re.split(r"\b(?:E-?mail|Email|Phone|Mob|Mobile|Tel|Contact)\s*[:\-]", ln, maxsplit=1, flags=re.I)[0]
            clean = re.sub(r"^[\W_]+|[\W_]+$", "", stripped_contacts).strip()
            if not clean or "@" in clean or re.search(r"\d{3,}", clean):
                continue
            if any(pat.match(clean) for pat in _RESUME_SECTION_PATTERNS.values()):
                continue
            words = clean.split()
            if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
                if not _TITLE_KEYWORDS_RE.search(clean):
                    full_name = clean.title() if clean.isupper() else clean
                    break
        if not full_name and lines:
            sig_match = re.search(r"\(([A-Z][A-Za-z ]{3,40})\)\s*$", raw_clean)
            if sig_match:
                cand_sig = sig_match.group(1).strip()
                if 2 <= len(cand_sig.split()) <= 4:
                    full_name = cand_sig.title() if cand_sig.isupper() else cand_sig

    # Location extraction
    location = ""
    loc_match = re.search(r"(?:Location|Address|City|Based\s+in)\s*[:\-]\s*([^\n|•]{3,90})", raw_clean, re.I)
    if loc_match:
        location = loc_match.group(1).strip()
    else:
        pin_match = re.search(
            r"(?:Plot\.?\s*No\.?\s*[:\-]?\s*[^,\n]+,\s*)?([A-Za-z][A-Za-z\s]{2,40},?\s*[A-Za-z]+-\d{6}(?:\s*\([A-Za-z.]+\))?)",
            raw_clean,
            re.I,
        )
        if pin_match:
            location = re.sub(r"\bPhone\s*:.*$", "", pin_match.group(0), flags=re.I).strip(" ,")
        else:
            city_match = re.search(
                r"\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?,\s*(?:India|USA|UK|Canada|Australia|Germany|Singapore|Rajasthan|Maharashtra|Karnataka|Delhi|Gujarat|Tamil Nadu|Telangana))\b",
                raw_clean,
            )
            if city_match:
                location = city_match.group(1).strip()
            else:
                city_kw = re.search(
                    r"\b(Jaipur|Kishangarh|Ajmer|Udaipur|Jodhpur|Kota|Delhi|New Delhi|Noida|Gurgaon|Gurugram|Mumbai|Pune|Bengaluru|Bangalore|Hyderabad|Chennai|Ahmedabad|Kolkata)\b",
                    raw_clean,
                )
                if city_kw:
                    location = city_kw.group(1)

    # Years of experience: explicit "X+ years" OR compute from Work Experience start years
    exp_match = re.search(r"\b(\d{1,2}\+?\s*(?:years?|yrs?)(?:\s+of\s+experience)?)\b", raw_clean, re.I)
    years_experience = exp_match.group(1).strip() if exp_match else ""
    if not years_experience and sections["experience"]:
        exp_blob = "\n".join(sections["experience"])
        exp_years = [int(y) for y in re.findall(r"\b(19\d{2}|20[0-2]\d)\b", exp_blob)]
        if exp_years:
            cur_yr = _dt.date.today().year
            min_yr = min(exp_years)
            if 1990 <= min_yr <= cur_yr:
                diff = cur_yr - min_yr
                years_experience = f"{diff}+ Years" if diff >= 1 else "1 Year"

    # Professional title from explicit header, top lines, or first experience role line
    professional_title = ""
    title_label = re.search(r"^(?:Title|Role|Designation|Position|Headline)\s*[:\-]\s*(.+)$", raw_clean, re.I | re.M)
    if title_label:
        professional_title = title_label.group(1).strip()
    else:
        for ln in lines[:10]:
            if full_name and full_name.lower() in ln.lower() and len(ln) < 60:
                continue
            if _TITLE_KEYWORDS_RE.search(ln) and len(ln) <= 110 and not re.search(r"@|phone|objective|seeking", ln, re.I):
                professional_title = re.sub(r"^[\-\•\*]+\s*", "", ln).strip()
                break
        if not professional_title and sections["experience"]:
            for exp_ln in sections["experience"][:5]:
                m_role = re.search(
                    r"(?:to\s+(?:Today|Present|Current|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+\d{4})|20\d{2})\s*,?\s*([^,\n]{3,55},\s*[^,\n]{3,65})",
                    exp_ln,
                    re.I,
                )
                if m_role:
                    cleaned_role = re.sub(r"^(?:to\s+(?:Today|Present|Current)\s*[,:\-]*\s*)", "", m_role.group(1), flags=re.I)
                    professional_title = cleaned_role.strip(" .,-")
                    break
            if not professional_title:
                for exp_ln in sections["experience"][:5]:
                    m_kw = _TITLE_KEYWORDS_RE.search(exp_ln)
                    if m_kw:
                        professional_title = m_kw.group(0).strip().title()
                        break

    # Skills extraction: combine skills section + recognized domain keywords (skip long narrative prose)
    found_skills = []
    if sections["skills"]:
        raw_skill_str = ", ".join(sections["skills"][:10])
        for part in re.split(r"[,|•;/\n]+", raw_skill_str):
            s = re.sub(r"\s+", " ", part.strip(" -*\t")).strip()
            if 2 <= len(s) <= 32 and len(s.split()) <= 4 and not re.search(r"\b(?:would|also|provide|with|the|and|for|to|of|in)\b", s, re.I):
                if s.lower() not in {x.lower() for x in found_skills}:
                    found_skills.append(s)
    for term in _COMMON_SKILL_TERMS:
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", raw_clean, re.I):
            if term.lower() not in {x.lower() for x in found_skills}:
                found_skills.append(term)
    primary_skills = ", ".join(found_skills[:25])

    services_offered = ", ".join(sections["services"][:5])
    if not services_offered and (sections["experience"] or found_skills):
        derived_services = []
        exp_text_low = " ".join(sections["experience"]).lower()
        service_map = [
            ("internal control", "Internal Control & Audit"),
            ("audit", "Audit & Compliance Reporting"),
            ("loan", "Loan Documentation & NPA Review"),
            ("general ledger", "General Ledger & Pool Reconciliation"),
            ("reconciliation", "Bank & Account Reconciliation"),
            ("mis report", "Monthly MIS & Fund Management"),
            ("statutory", "Statutory Bookkeeping & Accounting"),
            ("software", "Full-Stack Software Development"),
            ("api", "API Architecture & Integration"),
            ("automation", "Workflow & Process Automation"),
        ]
        for kw, lbl in service_map:
            if kw in exp_text_low or kw in primary_skills.lower():
                if lbl not in derived_services:
                    derived_services.append(lbl)
        if not derived_services and found_skills:
            derived_services = found_skills[:5]
        services_offered = ", ".join(derived_services[:6])

    summary_parts = []
    if sections["summary"]:
        summary_parts.append(" ".join(sections["summary"][:5]))
    if sections["education"]:
        summary_parts.append("Education: " + "; ".join(sections["education"][:3]).replace("•", "").strip())
    summary = " | ".join(p.strip() for p in summary_parts if p.strip())[:900]

    experience_items = [ln.lstrip("• ").strip() for ln in sections["experience"] if ln.lstrip("• ").strip() and ln.lstrip("• ").strip() != "(Headquarter)"]
    experience_summary = "; ".join(experience_items[:10])[:1100]

    projects_summary = "; ".join(sections["projects"][:6])[:800]
    if not projects_summary and len(experience_items) >= 2:
        key_deliverables = [
            it for it in experience_items
            if len(it) > 25 and not re.match(r"^\d+\.\s+(?:Since|From)\b", it, re.I)
        ]
        if key_deliverables:
            projects_summary = "; ".join(key_deliverables[:5])[:800]

    candidate = {
        "full_name": full_name,
        "professional_title": professional_title,
        "email": email,
        "phone": phone,
        "location": location,
        "years_experience": years_experience,
        "primary_skills": primary_skills,
        "services_offered": services_offered,
        "summary": summary,
        "projects_summary": projects_summary,
        "experience_summary": experience_summary,
    }
    return validate_and_normalize_resume_json(candidate, raw_text=raw_clean, _skip_deterministic=True)


def parse_resume_text_with_ai(
    resume_text: str,
    system_prompt: str = "",
    temperature: float = 0.05,
    max_tokens: int = 900,
) -> Dict[str, Any]:
    """Parse resume text into validated JSON via Ollama/HF LLM if available, else deterministic parser."""
    text = (resume_text or "").strip()
    if len(text) < 25:
        return {
            "parsed": validate_and_normalize_resume_json({"is_valid_resume": False}, raw_text=text),
            "engine": "rohit-ai-agent",
        }

    prompt_sys = (system_prompt or "").strip() or (
        "Extract candidate resume details into ONE valid JSON object with keys: "
        "is_valid_resume, validation_reason, full_name, professional_title, email, phone, location, "
        "years_experience, primary_skills, services_offered, summary, projects_summary, experience_summary. "
        "Return ONLY JSON. Set is_valid_resume to false if not a resume."
    )
    user_msg = f"Resume document text:\n\n{text[:7000]}"

    # 1. Try local Ollama when enabled
    if _is_local_ollama_mode():
        ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        env_model = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip() or "llama3.2:3b"
        try:
            payload: Dict[str, Any] = {
                "model": env_model,
                "messages": [
                    {"role": "system", "content": prompt_sys},
                    {"role": "user", "content": user_msg},
                ],
                "stream": False,
                "options": {"temperature": float(temperature), "num_predict": int(max_tokens)},
            }
            if "gemma4" in env_model.lower():
                payload["think"] = False
            res = _http_post_json(f"{ollama_base}/api/chat", payload, timeout=22)
            raw_content = (res.get("message", {}) or {}).get("content", "")
            obj = _extract_json_object(raw_content)
            if obj is not None:
                return {
                    "parsed": validate_and_normalize_resume_json(obj, raw_text=text),
                    "engine": f"rohit-ai-agent (ollama:{env_model})",
                    **_extract_token_usage(res, payload.get("messages"), raw_content),
                }
        except Exception:
            pass

    # 2. Try Hugging Face Router if configured
    hf_token = os.getenv("HF_TOKEN", "").strip()
    if hf_token:
        hf_model = os.getenv("HF_MODEL", "meta-llama/Llama-3.2-3B-Instruct").strip() or "meta-llama/Llama-3.2-3B-Instruct"
        try:
            hf_msgs = [
                {"role": "system", "content": prompt_sys},
                {"role": "user", "content": user_msg},
            ]
            res = _http_post_json(
                "https://router.huggingface.co/v1/chat/completions",
                {
                    "model": hf_model,
                    "messages": hf_msgs,
                    "max_tokens": int(max_tokens),
                    "temperature": float(temperature),
                },
                headers={"Authorization": f"Bearer {hf_token}"},
                timeout=18,
            )
            choices = res.get("choices") or []
            raw_content = (choices[0].get("message") or {}).get("content", "") if choices else ""
            obj = _extract_json_object(raw_content)
            if obj is not None:
                return {
                    "parsed": validate_and_normalize_resume_json(obj, raw_text=text),
                    "engine": f"rohit-ai-agent (hf:{hf_model})",
                    **_extract_token_usage(res, hf_msgs, raw_content),
                }
        except Exception:
            pass

    # 3. Deterministic Rohit AI Agent parser fallback
    parsed_fallback = _deterministic_resume_parse(text)
    return {
        "parsed": parsed_fallback,
        "engine": "rohit-ai-agent",
        **_extract_token_usage(None, user_msg, json.dumps(parsed_fallback, ensure_ascii=False)),
    }
