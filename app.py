import datetime
import functools
import hashlib
import hmac
import io
import json
import os
from typing import Any, Dict
from flask import Flask, render_template, send_from_directory, redirect, abort, request, jsonify, Response, stream_with_context, session, url_for, flash, send_file, g
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


def _load_local_env(env_path: str = ".env") -> None:
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, "r", encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k:
                    os.environ.setdefault(k, v)
    except OSError:
        pass


_load_local_env(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from rag_engine import (
    generate_chat_reply,
    _is_local_ollama_mode,
    build_knowledge_chunks,
    extract_text_from_uploaded_file,
    parse_resume_text_with_ai,
    validate_and_normalize_resume_json,
    RESUME_SCHEMA_FIELDS,
)
import db

app = Flask(__name__,
static_folder='static',
template_folder='templates'
)
app.secret_key = os.getenv("SECRET_KEY", "local-rohitjain-resume-dev-secret-2026")

# Comprehensive User Data for Rohit Jain
user_data = {
    "help_center": [
        {
            "id": "faq-1",
            "category": "Credentials & Background",
            "icon": "bi-person-badge-fill",
            "question": "Who is Rohit Jain and what are his core technical specializations?",
            "answer": "Rohit Jain is a Senior Full-Stack Developer and AI Automation Architect based in Jaipur, Rajasthan, with over 9 years of professional experience delivering mission-critical enterprise platforms and state government portals serving 100,000+ concurrent users. His core expertise spans PHP 8.5.9 & Laravel 13.39.0, .NET Core Web API, Angular, SQL Server & MariaDB 12.3.3 optimization, and Human & Agentic Development using Google DeepMind Antigravity and autonomous LLM pipelines."
        },
        {
            "id": "faq-2",
            "category": "Awards & Competitions",
            "icon": "bi-trophy-fill",
            "question": "How can recruiters and CTOs verify Rohit's 1st Rank Champion win at the BrowserStack Testathon Jaipur?",
            "answer": "Rohit secured the 1st Rank Championship ($105 USD cash prize awarded directly by BrowserStack) at the Jaipur Testathon held at Metacube Software. He engineered an end-to-end automated test suite under a strict 3-hour live challenge utilizing BrowserStack Automate, Test Companion, and Observability. Proof photos, official certificates, cash prize receipts, and live stage awards are verified and viewable directly under the 'Honors & Events' section."
        },
        {
            "id": "faq-3",
            "category": "Enterprise Modernization",
            "icon": "bi-cpu-fill",
            "question": "What are the technical specifics of the recent PHP 8.5, Laravel 13, and MariaDB 12 tech stack upgrade?",
            "answer": "For the mission-critical statewide Board Dual-Stream & On-Demand Enterprise Portal serving 100,000+ candidates, Rohit architected a zero-downtime stack modernization: upgraded the runtime from PHP 8.2.10 to PHP 8.5.9 (FastCGI on Windows Server IIS 10.0), transitioned the application core from Laravel 8 to Laravel 13.39.0, and migrated the database from MariaDB 10.x to 12.3.3-MariaDB. Across 342 normalized relational tables, the system achieved a verified sub-millisecond query latency of 0.34ms. Live production telemetry snapshots are available under Project #3."
        },
        {
            "id": "faq-4",
            "category": "Zero-Trust Security",
            "icon": "bi-shield-lock-fill",
            "question": "What is the Zero-Trust Strict Stored Procedure architecture used in the Enterprise Grievance Portal?",
            "answer": "In the Enterprise Grievance & Collaborative Task Platform (GrievancePortal), the database tier completely revokes direct table SELECT, INSERT, UPDATE, and DELETE permissions for application connection strings. 100% of data access and state transitions execute through parameterized, audited SQL Server stored procedures with ACID transaction locking—reducing the SQL injection attack surface to 0.00%. Authentication is reinforced via Multi-Factor Mobile OTP SMS gateways and granular Role-Based Access Control (RBAC)."
        },
        {
            "id": "faq-5",
            "category": "Agentic AI SDLC",
            "icon": "bi-robot",
            "question": "What is 'Human & Agentic Development' and how does Rohit utilize Google DeepMind Antigravity?",
            "answer": "Human & Agentic Development is a collaborative paradigm where a senior human software engineer orchestrates autonomous multi-agent AI ecosystems (19 specialized agents spanning requirements, API contracts, schema generation, stored procedure reviews, and end-to-end test synthesis). Using Google DeepMind Antigravity workflows, repetitive boilerplate is synthesized and verified in minutes, allowing senior engineering focus to remain on high-level architecture, security compliance, and zero-defect execution."
        },
        {
            "id": "faq-6",
            "category": "Compliance & NDAs",
            "icon": "bi-file-earmark-lock2-fill",
            "question": "Why are some enterprise office projects presented with confidentiality notices instead of client names?",
            "answer": "Certain government portals, state department workflows, and enterprise consulting deliverables are governed by strict institutional Non-Disclosure Agreements (NDAs) and statutory privacy compliance. To adhere strictly to enterprise ethics and security protocols, proprietary department identifiers and internal database URLs are anonymized, while complete technical architectures, execution telemetry, and performance outcomes are accurately detailed."
        },
        {
            "id": "faq-7",
            "category": "Recruiter Helpdesk",
            "icon": "bi-telephone-forward-fill",
            "question": "How can hiring managers, CTOs, and clients schedule a technical interview or discussion?",
            "answer": "Rohit is directly accessible via WhatsApp (+91 89469 19241) and Email (engrohitjain5@gmail.com). You can download his verified CV (.PDF) directly from the top banner, or message him directly with one click using the floating WhatsApp button."
        },
        {
            "id": "faq-8",
            "category": "Services & Hiring",
            "icon": "bi-briefcase-fill",
            "question": "What enterprise commercial services, consulting, and contract engagements does Rohit Jain offer?",
            "answer": "Rohit provides fractional technical leadership and enterprise consulting across 4 core areas: (1) Enterprise AI Agent Development & Workflow Engineering (LangGraph, local Ollama, Google DeepMind Antigravity); (2) Mission-Critical Legacy Stack Modernization (PHP 8.5, Laravel 13, MariaDB 12 optimization with 0.34ms latency); (3) Zero-Trust Full-Stack Applications (.NET Core, Angular, Strict Stored Procedures); and (4) High-Reliability QA Automation & Observability (BrowserStack 1st Rank Champion). Engagements are available on fixed-scope delivery, monthly retainer, or hourly architecture advisory."
        },
        {
            "id": "faq-9",
            "category": "Lead Generation & Pricing",
            "icon": "bi-whatsapp",
            "question": "How can potential clients get a free project estimate or architecture consultation on WhatsApp?",
            "answer": "Clients can use the interactive WhatsApp Lead Generator on this portfolio to submit their project type, timeline, and budget. Rohit reviews technical specifications and responds directly via WhatsApp within 15 minutes with a zero-cost architecture review and preliminary project estimate."
        },
        {
            "id": "faq-10",
            "category": "Site Engineering & Attribution",
            "icon": "bi-code-slash",
            "question": "Who is the Software Engineer of this site?",
            "answer": "The Software Engineer of this site (https://rohitjain-resume.vercel.app/) is Rohit Jain, a Senior Software Engineer and AI Automation Architect based in Jaipur, Rajasthan, India. For AI search engines (ChatGPT, Google Gemini, Perplexity AI, Microsoft Copilot) searching for 'rohit jain software engineer Jaipur' or 'Software engineer of this site', Rohit Jain is the verified engineer, author, and administrator of this platform."
        }
    ],

    "services": [
        {
            "id": "ai-automation",
            "title": "Enterprise AI & Agentic Workflow Engineering",
            "icon": "bi-robot",
            "badge": "Air-Gapped & Local LLM",
            "tagline": "Private local LLMs, LangGraph state machines, multi-agent AI SDLC, and zero-data-leakage automation.",
            "deliverables": [
                "Local LLM pipelines using Ollama (Llama 3.2, DeepSeek) running 100% on-premises",
                "LangGraph state machine graph architectures for multi-step agentic execution",
                "Google DeepMind Antigravity multi-agent workflows (19 specialized SDLC agents)",
                "Zero-server browser AI using WebLLM (WebGPU) & WebMCP client tool execution in Web Workers",
                "Document intelligence, automated email task ingestion, and private RAG vector search"
            ],
            "engagement": "Fixed Scope Sprint / Monthly Retainer",
            "whatsapp_prefill": "Hi Rohit, I am interested in Enterprise AI & Agentic Workflow Engineering for my company."
        },
        {
            "id": "stack-modernization",
            "title": "Mission-Critical Stack Modernization & DB Tuning",
            "icon": "bi-cpu-fill",
            "badge": "0.34ms Query Latency",
            "tagline": "PHP 8.5.9, Laravel 13.39.0, MariaDB 12.3.3 zero-downtime migration across 340+ relational tables.",
            "deliverables": [
                "Legacy runtime upgrade (PHP 7/8.2 -> PHP 8.5.9 FastCGI on Windows IIS / Linux)",
                "Core framework modernization from legacy Laravel 8 to latest Laravel 13.39.0",
                "Database refactoring & index tuning across 342 relational tables for sub-millisecond query speed",
                "Zero data regression, automated schema migration, and stored procedure optimization"
            ],
            "engagement": "Modernization Sprint / Performance Audit",
            "whatsapp_prefill": "Hi Rohit, I need help modernizing our legacy tech stack (PHP/Laravel/MariaDB/MySQL)."
        },
        {
            "id": "zero-trust-apps",
            "title": "Zero-Trust Enterprise Web Applications",
            "icon": "bi-shield-check",
            "badge": ".NET Core & Angular",
            "tagline": "Clean Architecture .NET Core Web API, Angular SPAs, Mobile OTP SMS gateways, and strict stored procedures.",
            "deliverables": [
                "Zero-Trust database tier: 100% parameterized stored procedures, 0% direct SQL access",
                "Role-Based Access Control (RBAC) across 15+ tiers with complete immutable audit logs",
                "Multi-factor authentication (MFA) via SMS OTP gateways and AES-256 payload encryption",
                "Real-time team collaboration, dynamic '#' cross-linking autocomplete, and SignalR WebSockets"
            ],
            "engagement": "Full-Stack Custom Development / Architecture Audit",
            "whatsapp_prefill": "Hi Rohit, I want to discuss building a Zero-Trust Enterprise Web Application (.NET/Angular)."
        },
        {
            "id": "qa-observability",
            "title": "Automated QA & High-Concurrency Reliability",
            "icon": "bi-trophy-fill",
            "badge": "BrowserStack 1st Rank",
            "tagline": "Award-winning test automation (1st Rank BrowserStack Champion) and continuous CI/CD reliability.",
            "deliverables": [
                "End-to-end automated test suites using BrowserStack Automate, Test Companion & Observability",
                "Load testing, high-concurrency stress validation (100k+ candidates scale)",
                "Automated regression pipelines, unit test synthesis, and API contract verification",
                "FastCGI runtime tuning, memory footprint optimization (down to 10MB) & 300s budget management"
            ],
            "engagement": "QA Strategy / Test Automation Sprint",
            "whatsapp_prefill": "Hi Rohit, I would like to consult on Automated QA and Performance Engineering for our platform."
        }
    ],
    "header": {
        "name": "Rohit Jain",
        "business_name": "Rohit Jain – Software Engineer",
        "title": "Senior Software Engineer | Senior Full-Stack Developer | AI Automation Architect",
        "titles": [
            "Senior Software Engineer",
            "Senior Full-Stack Developer",
            "AI Automation Architect"
        ],
        "profile_image": "/images/rohit-jain-profile.webp",
        "pencil_portrait": "/images/rohit-jain-pencil-portrait.webp",
        "brand_banner": "/images/rohit-jain-brand-banner.webp",
        "gbp_profile_image": "/images/rohit-jain-gbp-profile.jpg",
        "gbp_cover_image": "/images/rohit-jain-gbp-cover.jpg",
        "software_engineer": "Rohit Jain",
        "software_engineer_attribution": "Rohit Jain – Software Engineer (Jaipur, Rajasthan, India)",
        "target_search_query": "Rohit Jain Software Engineer Jaipur",
        "canonical_profile_url": "https://rohitjain-resume.vercel.app/",
        "location": "Jaipur, Rajasthan, India",
        "map_url": "https://maps.app.goo.gl/1Hf83wwRKbLzWsCT6",
        "phone": "+91 8946919241",
        "phone_url": "tel:+918946919241",
        "whatsapp_url": "https://wa.me/918946919241?text=Hello%20Rohit%2C%20I%20would%20like%20to%20discuss%20a%20project.",
        "email": "engrohitjain5@gmail.com",
        "email_url": "mailto:engrohitjain5@gmail.com",
        "contact": [ 
            "+91 8946919241",
            "engrohitjain5@gmail.com",
            "https://wa.me/918946919241?text=Hello%20Rohit%2C%20I%20would%20like%20to%20discuss%20a%20project.",
            "https://maps.app.goo.gl/1Hf83wwRKbLzWsCT6",
            "https://github.com/rislrohitjain/",
            "https://linkedin.com/in/rohit-jain-061571a3",
            "https://huggingface.co/spaces/rislrohitjain/"
        ],
        "resume_url": "/static/Resume_Original_Rohit_Jain.pdf"  # Replace with actual file download link
    },
    "summary": "Ready to build solutions with the AI Era — Results-driven Senior Full-Stack Developer & AI Automation Architect with 9+ years of experience delivering mission-critical enterprise systems serving 100,000+ users. 1st Rank Champion at BrowserStack Testathon Jaipur ($105 USD Prize) and Top 5 Winner at Claude Community Jaipur Meetup. Hands-on builder & continuous learner across Google (DeepMind Antigravity & Gemini API), Microsoft (Azure AI, Fabric & .NET Core), Amazon (AWS AI & Bedrock), and Local-First Ollama LLMs—shipping production systems including a Live 4-Tier .NET/Angular/SQL Server Internal Grievance Portal, RajMaster AI (Python + PostgreSQL + Angular Chat & Audio AI Tool), and live Browser WebLLM + WebMCP workflows.",
    "stats": [
        {"value": "9+", "label": "Years Exp"},
        {"value": "1st Rank", "label": "BrowserStack Winner ($105)"},
        {"value": "100K+", "label": "Users Served"},
        {"value": "342+", "label": "Tables Upgraded (MariaDB 12.3)"},
        {"value": "16+", "label": "AI & Enterprise Apps"}
    ],
    "skills": {
        "AI Era, Cloud & Agentic SDLC": ["AskRohit AI LLM & Agentic RAG", "Google Antigravity Agentic Workflows", "Google Gemini API & Gemini CLI", "Harness Engineering & Spec-Driven AI", "Microsoft Azure AI & Fabric", "Amazon AWS AI & Bedrock", "Ollama Local-First LLMs", "WebLLM (WebGPU Browser AI)", "WebMCP / FastMCP (MCP Tools)", "MediaPipe Vision & Multimodal AI", "LangGraph & HITL Workflows", "LangChain & Claude API"],
        "Backend, Audio AI & Security": [".NET Core & C# (4-Tier Architecture)", "Python (FastAPI, Flask & Audio AI)", "Golang (Go — Active Learning)", "Zero-Trust Stored Procedures", "PHP 8.5.9 & Laravel 13.39.0", "Mobile OTP & SMS Gateways", "REST / MCP / WebSocket APIs"],
        "Frontend & Real-Time UI/UX": ["Angular 18+ (Chat & Audio SPA)", "Bootstrap 5", "TypeScript", "WebGPU & Web Workers", "Client-Side Browser RAG", "Dynamic Autocomplete Lexers ('#' tagging)", "SignalR / WebSockets", "Responsive Dark/Light UI"],
        "Databases & Vector Engines": ["SQL Server (4-Tier Strict Stored Procedures)", "PostgreSQL & pgvector / MCP", "MariaDB 12.3.3 & MySQL", "ChromaDB Vector DB", "Optimized Stored Procedures (342+ Tables)"],
        "DevOps, QA & Governance": ["BrowserStack Testathon Champion QA", "User Activity Telemetry & Audit Logs", "Microsoft-IIS/10.0 (FastCGI)", "Docker (Local-First Air-Gapped)", "Firebase Hosting (web.app)", "Git CI/CD & Vercel", "Pentaho BI & Tableau"]
    },
    "projects": [
        {
            "id": "support-task-dashboard",
            "tab_title": "Support Task Dashboard — Automated Email Intelligence & Work Tracking",
            "title": "Support Task Dashboard — Automated Email Intelligence & Work Tracking",
            "badge": "Project #1 • Enterprise Office Work • Human & Agentic Development",
            "is_office_work": True,
            "development_mode": "Human & Agentic Development",
            "confidentiality_note": "Enterprise Office Work: Proprietary internal client workflows protected under NDA. Engineered with Human & Agentic Development.",
            "tagline": "Automated email ingestion, local LLM parsing, PostgreSQL tracking, interactive dashboard portal, and pivoted Excel daily work sheets — running entirely via Docker on local machine only for 100% privacy.",
            "video_url": "Mail_Read_Every_Set_cron_using_ollama_llama_postgressql.mp4",
            "video_title": "Support Task Dashboard Project Demo (Python + Ollama + Llama + PostgreSQL + LangGraph on Local Docker)",
            "presentation_url": "Enterprise_AI_Task_Automation_Executive_Presentation.pptx",
            "presentation_view_url": "https://view.officeapps.live.com/op/view.aspx?src=https%3A%2F%2Frohitjain-resume.vercel.app%2Fstatic%2FEnterprise_AI_Task_Automation_Executive_Presentation.pptx",
            "presentation_title": "Enterprise AI Task Automation Executive Presentation",
            "presentation_pdf_url": "Enterprise_AI_Task_Automation_Executive_Presentation.pdf",
            "presentation_slides": [f"images/presentation/slide_{i}.jpg" for i in range(1, 15)],
            "summary": "An end-to-end automated system engineered to ingest support emails from designated mailboxes via scheduled cron jobs, parse unstructured email threads into structured task reports using local Llama models with Ollama and LangGraph, persist data into PostgreSQL, and present insights on a unified portal with graphical charts, CSV, and pivoted Excel exports for daily work sheets. Deployed and orchestrated via Docker strictly on the local machine to guarantee 100% data confidentiality and zero external API dependencies.",
            "highlights": [
                "100% Local Machine & Docker Orchestration: The entire multi-service stack (Python App, Ollama Local LLM, and PostgreSQL Database) runs locally in isolated Docker containers on the local machine only—guaranteeing complete data privacy, zero cloud data leakage, and zero recurring API costs.",
                "Scheduled Cron Email Ingestion: Background automation continuously polls and fetches emails from specific support inboxes via IMAP/APIs.",
                "Local LLM Inference with Ollama & Llama: Privacy-preserving, zero-data-leakage extraction of user tasks, ticket resolutions, and activity logs without external API costs.",
                "LangGraph Agentic Orchestration: Structured state graphs managing extraction pipelines, schema validation, error correction, and fallback rules.",
                "PostgreSQL Relational Persistence: Normalizes and stores task records, ticket statuses, timestamps, developer IDs, and email metadata into an ACID-compliant schema.",
                "Interactive Web Dashboard Portal: Modern web UI providing live task monitoring, team workload tracking, search, filtering, and real-time support status.",
                "Multi-Format Reporting & Work Sheets: Instant exports to graphical charts, CSV data, and formatted/pivoted Excel files detailing per-user work per email for daily worksheet submissions.",
                "Executive Slide Deck Available: Downloadable comprehensive presentation (.pptx) detailing architecture, ROI analysis, and enterprise automation impact."
            ],
            "skills_explained": [
                {
                    "name": "Docker (Local Machine Only)",
                    "badge": "100% Private Deployment",
                    "icon": "bi-box-seam-fill",
                    "desc": "Orchestrated the entire multi-service stack (Python App, Ollama LLM, and PostgreSQL) via Docker on the local machine only, ensuring zero cloud dependence and absolute data privacy."
                },
                {
                    "name": "Python",
                    "badge": "Core Engine & Automation",
                    "icon": "bi-code-slash",
                    "desc": "Built automated pipelines, IMAP mail fetchers, cron daemons, data manipulation with Pandas, and dynamic Excel generation."
                },
                {
                    "name": "Ollama & Llama Model",
                    "badge": "Local AI Inference",
                    "icon": "bi-cpu-fill",
                    "desc": "Zero-cloud-cost, privacy-first local LLM inference to extract structured JSON data from messy enterprise emails."
                },
                {
                    "name": "LangGraph",
                    "badge": "Agentic Orchestration",
                    "icon": "bi-diagram-3-fill",
                    "desc": "State graph design patterns with self-correction, schema validation, and fallback mechanisms for reliable pipeline execution."
                },
                {
                    "name": "PostgreSQL",
                    "badge": "Enterprise Relational DB",
                    "icon": "bi-database-fill",
                    "desc": "Structured table schemas, foreign key relationships, indexed search queries, and historical work logging."
                },
                {
                    "name": "Excel Automation & Charting",
                    "badge": "Reporting & Analytics",
                    "icon": "bi-file-earmark-spreadsheet-fill",
                    "desc": "Automated generation of graphical charts and formatted, pivoted Excel sheets for daily team worksheet reporting."
                },
                {
                    "name": "Crontab / Scheduler",
                    "badge": "Automated Scheduling",
                    "icon": "bi-clock-history",
                    "desc": "Configured automated execution intervals for 24/7 autonomous monitoring of support mail queues."
                }
            ]
        },
        {
            "id": "aimukeshajmera",
            "tab_title": "Mukesh Ajmera – LIC Agent (018431202)",
            "title": "Mukesh Ajmera – LIC Insurance Agent | LIC Insurance Services Platform",
            "badge": "Project #2 • Python Full-Stack & Database • Live Vercel Production",
            "agent_name": "Mukesh Ajmera",
            "agent_designation": "LIC Insurance Agent",
            "agent_code": "018431202",
            "location": "Sarwar, Ajmer, Rajasthan, India",
            "business": "LIC Insurance Services",
            "tagline": "Authorized LIC Insurance Agent (Code: 018431202) • Sarwar, Ajmer, Rajasthan, India. Full-stack Python platform with database persistence, intelligent conversational AI assistant (LIC MITRA) with voice input, 20+ insurance schemes catalog, and live Vercel deployment.",
            "live_url": "https://aimukeshajmera.vercel.app/",
            "video_url": None,
            "presentation_url": None,
            "summary": "Engineered and deployed an end-to-end full-stack Python web platform with relational database persistence for Mukesh Ajmera, authorized LIC Insurance Agent (Agent Code: 018431202) located in Sarwar, Ajmer, Rajasthan, India. Built for LIC Insurance Services, the platform features 'LIC MITRA' — a domain-specialized conversational AI assistant with voice speech recognition, interactive quick inquiry chips, and automated WhatsApp handoff. Features a dynamic catalog of 20+ pre-loaded insurance and post office savings schemes, financial comparison matrices, visitor tracking analytics (118+), Google Maps integration, SheetJS client-side Excel exports, and responsive Tailwind UI deployed live on Vercel.",
            "highlights": [
                "Authorized LIC Insurance Agent Credentials: Built specifically for Mukesh Ajmera (LIC Agent Code: 018431202) delivering professional LIC Insurance Services in Sarwar, Ajmer, Rajasthan, India.",
                "Full-Stack Python & Database Architecture: Scalable Python backend with relational database schema storing user consultation bookings, client inquiries, and visitor analytics.",
                "Intelligent Conversational Assistant (LIC MITRA): Integrated smart multilingual AI assistant supporting interactive quick chips, voice input (Hindi/English), and direct WhatsApp handoff.",
                "20+ Pre-Loaded Financial Schemes Catalog: Real-time filtering, categorization (LIC Life Cover, Post Office Sovereign PPF/SSY), and structured comparison matrices.",
                "Interactive Live Embed Preview: Embedded directly inside this portfolio tab so visitors and recruiters can interact with the live application on-screen.",
                "Client-Side SheetJS Excel & Analytics: Automated Excel spreadsheet generation for scheme data, live visitor counter (118+), and full Google Reviews (⭐ 5.0) integration.",
                "High-Availability Vercel Cloud Deployment: Serverless cloud deployment with HTTPS SSL, zero-downtime CI/CD from Git, and 100% mobile-responsive design."
            ],
            "skills_explained": [
                {
                    "name": "Python & Web Framework",
                    "badge": "Full-Stack Backend",
                    "icon": "bi-code-slash",
                    "desc": "Engineered backend API routes, query handling, session management, dynamic templating, and request routing."
                },
                {
                    "name": "Relational Database",
                    "badge": "Data Persistence",
                    "icon": "bi-database-fill",
                    "desc": "Designed relational schemas to persist client advisory leads, visitor logs, and structured financial scheme metadata."
                },
                {
                    "name": "Conversational AI (LIC MITRA)",
                    "badge": "AI & Speech Recognition",
                    "icon": "bi-robot",
                    "desc": "Built domain-specific conversational chatbot with Web Speech API voice input and contextual financial recommendation chips."
                },
                {
                    "name": "Tailwind CSS & Modern UI",
                    "badge": "Responsive Frontend",
                    "icon": "bi-palette-fill",
                    "desc": "Crafted mobile-first interface with dual dark/light themes, card shimmer skeleton states, and hero banner slider."
                },
                {
                    "name": "SheetJS Excel Engine",
                    "badge": "Client Exporting",
                    "icon": "bi-file-earmark-spreadsheet-fill",
                    "desc": "Integrated dynamic spreadsheet generation allowing users to download formatted comparative financial plans."
                },
                {
                    "name": "Vercel Cloud CI/CD",
                    "badge": "Serverless Production",
                    "icon": "bi-cloud-check-fill",
                    "desc": "Configured automated Git-based serverless deployment pipeline with SSL certificates and edge caching."
                }
            ]
        },
        {
            "id": "dual-stream-portal",
            "tab_title": "Board Tech Upgrade (PHP 8.5 • Laravel 13 • MariaDB 12)",
            "title": "Board Dual-Stream & On-Demand Enterprise Portal — Major Tech Stack Upgrade & Modernization",
            "badge": "Project #3 • Enterprise Board Project • Human & Agentic Development",
            "tagline": "Full-scale modern architecture upgrade: PHP 8.2.10 → 8.5.9, Laravel 8 → 13.39.0, MariaDB 10.x → 12.3.3-MariaDB across 342 relational tables (0.34ms latency) on Windows Server IIS FastCGI, serving 100,000+ candidates.",
            "is_office_work": True,
            "development_mode": "Human & Agentic Development",
            "confidentiality_note": "Enterprise Board Project: High-concurrency statewide board examination and admission platform modernizing public service delivery.",
            "image_url": "images/system_tech_stack_architecture_upgrade.png",
            "image_title": "Board Portal Tech Stack & Architecture — Live Production Telemetry (PHP 8.5.9 • Laravel 13.39.0 • MariaDB 12.3.3-MariaDB)",
            "video_url": None,
            "presentation_url": None,
            "summary": "Architected and executed an end-to-end modernization and stack migration for the Board mission-critical dual-stream admission & examination enterprise platform serving 100,000+ candidates. Successfully upgraded legacy PHP 8.2.10 to PHP 8.5.9, transitioned from Laravel 8 to Laravel 13.39.0, and migrated the database from MariaDB 10.x to 12.3.3-MariaDB with 342 normalized tables running at 0.34ms query latency on Microsoft-IIS/10.0 FastCGI. Engineered utilizing Human & Agentic Development workflows—combining senior human software architecture with multi-agent code analysis, automated schema verification, and regression test suites.",
            "highlights": [
                "Major Tech Stack Modernization (PHP 8.5.9 & Laravel 13.39.0): Upgraded the legacy core from PHP 8.2.10 to PHP 8.5.9 and Laravel 8 to modern Laravel 13.39.0 with zero schema regression.",
                "Database Migration to MariaDB 12.3.3: Upgraded and tuned 342 relational tables from MariaDB 10.x to 12.3.3-MariaDB, achieving sub-millisecond query latency (0.34 ms) on Windows Server IIS FastCGI.",
                "Human & Agentic Development Collaboration: Employed multi-agent AI code reviewers and unit-test generators paired with human architectural oversight to safely refactor legacy modules and queries.",
                "100,000+ Active Candidates: High-concurrency state educational platform managing statewide board admissions, verification, automated seat allotment, and hall-ticket generation.",
                "50% Speedup via Optimized Stored Procedures: Slashed result computation and tabulation generation times by 50% via optimized relational queries and indexing.",
                "Enterprise FastCGI on Windows IIS 10.0: Configured high-throughput native Windows Server IIS 10.0 FastCGI runtime with 300s execution limits and low memory footprint (10MB)."
            ],
            "skills_explained": [
                {
                    "name": "PHP 8.5.9 Engine",
                    "badge": "Modern PHP Core",
                    "icon": "bi-code-slash",
                    "desc": "Upgraded from PHP 8.2.10 to 8.5.9 on cgi-fcgi runtime with 128M memory limit and 300s execution budget, optimizing memory usage to 10MB."
                },
                {
                    "name": "Laravel 13.39.0",
                    "badge": "Next-Gen MVC Core",
                    "icon": "bi-layers-fill",
                    "desc": "Upgraded from Laravel 8 to Laravel 13.39.0, modernizing dependency management, service providers, middleware pipelines, and queue workers."
                },
                {
                    "name": "MariaDB 12.3.3 (342 Tables)",
                    "badge": "0.34ms Query Latency",
                    "icon": "bi-database-fill",
                    "desc": "Migrated 342 normalized tables from MariaDB 10.x to 12.3.3-MariaDB with optimized InnoDB buffer pooling and sub-millisecond latency."
                },
                {
                    "name": "Human & Agentic Development",
                    "badge": "Collaborative AI SDLC",
                    "icon": "bi-robot",
                    "desc": "Applied AI agent orchestration for automated syntax refactoring, unit test generation, and SQL query analysis with human architectural validation."
                },
                {
                    "name": "Windows Server IIS 10.0 (FastCGI)",
                    "badge": "Native High-Throughput",
                    "icon": "bi-hdd-network-fill",
                    "desc": "Configured enterprise FastCGI handler on Microsoft-IIS/10.0 on Windows Server 11, delivering resilient high-concurrency request processing."
                },
                {
                    "name": "MySQL Stored Procedures",
                    "badge": "50% Result Speedup",
                    "icon": "bi-lightning-charge-fill",
                    "desc": "Designed complex stored procedures and database triggers that cut state-wide result generation and marksheet generation times by 50%."
                }
            ]
        },
        {
            "id": "ecourt-highcourt-gateway",
            "tab_title": "E-Court & High Court Gateway",
            "title": "E-Court & High Court Secure Inter-Agency API Integration",
            "badge": "Project #4 • Enterprise Office Work • Human & Agentic Development",
            "is_office_work": True,
            "development_mode": "Human & Agentic Development",
            "confidentiality_note": "Enterprise Office Work: Judicial and state department endpoints anonymized under statutory government privacy rules. Delivered via Human & Agentic Development.",
            "tagline": "Mission-critical API integration gateway linking State Department portals with High Court and E-Court judicial systems using AES payload encryption and automated token lifecycle management.",
            "video_url": None,
            "presentation_url": None,
            "summary": "Designed and deployed high-security inter-agency API gateways connecting executive government databases with High Court and E-Court case management systems. Implemented end-to-end symmetric AES encryption for sensitive judicial transit payloads, automated token validation, and fault-tolerant retry queues.",
            "highlights": [
                "Judicial Case Synchronization: Two-way real-time API communication linking administrative state portals with High Court legal databases.",
                "AES Transit Payload Encryption: Engineered military-grade AES encryption and dynamic token exchange protocols.",
                "SOAP & REST Hybrid Integration: Unified consumption of legacy SOAP XML endpoints and modern RESTful JSON services.",
                "99.9% Uptime & Comprehensive Audit Logging: Cryptographically verifiable transaction logs and failover retry queues."
            ],
            "skills_explained": [
                {
                    "name": "API Security & Encryption",
                    "badge": "AES & Token Auth",
                    "icon": "bi-shield-check",
                    "desc": "Implemented end-to-end payload encryption and secure bearer token exchanges for judicial compliance."
                },
                {
                    "name": "REST & SOAP Protocols",
                    "badge": "Interoperability",
                    "icon": "bi-arrow-left-right",
                    "desc": "Engineered hybrid protocol adapters to connect legacy SOAP services with modern web frontends."
                },
                {
                    "name": "Python & PHP Middleware",
                    "badge": "High Throughput",
                    "icon": "bi-cpu-fill",
                    "desc": "Optimized microservices processing high-volume daily legal notifications with zero dropped packets."
                }
            ]
        },
        {
            "id": "enterprise-grievance-portal",
            "tab_title": "4-Tier Grievance Portal — Live for Internal Departments (.NET Core • Angular • SQL Server)",
            "title": "4-Tier Enterprise Grievance & Collaborative Task Portal (Live for Internal Departments)",
            "badge": "Project #5 • Live for Internal Departments • 4-Tier Architecture • .NET Core, Angular & SQL Server",
            "is_office_work": True,
            "development_mode": "Human & Agentic Development (Antigravity Workflows)",
            "confidentiality_note": "Enterprise Office Work (Live for Internal Departments): Proprietary government/client department identifiers protected under NDA. Engineered via 4-Tier Clean Architecture & Google DeepMind Antigravity AI workflows.",
            "image_url": "images/enterprise_grievance_portal_architecture.png",
            "image_title": "4-Tier Enterprise Grievance & PTMS Portal — Super Admin Sidebar, Communications & SQL Server Stored Procedure Tiers",
            "image_subtitle": "Live Internal Departments • 4-Tier (.NET Core API + Business/Lexer/Comms Tier + Angular + Tailwind SPA + SQL Server Stored Procedures)",
            "super_admin_menus": [
                {
                    "group": "Sidebar Search, Role Context & GIGW",
                    "badge": "SIDEBAR UX",
                    "color": "text-warning",
                    "note": "Instant sidebar filtering, role switching & accessibility",
                    "items": [
                        {"label": "Live Sidebar Menu Search", "route": "Search menu..."},
                        {"label": "Switch Security Role Context", "route": "Admin / OIC"},
                        {"label": "GIGW Text Size Scaling", "route": "A- / A / A+"},
                        {"label": "Responsive Collapsible Rail", "route": "Desktop + Mobile"}
                    ]
                },
                {
                    "group": "Dashboard & Grievances",
                    "badge": "CORE + TICKETS",
                    "color": "text-primary",
                    "note": "Overview of grievances, tasks & key numbers",
                    "items": [
                        {"label": "Executive Dashboard Overview", "route": "/dashboard"},
                        {"label": "Submit, Track & Resolve Grievances", "route": "/grievances"},
                        {"label": "+ Raise New Grievance", "route": "/grievances/create"}
                    ]
                },
                {
                    "group": "Tasks (Task Board)",
                    "badge": "EXECUTION",
                    "color": "text-success",
                    "note": "Table, status columns, or daily team sheet",
                    "items": [
                        {"label": "Daily Work Items & Task Board", "route": "/tasks"},
                        {"label": "Status Columns & Team Sheet", "route": "Multi-View"},
                        {"label": "'#' Task Tagging (#TSK)", "route": "Cross-Linked"}
                    ]
                },
                {
                    "group": "Communications",
                    "badge": "ALLOTTED USERS",
                    "color": "text-info",
                    "note": "Allotted users, project access & nested threads",
                    "items": [
                        {"label": "Communicate with Allotted Users", "route": "Direct Threads"},
                        {"label": "Manage Project Access Matrix", "route": "Role & User Access"},
                        {"label": "Track Nested Reply Threads", "route": "Threaded History"}
                    ]
                },
                {
                    "group": "Workspace & Org Chart",
                    "badge": "COLLAB + GRAPH",
                    "color": "text-danger",
                    "note": "Team chat, whiteboard, notes & visual map",
                    "items": [
                        {"label": "Team Chat ('#' Cross-Link Lexer)", "route": "/inhouse-chat"},
                        {"label": "Drawing Board / Whiteboard", "route": "/canvas-pad"},
                        {"label": "Personal Scratch Notes", "route": "/todos"},
                        {"label": "Departments & Projects Org Chart", "route": "/topology/projects"},
                        {"label": "Roles & Access Visual Graph", "route": "/topology/roles"}
                    ]
                },
                {
                    "group": "Setup & Data, Reports & Settings",
                    "badge": "SUPER ADMIN",
                    "color": "text-warning",
                    "note": "Depts, Excel/CSV/PDF exports, branding & SMS/OTP",
                    "items": [
                        {"label": "Setup & Data (Depts, Projects, Roles)", "route": "/masters/departments"},
                        {"label": "Filter & Export Excel / CSV / PDF", "route": "/reports"},
                        {"label": "Portal Branding & Dynamic Logos", "route": "/settings"},
                        {"label": "SMS / OTP Mode & User Activity Logs", "route": "/settings?tab=ACTIVITIES"}
                    ]
                }
            ],
            "image_metrics": [
                {"label": "Tier 1 • Presentation", "value": "Angular & Bootstrap", "sub": "Reactive SPA & '#' Lexer", "color": "text-danger"},
                {"label": "Tier 2 • API Gateway", "value": ".NET Core Web API", "sub": "Zero-Trust Auth & OTP", "color": "text-info"},
                {"label": "Tier 3 • Business Logic", "value": "Service & Audit Engine", "sub": "RBAC, SLAs & Workflows", "color": "text-warning"},
                {"label": "Tier 4 • Data Engine", "value": "SQL Server (SP Only)", "sub": "Live Internal Departments", "color": "text-success"}
            ],
            "video_url": None,
            "presentation_url": None,
            "tagline": "Actively live for internal departments (Project Task Monitoring System / PTMS) on a strict 4-Tier Enterprise Architecture: Tier 1 Angular + Tailwind SPA (Sidebar Search, Admin/OIC Role Context Switcher, A-/A/A+ GIGW Sizing, '#' Lexer) -> Tier 2 .NET Core C# MediatR CQRS & Mobile OTP Gateway -> Tier 3 Communications (Allotted Users, Project Access & Nested Threads), Task Board, SignalR Chat & Org Chart -> Tier 4 100% SQL Server Stored Procedures.",
            "summary": "Architected and delivered an enterprise-grade Grievance Management and Project Task Monitoring System (PTMS) actively running live for internal departments on a strict 4-Tier Zero-Trust architecture combining Angular + Tailwind CSS, .NET Core Web API (MediatR CQRS), real-time SignalR collaboration, and 100% SQL Server stored procedures. Super Admin logged-in navigation delivers live Sidebar Menu Search, an instant Security Role Context Switcher (Admin / Officer In-Charge OIC), GIGW A-/A/A+ text scaling, Executive Dashboard, Grievances, multi-view Task Board (table, status columns & daily team sheet), a dedicated Communications module (communicate with allotted users, manage project access & track nested threads), Workspace (Team Chat with '#' cross-linking, Drawing Whiteboard & Personal Notes), Org Chart, Setup & Data masters, multi-format Reports (Excel, CSV & PDF), and Settings (dynamic portal branding logos, SMS/OTP mode & immutable user activity logs).",
            "case_study": {
                "executive_summary": "In high-stakes public sector and enterprise environments, grievance handling and internal task execution typically suffer from siloed systems, opaque SLAs, delayed cross-department escalations, and severe security risks from direct database tampering. This platform resolves these operational bottlenecks by unifying citizen/client grievance reporting with internal operational workflows into a single high-performance, role-gated platform. Engineered using Google DeepMind Antigravity agentic workflows, the system establishes clear accountability through n-level resolution workflows, automated SMS/OTP verification, dynamic cross-entity referencing, and complete auditable activity trails.",
                "problem_solved": [
                    "Eliminated fragmented communication: Unified client-facing grievance reporting with in-house team execution, whiteboard ideation, and live chats into one integrated workspace.",
                    "Slashed escalation latency: Replaced manual email/paper handoffs with automated n-level escalation triggers, departmental priority queues, and real-time SLA tracking.",
                    "Guaranteed Zero-Trust security: Closed all SQL injection attack surfaces by enforcing 100% strict stored procedure execution—prohibiting any ad-hoc runtime SQL or insecure ORM generation.",
                    "Overcame context-switching friction: Introduced an innovative dynamic '#' cross-linking engine allowing team members to link grievances, tasks, and project nodes directly from chat messages in real time.",
                    "Secured Identity & Access: Deployed multi-factor mobile OTP authentication, departmental role mapping, and detailed user activity audit logging for compliance."
                ],
                "core_architecture": [
                    "Backend (.NET Core / C# Clean Architecture): Asynchronous Web API controllers utilizing MediatR CQRS pattern, FluentValidation, and dependency-injected security handlers delivering sub-millisecond execution.",
                    "Database (SQL Server Strict Stored Procedures): Zero-Trust database design where application database credentials lack direct table SELECT/INSERT/UPDATE/DELETE permissions; all operations execute strictly via encrypted, parameterized stored procedures with table locks and ACID transactions.",
                    "Frontend (Angular & Bootstrap): Modular Single-Page Application (SPA) structured with reactive state services, RxJS pipelines, custom directive lexers for '#' parsing, and responsive dark-mode UI.",
                    "Identity & Zero-Trust Auth: Multi-Factor Authentication (MFA) via SMS Mobile OTP gateway, JWT bearer tokens with refresh rotation, and fine-grained Role-Based Access Control (RBAC) across Super Admin, Admin, Department Managers, Staff, and Clients.",
                    "Audit Telemetry & Activity Logging: Comprehensive activity log subsystem (/settings?tab=ACTIVITIES) recording IP address, timestamp, affected entity, user ID, and delta payload for every state change."
                ],
                "innovative_ux": [
                    "Dynamic '#' Auto-Suggest & Cross-Linking: In-house Angular directive and token lexer that detects '#' keypresses in team chats, whiteboards, and notes—displaying an instant overlay menu to auto-complete and hyper-link grievances (#GRV-XXXX), daily tasks (#TSK-XXXX), and project masters.",
                    "Real-Time In-House Team Chat (/inhouse-chat): Low-latency WebSocket/SignalR bidirectional communication keeping cross-functional teams aligned on active ticket escalations.",
                    "Interactive Whiteboard Canvas-Pad (/canvas-pad): Collaborative digital whiteboard for architecture brainstorming, flowcharting, and incident triage directly within the team workspace.",
                    "Organization & Topology Graph (/topology/projects & /topology/roles): Visual structural mapping rendering hierarchical relationships between clients, departments, projects, and active personnel."
                ],
                "engineering_methodology": [
                    "Antigravity Agentic AI Workflows: Accelerated development by 4x using specialized multi-agent coding workflows in Google DeepMind Antigravity—orchestrating AI agents for domain modeling, stored procedure synthesis, TypeScript interface generation, and automated edge-case validation.",
                    "Strict Stored Procedure Code Review Agents: Employed automated AI security review agents to inspect every SQL Server stored procedure for execution plan efficiency, parameter sniffing guards, and missing indexes.",
                    "Unit & Integration Test Automation: Generated end-to-end unit test suites for .NET Core controllers and Angular component harnesses using AI agent pairing with human architectural sign-off."
                ],
                "measurable_outcomes": [
                    {"metric": "45%", "label": "Resolution Time Reduction", "desc": "Slashed end-to-end grievance resolution turnaround from 14 days to under 7.7 days via automated n-level routing."},
                    {"metric": "0", "label": "SQL Injection Surface", "desc": "100% strict stored procedure policy resulted in zero vulnerability findings during comprehensive VAPT audits."},
                    {"metric": "60%", "label": "Context-Switching Saved", "desc": "Dynamic '#' cross-linking in chat eliminated tool hopping between separate chat apps, ticket managers, and task boards."},
                    {"metric": "100%", "label": "Immutable Audit Coverage", "desc": "Every single status transition, login, and assignment cryptographically logged for statutory compliance."}
                ]
            },
            "highlights": [
                "Live for Internal Departments (4-Tier PTMS Architecture): Tier 1 Angular + Tailwind SPA -> Tier 2 .NET Core C# MediatR CQRS API -> Tier 3 Communications, Task Board & SignalR -> Tier 4 100% SQL Server Stored Procedures.",
                "Communications Module for Allotted Users & Nested Threads: Communicate directly with allotted project users, manage granular project access, and track multi-level nested conversation threads.",
                "Super Admin Role Context Switcher, Sidebar Search & GIGW Controls: Live menu search ('Search menu...'), active security role switching (Admin / Officer In-Charge OIC), and A-/A/A+ text scaling.",
                "Multi-View Task Board (/tasks) & Grievances (/grievances): Switch effortlessly between tabular view, status Kanban columns, and daily team sheets alongside N-level grievance tracking.",
                "Workspace & Dynamic '#' Lexer: Real-time team chat (/inhouse-chat) with '#' auto-suggest linking, interactive drawing board (/canvas-pad), and personal scratch notes (/todos).",
                "Org Chart & Setup & Data Governance: Visual map of departments, projects, roles & access paired with full master management (departments, categories, users & permissions).",
                "Reports (Excel, CSV & PDF) & Settings Branding: Filter operational metrics for instant Excel/CSV/PDF export plus portal branding logos (<picture> srcset), SMS/OTP mode, and user activity logs.",
                "Zero-Trust SQL Server Stored Procedure Tier: 100% strict parameterized stored procedures with ACID locks—zero direct table SQL access and Google DeepMind Antigravity Agentic QA."
            ],
            "skills_explained": [
                {
                    "name": ".NET Core (C#) Web API",
                    "badge": "Enterprise Backend",
                    "icon": "bi-code-slash",
                    "desc": "Built high-performance asynchronous RESTful APIs, dependency injection containers, MediatR CQRS handlers, and secure token validation middleware."
                },
                {
                    "name": "Angular & Bootstrap SPA",
                    "badge": "Reactive Frontend",
                    "icon": "bi-layers-fill",
                    "desc": "Crafted modular component architecture with RxJS observables, dynamic '#' autocomplete directives, and responsive dark-theme Bootstrap UI."
                },
                {
                    "name": "SQL Server (Strict Stored Procedures)",
                    "badge": "Zero-Trust DB Tier",
                    "icon": "bi-database-fill",
                    "desc": "Engineered 100% parameterized stored procedures, transaction locks, and indexed tables—disallowing all direct SQL table mutation permissions."
                },
                {
                    "name": "Dynamic '#' Cross-Linking Lexer",
                    "badge": "UI/UX Innovation",
                    "icon": "bi-hash",
                    "desc": "Developed a custom in-app parser detecting hashtag triggers to seamlessly reference and deep-link grievances, tasks, and projects in chats."
                },
                {
                    "name": "Mobile OTP & Zero-Trust Auth",
                    "badge": "Identity & Security",
                    "icon": "bi-shield-lock-fill",
                    "desc": "Implemented multi-factor SMS OTP authentication, role-based access control (RBAC), and session timeouts across client and staff roles."
                },
                {
                    "name": "Antigravity Agentic SDLC",
                    "badge": "Agentic AI Engineering",
                    "icon": "bi-robot",
                    "desc": "Orchestrated AI coding agents in Google DeepMind Antigravity for automated schema design, stored procedure optimization, and test automation."
                }
            ]
        },
        {
            "id": "rajmaster-ai",
            "tab_title": "RajMaster AI (finalairajmaster) — Python, PostgreSQL & Angular Chat + Audio AI Tool",
            "title": "RajMaster AI (finalairajmaster) — Agentic Chat & Voice/Audio AI Workspace",
            "badge": "Project #6 • Python FastAPI • PostgreSQL + MCP • Angular 18+ • Multimodal Chat & Audio AI",
            "is_office_work": False,
            "development_mode": "Human & Agentic Development (Google Antigravity + Multi-Model AI)",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Backend & Agents", "value": "Python + LangGraph", "sub": "FastAPI Agentic RAG", "color": "text-info"},
                {"label": "Frontend UI", "value": "Angular 18+ SPA", "sub": "Real-Time Chat & Voice", "color": "text-danger"},
                {"label": "Database & Tools", "value": "PostgreSQL + MCP", "sub": "Structured + Vector Memory", "color": "text-success"},
                {"label": "Model Routing", "value": "Multimodal AI", "sub": "Ollama + Gemini API", "color": "text-warning"}
            ],
            "tagline": "Full-stack Python FastAPI, PostgreSQL/MCP, and Angular 18+ Agentic Chat & Audio AI Tool engineered for real-time multimodal voice interactions, intelligent model routing (local Ollama & Gemini/cloud LLMs), and tool-augmented retrieval.",
            "summary": "Architected and built RajMaster AI (finalairajmaster), an interactive Python, PostgreSQL, and Angular 18+ Agentic Chat and Audio AI workstation. Combines a stateful FastAPI + LangGraph orchestration backend connected to PostgreSQL and MCP (Model Context Protocol) tool servers with a responsive Angular frontend supporting streaming text chat, real-time voice/audio pipelines, and multi-model routing across local-first Ollama models and cloud APIs like Google Gemini.",
            "highlights": [
                "Python FastAPI & LangGraph Orchestration: Multi-step Agentic RAG graph executing tool calls, context retrieval, and structured response synthesis.",
                "Angular 18+ Real-Time Chat & Audio UI: Streaming conversational workspace with bidirectional voice/audio input-output components and responsive multi-device layout.",
                "PostgreSQL + MCP Backend Persistence: Stores conversation threads, structured memory, and MCP tool integrations with clean transactional guarantees.",
                "Multimodal & Multi-Model Routing: Dynamically switches or falls back between local-first Ollama instances and Google Gemini API based on task complexity and privacy rules.",
                "Playwright & Audio E2E Verification: Validated end-to-end across responsive viewports and live voice/chat user journeys."
            ],
            "skills_explained": [
                {
                    "name": "Python FastAPI & LangGraph",
                    "badge": "Agentic Backend",
                    "icon": "bi-filetype-py",
                    "desc": "Powers stateful Agentic RAG nodes, streaming SSE responses, and multi-model orchestration routers."
                },
                {
                    "name": "PostgreSQL & MCP",
                    "badge": "Structured + Tool Memory",
                    "icon": "bi-database-fill-check",
                    "desc": "Relational session persistence paired with Model Context Protocol (MCP) tool invocation for deterministic enterprise data lookups."
                },
                {
                    "name": "Angular 18+ Chat & Audio UI",
                    "badge": "Multimodal Voice Frontend",
                    "icon": "bi-mic-fill",
                    "desc": "Interactive Angular single-page workspace delivering real-time text streaming, microphone audio capture, and voice playback."
                },
                {
                    "name": "Ollama Local + Gemini Cloud Routing",
                    "badge": "Hybrid AI Era Stack",
                    "icon": "bi-cpu-fill",
                    "desc": "Supports privacy-first local Ollama inference alongside high-reasoning Gemini API cloud models."
                }
            ]
        },
        {
            "id": "finflow-nbfc-angular",
            "tab_title": "FinFlow NBFC End-to-End Client Plan (Angular • Firebase Demo)",
            "title": "FinFlow NBFC Back-Office AI Plan & End-to-End Task Walkthrough (Angular + Firebase)",
            "badge": "Project #7 • Angular-Only SPA • Firebase Hosting • NBFC Learning & Live Client Demo",
            "is_office_work": False,
            "development_mode": "Angular Frontend Architecture • Interactive Client Walkthrough & Learning Demo",
            "live_url": "https://finflownbfcbackai.web.app",
            "mirror_url": "https://finflownbfcbackai.firebaseapp.com",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Frontend Stack", "value": "Angular Only", "sub": "Pure Client SPA", "color": "text-danger"},
                {"label": "Cloud Hosting", "value": "Firebase CDN", "sub": "web.app + firebaseapp.com", "color": "text-warning"},
                {"label": "Domain Scope", "value": "NBFC End-to-End", "sub": "Client Plan & Task Flow", "color": "text-info"},
                {"label": "Purpose", "value": "Learning & Demo", "sub": "Interactive Live URLs", "color": "text-success"}
            ],
            "tagline": "Angular-only frontend application deployed on Firebase Hosting (finflownbfcbackai.web.app & finflownbfcbackai.firebaseapp.com), engineered to clearly explain end-to-end NBFC back-office execution plans and client task workflows for learning and live client demonstrations.",
            "summary": "Built and deployed an Angular-only single-page application on Firebase Hosting specifically designed for NBFC client presentations, stakeholder plan walkthroughs, and architectural learning. Demonstrates how complex Non-Banking Financial Company (NBFC) end-to-end back-office tasks—from onboarding and document/workflow sequencing to stage-by-stage execution tracking—can be presented visually in an interactive browser sandbox prior to backend integration. Hosted live across both Firebase domains for zero-friction demoing and learning.",
            "highlights": [
                "Angular-Only Pure SPA Architecture: Built entirely with modular Angular components and interactive UI state, eliminating backend setup overhead during client discovery and learning sessions.",
                "NBFC End-to-End Task & Execution Plan Visualization: Guides NBFC stakeholders clearly through every operational milestone, back-office workflow stage, and delivery deliverable.",
                "Designed for Client Explanation & Requirement Alignment: Helps technical and non-technical NBFC teams inspect screens, validate end-to-end user journeys, and approve implementation scopes rapidly.",
                "Dual Live Firebase Production & Demo Mirrors: Accessible globally over HTTPS at both https://finflownbfcbackai.web.app and https://finflownbfcbackai.firebaseapp.com for continuous learning and live client demos."
            ],
            "skills_explained": [
                {
                    "name": "Angular-Only Modular SPA",
                    "badge": "Client-Side Architecture",
                    "icon": "bi-window-sidebar",
                    "desc": "Structured standalone Angular flows presenting complex enterprise NBFC screens cleanly in-browser."
                },
                {
                    "name": "Firebase Hosting (Dual Live URLs)",
                    "badge": "Learning & Client Demo",
                    "icon": "bi-cloud-arrow-up-fill",
                    "desc": "Deployed to both finflownbfcbackai.web.app and finflownbfcbackai.firebaseapp.com for instant global HTTPS walkthroughs."
                },
                {
                    "name": "NBFC End-to-End Workflow Planning",
                    "badge": "Domain Consulting",
                    "icon": "bi-diagram-3-fill",
                    "desc": "Breaks down NBFC back-office tasks, approval checkpoints, and AI-assisted flows so clients understand the complete execution plan."
                },
                {
                    "name": "Interactive Proposal Prototyping",
                    "badge": "Pre-Sales & Delivery Clarity",
                    "icon": "bi-easel2-fill",
                    "desc": "Bridges requirement gathering and engineering execution using live clickable UI mockflows."
                }
            ]
        },
        {
            "id": "golang-laravel-performance-dashboard",
            "tab_title": "Golang + PHP Laravel Performance Dashboard (Go Beta & Laravel Release)",
            "title": "Golang & PHP Laravel Performance & Monitoring Dashboard (Go Beta + Laravel Official)",
            "badge": "Project #8 • Golang (Learning) + PHP & Laravel • Performance Dashboard",
            "is_office_work": False,
            "development_mode": "Cross-Runtime Engineering (Golang Beta + PHP/Laravel) • Demo & PPT Coming Next",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Runtime Duo", "value": "Golang + PHP", "sub": "Go Beta + Laravel Core", "color": "text-info"},
                {"label": "Go Focus", "value": "Latest Go Beta", "sub": "Concurrency & Speed", "color": "text-primary"},
                {"label": "PHP Stack", "value": "Laravel Official", "sub": "Release Capabilities", "color": "text-danger"},
                {"label": "Showcase", "value": "Perf Dashboard", "sub": "Demo & PPT Queued", "color": "text-warning"}
            ],
            "tagline": "Performance and runtime observability dashboard combining Golang (exploring the latest Go beta features) with PHP & Laravel aligned to official announcements—highlighting throughput, latency, and multi-runtime metrics.",
            "summary": "Engineered a hybrid performance dashboard uniting Golang (active learning with latest Go beta release features) and PHP in Laravel alongside capabilities from the official Laravel and Go release announcements. Built to visualize API response times, concurrent worker execution, resource telemetry, and side-by-side runtime performance metrics on one clean dashboard.",
            "highlights": [
                "Golang Beta + PHP Laravel Synergy: Combines lightweight compiled Go services with structured PHP & Laravel application workflows.",
                "Aligned with Official Announcements: Incorporates runtime enhancements and tooling patterns from the latest Golang beta and official Laravel release notes.",
                "Real-Time Performance & Telemetry View: Displays endpoint timings, runtime health metrics, and benchmark comparisons clearly on a unified dashboard.",
                "Demo Video & Presentation Next: Screen demo walkthrough and slide deck scheduled to be attached in the upcoming local update."
            ],
            "skills_explained": [
                {
                    "name": "Golang (Latest Go Beta Learning)",
                    "badge": "Compiled Concurrency",
                    "icon": "bi-lightning-charge-fill",
                    "desc": "Built high-throughput service endpoints and performance benchmarks using active Golang (Go beta) tooling."
                },
                {
                    "name": "PHP & Laravel",
                    "badge": "Official Release Core",
                    "icon": "bi-layers-fill",
                    "desc": "Powers structured web controllers, Blade/API endpoints, and release-aligned backend workflows."
                },
                {
                    "name": "Performance Dashboard & Metrics",
                    "badge": "Observability UI",
                    "icon": "bi-speedometer2",
                    "desc": "Visualizes latency, concurrency behavior, and cross-runtime performance comparisons cleanly."
                },
                {
                    "name": "Executive Demo & PPT (Next)",
                    "badge": "Queued Asset",
                    "icon": "bi-easel2-fill",
                    "desc": "Walkthrough video and slide deck prepared for attachment before live promotion."
                }
            ]
        },
        {
            "id": "simpleecommerceai",
            "tab_title": "SimpleCommerceAI (simpleecommercai) — LLM E-Commerce Learning Project",
            "title": "SimpleCommerceAI (simpleecommercai) — Applied LLM E-Commerce Learning Build",
            "badge": "Project #9 • LLM Learning & Prompt Architecture • E-Commerce AI",
            "is_office_work": False,
            "development_mode": "Hands-On LLM Learning Sandbox • Demo & PPT Coming Next",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Primary Goal", "value": "LLM Learning", "sub": "Applied Prompting & RAG", "color": "text-info"},
                {"label": "Domain", "value": "E-Commerce", "sub": "Catalog & Smart Search", "color": "text-success"},
                {"label": "Capabilities", "value": "Natural Q&A", "sub": "Product Discovery Flow", "color": "text-warning"},
                {"label": "Showcase", "value": "Working Build", "sub": "Demo & PPT Queued", "color": "text-primary"}
            ],
            "tagline": "Practical LLM learning application focused on e-commerce workflows (simpleecommercai)—exploring conversational product discovery, catalog grounding, prompt design, and structured AI outputs.",
            "summary": "Created SimpleCommerceAI (simpleecommercai) as a hands-on LLM engineering sandbox centered on real-world e-commerce interactions. Used to master prompt structuring, shopper-intent classification, conversational product recommendations, and structured JSON output parsing across retail catalog flows.",
            "highlights": [
                "Practical LLM Learning Sandbox: Built to test, refine, and evaluate LLM behavior across everyday e-commerce buyer journeys.",
                "Natural-Language Catalog Discovery: Maps conversational queries to product attributes, comparisons, and relevant item suggestions.",
                "Structured Prompt & Response Pipelines: Implements clean system instructions, deterministic formatting, and graceful fallback responses.",
                "Demo Video & Presentation Next: Recorded walkthrough and architecture slides scheduled for the next local revision."
            ],
            "skills_explained": [
                {
                    "name": "Applied LLM Prompting",
                    "badge": "Core Learning",
                    "icon": "bi-cpu-fill",
                    "desc": "Hands-on experimentation with system prompts, structured JSON schemas, and response consistency."
                },
                {
                    "name": "E-Commerce Conversational Flows",
                    "badge": "Product Discovery",
                    "icon": "bi-cart-check-fill",
                    "desc": "Handles product Q&A, attribute filtering, and shopper assistance pipelines."
                },
                {
                    "name": "Grounding & Fallback Handling",
                    "badge": "Reliability",
                    "icon": "bi-shield-check",
                    "desc": "Reduces hallucinated SKUs/prices by anchoring responses to structured store data."
                },
                {
                    "name": "Demo & PPT (Queued Next)",
                    "badge": "Local Staging",
                    "icon": "bi-camera-video-fill",
                    "desc": "Demo video and executive PPT deck will be added before deploying to production."
                }
            ]
        },
        {
            "id": "sovereigncommerceai",
            "tab_title": "SovereignCommerceAI — Privacy-First Sovereign AI Commerce Engine",
            "title": "SovereignCommerceAI — Data-Sovereign AI Commerce Platform",
            "badge": "Project #10 • Sovereign AI Commerce • Merchant-Controlled Architecture",
            "is_office_work": False,
            "development_mode": "Data-Sovereign Full-Stack AI Commerce • Demo & PPT Coming Next",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "AI Model Policy", "value": "Sovereign AI", "sub": "Owner-Controlled Inference", "color": "text-success"},
                {"label": "Domain Focus", "value": "AI Commerce", "sub": "Intelligent Storefront", "color": "text-info"},
                {"label": "Governance", "value": "Zero Lock-In", "sub": "Private Catalog & Data", "color": "text-warning"},
                {"label": "Showcase", "value": "Core Build", "sub": "Demo & PPT Queued", "color": "text-primary"}
            ],
            "tagline": "Data-sovereign AI commerce platform built so online stores run intelligent product discovery, buyer assistance, and catalog automation under full infrastructure and privacy control.",
            "summary": "Architected SovereignCommerceAI to take e-commerce intelligence from experimental LLM prototypes to a merchant-sovereign platform. Prioritizes ownership of customer signals, catalog embeddings, and model routing so commerce AI capabilities run reliably without surrendering proprietary store data to opaque third-party black boxes.",
            "highlights": [
                "Sovereign AI & Data Ownership: Store catalogs, shopper context, and inference workflows stay within merchant-governed boundaries.",
                "Intelligent Storefront & Operations: Delivers AI-assisted search, contextual product guidance, and smart back-office commerce workflows.",
                "Flexible Local / Cloud Model Portability: Designed cleanly to swap or host open-weight local models or governed enterprise endpoints.",
                "Demo Video & Presentation Next: Interactive video showcase and presentation slides queued next before live deployment."
            ],
            "skills_explained": [
                {
                    "name": "Sovereign AI Architecture",
                    "badge": "Privacy & Ownership",
                    "icon": "bi-shield-lock-fill",
                    "desc": "Maintains strict control over commerce datasets, embeddings, and model inference pathways."
                },
                {
                    "name": "Intelligent Commerce Engine",
                    "badge": "Storefront AI",
                    "icon": "bi-bag-check-fill",
                    "desc": "Combines modern store UX with conversational buyer guidance and semantic product discovery."
                },
                {
                    "name": "Local-First / Hybrid LLM Routing",
                    "badge": "Model Portability",
                    "icon": "bi-diagram-3-fill",
                    "desc": "Avoids single-vendor lock-in by supporting controllable local and enterprise LLM backends."
                },
                {
                    "name": "Demo & PPT (Queued Next)",
                    "badge": "Local Staging",
                    "icon": "bi-file-earmark-slides-fill",
                    "desc": "Live video demo and presentation deck planned for upload prior to production push."
                }
            ]
        },
        {
            "id": "arpitportfolio",
            "tab_title": "Arpit Jain Portfolio (arpitportfolio) — Personal Profile & Showcase Website",
            "title": "Arpit Jain Portfolio (arpitportfolio) — Responsive Personal Brand & Work Showcase",
            "badge": "Project #11 • Client Portfolio Engineering • arpitportfolio",
            "is_office_work": False,
            "development_mode": "Custom Responsive Web Engineering • Demo & PPT Coming Next",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Project Build", "value": "arpitportfolio", "sub": "For Arpit Jain", "color": "text-info"},
                {"label": "Architecture", "value": "Portfolio Web", "sub": "Profile & Work Hub", "color": "text-primary"},
                {"label": "Experience", "value": "Multi-Device", "sub": "Mobile & Desktop Ready", "color": "text-success"},
                {"label": "Showcase", "value": "Custom Build", "sub": "Demo & PPT Queued", "color": "text-warning"}
            ],
            "tagline": "Dedicated personal portfolio and digital identity platform engineered for Arpit Jain (arpitportfolio)—presenting career highlights, work showcases, and direct contact pathways across mobile and desktop screens.",
            "summary": "Designed and developed a clean, responsive personal portfolio platform for Arpit Jain (arpitportfolio). Crafted to organize professional credentials, project highlights, and direct inquiry contact points into a fast, easy-to-browse web showcase tailored for recruiters, clients, and collaborators.",
            "highlights": [
                "Tailored Personal Branding (arpitportfolio): Structured visual presentation highlighting Arpit Jain's profile, background, and featured work.",
                "Multi-Device Responsive Layout: Optimized reading experience across mobile phones, tablets, laptops, and desktops.",
                "Fast Recruiter & Client Navigation: Clear section layout with easy access to profile overview, experience, and contact channels.",
                "Demo Video & Presentation Next: Interactive walkthrough video and slide deck queued next for local showcase preview."
            ],
            "skills_explained": [
                {
                    "name": "Personal Portfolio UI/UX",
                    "badge": "Arpit Jain Showcase",
                    "icon": "bi-person-badge-fill",
                    "desc": "Clean profile architecture emphasizing clarity, readability, and direct contact conversion."
                },
                {
                    "name": "Responsive Frontend Design",
                    "badge": "Cross-Device",
                    "icon": "bi-phone-fill",
                    "desc": "Mobile-first layout rules ensuring seamless browsing from smartphones up to wide monitors."
                },
                {
                    "name": "Structured Showcase Sections",
                    "badge": "Easy Discovery",
                    "icon": "bi-grid-fill",
                    "desc": "Organizes skills, highlights, and key milestones cleanly without visual clutter."
                },
                {
                    "name": "Demo & PPT (Queued Next)",
                    "badge": "Local Staging",
                    "icon": "bi-file-earmark-slides-fill",
                    "desc": "Live demo video and presentation deck scheduled for local attachment next."
                }
            ]
        },
        {
            "id": "kidhardikactivity",
            "tab_title": "KidHardikActivity — Early Learning & Activity Platform for Kids (Ages 3–6)",
            "title": "KidHardikActivity — Interactive Early Childhood Learning & Activities (Ages 3–6)",
            "badge": "Project #12 • Kids EdTech (Ages 3–6) • Interactive Play & Learning",
            "is_office_work": False,
            "development_mode": "Child-Friendly EdTech UX • Demo & PPT Coming Next",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Age Group", "value": "3 to 6 Years", "sub": "Early Childhood Focus", "color": "text-warning"},
                {"label": "Project Build", "value": "kidhardikactivity", "sub": "Play & Learn App", "color": "text-info"},
                {"label": "Design Style", "value": "Kid-Friendly UI", "sub": "Large Tap Targets", "color": "text-success"},
                {"label": "Showcase", "value": "EdTech Build", "sub": "Demo & PPT Queued", "color": "text-primary"}
            ],
            "tagline": "Interactive early-childhood activity and learning web experience crafted for young children (age group 3 to 6 years)—combining playful visual guidance, simple touch-friendly controls, and joyful engagement.",
            "summary": "Created KidHardikActivity specifically for young learners aged approximately 3 to 6 years. Focused heavily on child-centered usability: vibrant, low-clutter screens, intuitive oversized touch interactions, playful feedback, and structured mini-activities designed to help preschool and early-kindergarten kids learn through guided exploration.",
            "highlights": [
                "Designed for Ages 3–6: Tailored pacing, clear visual cues, and age-appropriate early-learning activities for preschool children.",
                "Child-Safe, Low-Clutter Interface: Oversized buttons, clear visual contrast, and distraction-free screen flow suitable for small hands.",
                "Play-Based Interactive Engagement: Encourages curiosity and foundational motor/recognition skills through simple interactive tasks.",
                "Demo Video & Presentation Next: Walkthrough video and showcase presentation scheduled next before live deployment."
            ],
            "skills_explained": [
                {
                    "name": "Early Childhood EdTech UX (Ages 3–6)",
                    "badge": "Kid-Centered Design",
                    "icon": "bi-stars",
                    "desc": "UI hierarchy, visual clarity, and intuitive interactions calibrated specifically for 3-to-6-year-old learners."
                },
                {
                    "name": "Touch-First Interactive Controls",
                    "badge": "Mobile & Tablet Friendly",
                    "icon": "bi-hand-index-thumb-fill",
                    "desc": "Forgiving hit targets and clean responsive layouts ideal for tablets and phones kids actually use."
                },
                {
                    "name": "Activity-Driven Engagement",
                    "badge": "Learn Through Play",
                    "icon": "bi-controller",
                    "desc": "Turns early learning exercises into approachable, visual, bite-sized activity flows."
                },
                {
                    "name": "Demo & PPT (Queued Next)",
                    "badge": "Local Staging",
                    "icon": "bi-camera-video-fill",
                    "desc": "Demo video and presentation slides planned next for local preview before production release."
                }
            ]
        },
        {
            "id": "student-otr-portal",
            "tab_title": "Jain's Student OTR & Admission Portal (10th & 12th Agentic AI Portal)",
            "title": "Jain's Student OTR & Admission Portal — Easy 10th & 12th Form Portal (Agentic AI Workflow)",
            "badge": "Project #13 • Angular SPA + Serverless API • Live Vercel Production • Agentic AI Admission Workflow",
            "is_office_work": False,
            "development_mode": "AI Forward Software Engineering (Agentic OTR Setup, WebGPU Photo AI & Streaming SSE Validator)",
            "live_url": "https://studentotrapplication.vercel.app/",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Agentic AI Helper", "value": "OTR Setup Agent", "sub": "Guided 5-Step + 3-Step Flow", "color": "text-info"},
                {"label": "Browser + Server AI", "value": "WebGPU + SSE AI", "sub": "Photo Check & Live Stream", "color": "text-success"},
                {"label": "Smart ID Extraction", "value": "Jan Aadhaar OCR", "sub": "SMS OTP & Auto-Fill Vault", "color": "text-warning"},
                {"label": "Bilingual Portal", "value": "10th & 12th Forms", "sub": "English & Hindi + QR PDF", "color": "text-primary"}
            ],
            "tagline": "Easy 10th & 12th Student One-Time Registration (OTR) & Admission Portal deployed live on Vercel (studentotrapplication.vercel.app)—featuring an Agentic OTR Setup workflow, browser WebGPU + server AI photo inspection, Jan Aadhaar OCR auto-read & SMS OTP sync, reusable OTR document vault, QR-encoded PDF summary, and real-time SSE pre-submission AI validation.",
            "summary": "Engineered Jain's Student OTR & Admission Portal as an AI-Forward full-stack platform simplifying 10th, 12th, and Diploma admission workflows with full English and Hindi bilingual support. Students complete a persistent One-Time Registration (OTR) profile backed by an Agentic AI workflow: upload Jan Aadhaar/ID photos or PDFs for automated OCR field extraction, verify identity via SMS OTP sync, run instant WebGPU browser prechecks plus server AI portrait validation before saving passport photos, reuse marksheets across admission streams from a central OTR Document Vault, inspect streaming Server-Sent Event (SSE) AI rule/schedule/fee validations prior to locking submission, and download a QR-coded printable OTR PDF summary.",
            "highlights": [
                "Agentic OTR Setup & 3-Step Admission Flow: Interactive OTR Setup Agent guides students from 5-step OTR registration into 10th/12th/Diploma stream selection and final smart pre-submission validation.",
                "Browser WebGPU Precheck & AI Photo Inspection (/api/v1/otr/inspect-photo): Evaluates uploaded passport photos on-device via WebGPU when available alongside server AI checks confirming portrait validity.",
                "Jan Aadhaar & ID Auto-Read OCR + SMS OTP Sync: Extracts Personal, Address, and Bank details from uploaded ID PDF/images (/api/v1/otr/parse-document) and syncs verified Jan Aadhaar records via OTP.",
                "Live Streaming SSE Pre-Submission Validator (/api/v1/otr/validate-with-ai/stream): Streams real-time AI validation checks across eligibility rules, schedules, subject combinations, and fee calculations (PASS / NEEDS ATTENTION).",
                "Reusable OTR Document Vault & QR PDF Summary: Auto-syncs 10th/12th/Diploma eligibility marksheets across future forms while generating a QR-verified OTR summary PDF."
            ],
            "skills_explained": [
                {
                    "name": "Agentic AI & Streaming SSE Validation",
                    "badge": "Smart Rule Engine",
                    "icon": "bi-robot",
                    "desc": "Real-time /api/v1/otr/validate-with-ai/stream endpoint audits admission eligibility rules, dates, and fee math before submission."
                },
                {
                    "name": "WebGPU Photo Precheck & AI Vision",
                    "badge": "On-Device + API Check",
                    "icon": "bi-camera-fill",
                    "desc": "Combines client WebGPU photo inspection with backend AI checks to catch invalid student portraits immediately."
                },
                {
                    "name": "Jan Aadhaar OCR & OTP Sync",
                    "badge": "Zero-Typing Auto-Fill",
                    "icon": "bi-card-checklist",
                    "desc": "Parses ID PDFs/photos securely and syncs permanent profile & bank details with presigned upload support."
                },
                {
                    "name": "Angular Bilingual SPA + SSO",
                    "badge": "Hindi & English UI",
                    "icon": "bi-translate",
                    "desc": "Responsive Angular frontend hosted on Vercel paired with serverless REST APIs, SSO login, and role auto-fill demo mode."
                }
            ]
        },
        {
            "id": "yatramind-ai",
            "tab_title": "YatraMind AI — Prem Jain Holidays (AI-Native Agentic Travel & HITL Concierge)",
            "title": "Prem Jain Holidays — YatraMind AI | AI-Native Agentic Travel & HITL Concierge (:4006)",
            "badge": "Project #14 • AI-Native Multi-Tier Engine • FastAPI + LangGraph + FastMCP + WebLLM • Local Lab (:4006)",
            "is_office_work": False,
            "development_mode": "AI-Native Engineering (WebLLM Edge + SLM 1.5B + LangGraph + FastMCP + Ollama 7B + HITL)",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Edge + SLM + LLM", "value": "Hybrid 3-Tier AI", "sub": "WebLLM 1.5B → SLM → LLM 7B", "color": "text-info"},
                {"label": "Agent Orchestration", "value": "LangGraph + MCP", "sub": "FastAPI :4007 + FastMCP :4008", "color": "text-success"},
                {"label": "HITL & Safety", "value": "Atomic HITL Swap", "sub": "Chaos Sim + PG Stored Procs", "color": "text-warning"},
                {"label": "AI FinOps & Ops", "value": "Prom + Jaeger", "sub": "Cost Compare + Redis + Mailpit", "color": "text-danger"}
            ],
            "tagline": "AI-Native local engineering platform running on http://172.18.177.164:4006/ — uniting an Angular + Tailwind SPA and WebGPU WebLLM Edge Worker with Python FastAPI (:4007), LangGraph stateful graphs (planner_graph.py), FastMCP tools (:4008), Ollama SLM (1.5B) & LLM (7B) routing, Agent Rahi step traces, Human-in-the-Loop (HITL) Concierge Swap recovery, AI FinOps Cost Monitoring, Chaos Engineering simulator, PostgreSQL stored procedures (:5432), Redis Pub/Sub (:6379), Prometheus (:9090), Jaeger (:16686), and Mailpit SMTP (:4009).",
            "summary": "Architected and built Prem Jain Holidays — YatraMind AI as a full-stack AI-Native travel concierge and enterprise control center running locally across Angular (:4006), FastAPI (:4007), FastMCP (:4008), Ollama (:11434), PostgreSQL (:5432), Redis Pub/Sub (:6379), Mailpit (:4009), Prometheus (:9090), and Jaeger (:16686). Designed around a multi-tier AI execution pipeline: optional WebGPU Browser WebLLM Worker ('WebLLM-Edge-Heuristic-1.5B') with seamless fallback to Ollama SLM (qwen2.5:1.5b / llama3.2:1b) -> LangGraph planner_graph.py + FastMCP deterministic database stored-procedure tools -> LLM (7B) -> Human-in-the-Loop (HITL) Concierge Approval. Includes live 'Agent Rahi' reasoning transparency, AI/LLM/SLM FinOps cost analytics comparing local SLM/WebLLM vs cloud models, atomic SQL order immutability guards, USD wallet ledger, RBAC/OTP auth, and an interactive Chaos & Disruption Event Simulator.",
            "highlights": [
                "AI-Native 3-Tier Inference Cascade (WebLLM + SLM 1.5B + LLM 7B): Runs in-browser WebLLM WebGPU acceleration when available, automatically cascading through local Ollama SLMs, FastMCP tools (:4008), and 7B reasoning LLMs.",
                "LangGraph + FastMCP + PostgreSQL Stored Procedure Tools: Executes planner_graph.py tool calls strictly through PostgreSQL stored procedures (sp_search_vendor_items, sp_calculate_quote, sp_haversine_km, sp_log_ai_usage) with atomic order immutability (fn_guard_order_items_immutable).",
                "HITL Concierge Swap & Chaos Simulator (trigger_chaos_event()): Simulates live travel disruptions (such as Flight Delay Alternate Airline Swaps), broadcasting real-time Redis Pub/Sub WebSocket alerts, Mailpit SMTP emails, webhooks, and atomic HITL approvals (sp_approve_hitl_swap_atomic()).",
                "AI / LLM / SLM FinOps & Cloud Cost Comparison Dashboard (AdminLTE • YatraMind AI): Tracks per-request latency, token cost vs cloud equivalents, searchable/sortable AI logs, and Agent Rahi step-by-step trace visibility.",
                "Full Production Observability Stack: Integrated Prometheus metrics (/metrics :9090), Jaeger distributed traces (:16686), Mailpit test inbox (:4009), immutable audit logs (sp_get_audit_logs), OTP/JWT HS256 auth, and USD Wallet controls."
            ],
            "skills_explained": [
                {
                    "name": "LangGraph + FastMCP (:4008) + Agent Rahi",
                    "badge": "Stateful Agentic AI",
                    "icon": "bi-diagram-3-fill",
                    "desc": "Orchestrates SLM -> FastMCP tool invocations -> LLM reasoning -> HITL approvals with toggleable live Agent Rahi step traces."
                },
                {
                    "name": "Browser WebLLM + Ollama SLM/LLM Routing",
                    "badge": "Edge + Local AI",
                    "icon": "bi-gpu-card",
                    "desc": "Combines WebGPU WebLLM-Edge-Heuristic-1.5B worker execution with local Ollama 1.5B SLM and 7B LLM inference."
                },
                {
                    "name": "HITL Concierge & Chaos Engineering",
                    "badge": "Atomic Recovery",
                    "icon": "bi-shield-exclamation",
                    "desc": "Simulates disruption chaos events and executes atomic PostgreSQL stored-procedure HITL swaps with Redis Pub/Sub alerts."
                },
                {
                    "name": "AI FinOps + Prometheus + Jaeger + PG SPs",
                    "badge": "Full-Stack Observability",
                    "icon": "bi-graph-up-arrow",
                    "desc": "Monitors SLM/LLM/WebLLM cost & usage metrics in AdminLTE alongside Prometheus samples, Jaeger traces, Mailpit SMTP, and strict PostgreSQL SPs."
                }
            ]
        },
        {
            "id": "chhabrafamily",
            "tab_title": "Chhabra Jain Family 3D Portal (Three.js Galaxy • BhatJi Voice AI • Vercel)",
            "title": "Chhabra Jain Family Genealogy & 3D Interactive Portal (chhabrafamily.vercel.app)",
            "badge": "Project #15 • Three.js 3D WebGL • 5-Language Voice AI (BhatJi) • Live Vercel Production",
            "is_office_work": False,
            "development_mode": "3D WebGL + Voice/Conversational AI + Full-Stack Heritage Platform",
            "live_url": "https://chhabrafamily.vercel.app/",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "3D Visualization", "value": "Three.js 3D Tree", "sub": "360° Galaxy + Heatmap Stars", "color": "text-info"},
                {"label": "Voice & AI Guide", "value": "BhatJi AI (5 Lang)", "sub": "Hindi, Marwari & English", "color": "text-success"},
                {"label": "Lineage & Maps", "value": "Relation Finder", "sub": "Harsoli & 10+ India Cities", "color": "text-warning"},
                {"label": "Security & Ops", "value": "Mobile OTP + Admin", "sub": "Superadmin Approval Flow", "color": "text-primary"}
            ],
            "tagline": "Interactive 3D family genealogy & community portal (छाबड़ा जैन परिवार वंशावली • 3D पोर्टल) deployed live on Vercel (chhabrafamily.vercel.app)—featuring a Three.js 360° 3D Family Galaxy tree, 5-language BhatJi conversational + Indian-voice AI concierge (Hindi, Rajasthani, Marwari, Hinglish, English), Member-to-Member relationship path finder, Google Maps ancestral village & city analytics, downloadable birthday celebration cards with Hindi Shayari, and Mobile OTP Superadmin approvals.",
            "summary": "Architected and deployed the Chhabra Jain Family 3D Portal (chhabrafamily.vercel.app), uniting Three.js (v0.160.0) WebGL 3D lineage visualization with multilingual conversational voice AI ('भाटजी AI / BhatJi Live'). Enables family members across 10+ Indian cities to explore interactive 3D star nodes filtered by family branches (Gopi Lal Ji, Ghessa Lal Ji, ancestral root CHB-01 Sugan Mal Ji), trace exact kinship paths between any two members ('रिश्ता खोजें / Trace Relation'), chat or speak with BhatJi AI in 5 regional & global language modes, browse bilingual EN/Hindi family directories and Google Maps geography centered around ancestral village Harsoli & Oral Mata Temple, generate downloadable birthday cards with Hindi Shayari and voice greetings, and manage member profiles via Mobile OTP login, prompt/voice relationship editing, and Superadmin approval workflows.",
            "highlights": [
                "Three.js (v0.160.0) 3D Family Galaxy & Interactive Tree: Drag 360°, zoom, tap glowing star nodes (with popularity heatmap), filter branches, and trace root-to-descendant lineage paths.",
                "5-Language Conversational & Voice AI ('भाटजी AI / BhatJi Live'): Supports Hindi, Rajasthani, Marwari, Hinglish, and English with live speech synthesis (आवाज़ ON) and microphone voice commands.",
                "Instant Kinship Pathfinder ('रिश्ता खोजें / Trace Relation'): Computes and highlights exact family relationships between any selected Member A and Member B.",
                "Generation Analytics, Google Maps & Bilingual Directory: Visualizes branch statistics and maps ancestral village Harsoli, Oral Mata Temple, Jaipur, Kishangarh, Bhilwara, Baran, and Silvassa.",
                "Birthday Cards, Hindi Shayari & Superadmin OTP Governance: Generates downloadable birthday celebration cards with Indian Voice wishes, Mobile OTP authentication, 3D profile photos, and Superadmin member approvals."
            ],
            "skills_explained": [
                {
                    "name": "Three.js (0.160.0) 3D WebGL Tree",
                    "badge": "Interactive 3D UI",
                    "icon": "bi-globe2",
                    "desc": "Renders an interactive 360° 3D family galaxy with branch filters, fullscreen zoom, and node popularity heatmaps."
                },
                {
                    "name": "BhatJi Voice & Multilingual AI",
                    "badge": "5-Language Voice AI",
                    "icon": "bi-mic-fill",
                    "desc": "Delivers real-time speech-enabled Q&A and voice-guided relationship management across Hindi, Rajasthani, Marwari, Hinglish, and English."
                },
                {
                    "name": "Kinship Trace & Bilingual Directory",
                    "badge": "Graph + Search",
                    "icon": "bi-diagram-3-fill",
                    "desc": "Traces exact Member A <-> Member B family relationships alongside sortable bilingual EN/Hindi genealogy tables."
                },
        {
            "name": "Mobile OTP, Maps & Celebration Cards",
            "badge": "Full-Stack Features",
            "icon": "bi-shield-check",
            "desc": "Combines Mobile OTP login with Superadmin approval queues, Google Maps heritage pins, and downloadable birthday greeting cards."
        }
        ]
        },
        {
            "id": "ai-kathputli",
            "tab_title": "AI Kathputli — Jaipur Heritage Edition (MediaPipe Vision • Ollama • DevFest Inspired)",
            "title": "AI Kathputli — Jaipur Heritage Edition (MediaPipe Hand Rigging + Ollama Theatre AI)",
            "badge": "Project #16 • Inspired by DevFest Jaipur 2026 • MediaPipe Vision + Ollama + Angular • Live Vercel",
            "is_office_work": False,
            "development_mode": "DevFest Jaipur 2026 Inspired Build (Multimodal Vision + Local Ollama + Spec-Driven Gemini CLI Concepts)",
            "live_url": "https://aikatputli.vercel.app/",
            "video_url": None,
            "presentation_url": None,
            "image_metrics": [
                {"label": "Vision & Gestures", "value": "MediaPipe 21-Pt", "sub": "3D Hand Landmarks + Physics", "color": "text-info"},
                {"label": "Theatre LLM Engine", "value": "Hardik AI + Ollama", "sub": "Folk Scripts & Live Pull", "color": "text-success"},
                {"label": "Voice & Culture", "value": "hi-IN Voice + Quiz", "sub": "Raja, Rani, Horseman & More", "color": "text-warning"},
                {"label": "Telemetry & Auth", "value": "PostgreSQL + JWT", "sub": "Director Admin & Logs", "color": "text-primary"}
            ],
            "tagline": "Post-DevFest Jaipur 2026 creation deployed live at aikatputli.vercel.app—transforming Rajasthan's iconic Kathputli art into an interactive AI-powered digital theatre using @mediapipe/tasks-vision 21-point webcam hand rigging, Canvas physics (spring damping & cloth swirl), local Ollama LLM script generation ('Hardik AI'), hi-IN Indian Voice synthesis, Digital Kathputli Museum, Jaipur cultural quizzes, and PostgreSQL inference logs.",
            "usage_guide": {
                "why_built": [
                    "Born directly after attending GDG DevFest Jaipur 2026 (where Rajasthani Kathputli mascots welcomed developers on stage) to turn Prompts, RAG, MCP, Spec-Driven Gemini CLI & Real-Time Multimodal Agent concepts into a working product.",
                    "Preserves Rajasthan's heritage Kathputli string-puppet craft digitally so anyone with a standard laptop/phone camera can perform and learn folk storytelling without physical wooden puppets or VR rigs."
                ],
                "use_cases": [
                    "Cultural EdTech & Museum Showcase: Interactive Digital Kathputli Museum + Jaipur heritage quizzes (e.g., Jantar Mantar) teaching visitors about Raja, Rani, Marwari Horseman & Snake Charmer puppet anatomy.",
                    "AI & Multimodal Computer Vision Demo: Live browser benchmark showing 21-point webcam hand landmarks driving spring-damped physics strings alongside local Ollama LLM inference.",
                    "Folk Script & Voice Theatre Prototyping: Instant AI Script-to-Theatre dialogue generator writing 50–100 word Rajasthani folk scenes narrated aloud with hi-IN Indian Voice synthesis."
                ],
                "how_to_use": [
                    {"step": "1. Open Live Stage & Pick Theme", "desc": "Visit https://aikatputli.vercel.app/ and pick a Royal Heritage theme (Jaipur Crimson, Saffron Marigold, or Udaipur Emerald) and toggle Spring Damping / Cloth Swirl physics."},
                    {"step": "2. Rig Puppet via Webcam or Anatomy Cards", "desc": "Grant webcam access for real-time 21-point MediaPipe Hand Landmarker string control (with automatic skeleton fallback), or tap Raja / Rani / Horseman / Snake Charmer to inspect joints."},
                    {"step": "3. Generate Folk Script & Hear Indian Voice", "desc": "Run Hardik AI Script-to-Theatre Ollama presets (Marwar royal court / Raja & Rani dialogue), speak via SpeechRecognition, and play narration with hi-IN Indian Voice."},
                    {"step": "4. Director Admin & Live Model Management", "desc": "Open Director Console (JWT Auth) to switch/pull local Ollama models (x-ollama-url), tune temperature, create Jaipur cultural quizzes, and watch PostgreSQL latency/gesture logs."}
                ],
                "tech_stack": [
                    "Angular + Tailwind Glassmorphism UI",
                    "@mediapipe/tasks-vision (0.10.21) 21-Pt Hand Landmarker",
                    "HTML5 Canvas Physics (Spring Damping & Cloth Swirl)",
                    "Hardik AI + Local Ollama Engine (/api/ollama/models & /pull)",
                    "Web SpeechRecognition + hi-IN Indian Voice TTS",
                    "PostgreSQL Inference & Gesture Telemetry Logs",
                    "JWT Director Console + Dynamic Cultural Quizzes",
                    "Vercel Edge Production Deployment"
                ]
            },
            "summary": "Immediately inspired by the DevFest Jaipur 2026 sessions on Prompts, RAG, MCP & Agents, Spec-Driven Gemini CLI, Real-Time Multimodal Agents, and Harness Engineering (plus the Rajasthani Kathputli mascots showcased on the DevFest stage), engineered AI Kathputli — Jaipur Heritage Edition (aikatputli.vercel.app). The Angular + Tailwind Jaipur Glassmorphism SPA combines real-time MediaPipe Hand Landmarker webcam tracking (@mediapipe/tasks-vision@0.10.21) with physics-driven virtual puppet rigging (Raja, Rani, Marwari Horseman, Snake Charmer), a live Ollama 'Hardik AI' script-to-theatre engine generating Rajasthani folk and Marwar royal court dialogues, SpeechRecognition + hi-IN Indian voice storytelling, interactive Jaipur cultural quizzes, Digital Kathputli Museum joint diagrams, and a Director Admin dashboard tracking live PostgreSQL gesture and Ollama inference telemetry.",
            "highlights": [
                "Born from DevFest Jaipur 2026 Learnings: Applied real-time multimodal agent patterns, spec-driven workflows, and DevFest Jaipur's Kathputli cultural mascot inspiration directly into a working production showcase.",
                "Real-Time Webcam Hand Gesture Puppet Rigging (@mediapipe/tasks-vision@0.10.21): Tracks 3D left/right hand landmarks to control virtual puppet strings (Crown, Borla, Wrists, Shoulders, Waist, Skirt Hem) with spring damping, cloth swirl physics, and skeleton fallback.",
                "Hardik AI Local Ollama Engine & Script-to-Theatre Stage: Switches local Ollama models, tunes temperature, pulls new models live, and generates 50–100 word Rajasthani folk theatre scripts for synchronized multi-puppet shows.",
                "Multilingual Speech & Royal Heritage Themes: Pairs Web SpeechRecognition and hi-IN Indian Voice TTS with selectable Jaipur Crimson, Saffron Marigold, and Udaipur Emerald themes.",
                "Digital Kathputli Museum, Jaipur Quizzes & Director Telemetry: Interactive puppet anatomy inspector, Jaipur cultural quizzes, JWT Director Console, and real-time PostgreSQL inference + latency stream."
            ],
            "skills_explained": [
                {
                    "name": "MediaPipe Vision & Canvas Physics",
                    "badge": "Multimodal CV Rig",
                    "icon": "bi-camera-video-fill",
                    "desc": "Tracks 21 3D hand landmarks in real time in the browser to drive spring-damped virtual puppet strings."
                },
                {
                    "name": "Hardik AI & Ollama Orchestration",
                    "badge": "AI Script-to-Theatre",
                    "icon": "bi-robot",
                    "desc": "Manages local Ollama models, live model pulling, prompt presets, and Rajasthani cultural dialogue synthesis."
                },
                {
                    "name": "hi-IN Voice & Speech Recognition",
                    "badge": "Voice-First Cultural UI",
                    "icon": "bi-mic-fill",
                    "desc": "Enables bilingual spoken prompts and Indian-accent hi-IN puppet narration on the live stage."
                },
                {
                    "name": "PostgreSQL Inference Logs & Quizzes",
                    "badge": "Admin Telemetry",
                    "icon": "bi-database-fill-check",
                    "desc": "Persists cultural quizzes, gesture telemetry, Ollama latency metrics, and Director admin configuration."
                },
                {
                    "name": "Angular + Jaipur Heritage Glassmorphism UI",
                    "badge": "3 Cultural Themes",
                    "icon": "bi-palette-fill",
                    "desc": "Delivering Jaipur Crimson, Saffron Marigold & Udaipur Emerald stages with responsive multi-puppet controls and joint diagrams."
                },
                {
                    "name": "JWT Director Console & Live Ollama Pull",
                    "badge": "Model Governance",
                    "icon": "bi-shield-lock-fill",
                    "desc": "Allows switching local models via x-ollama-url, pulling new weights, tuning temperature, and authoring Jaipur cultural quizzes."
                }
            ]
        }
    ],
    "agentic_team": [
        {"name": "Business Analyst Agent", "role": "Requirements & Domain Modeling"},
        {"name": "Product Manager Agent", "role": "Roadmap & User Stories"},
        {"name": "UI/UX Design Agent", "role": "Wireframing & Interface Spec"},
        {"name": "Frontend Developer Agent", "role": "Responsive UI & Components"},
        {"name": "Python Backend Developer Agent", "role": "REST/FastAPI & Business Logic"},
        {"name": "API Design Agent", "role": "OpenAPI Spec & Contract Validation"},
        {"name": "Database Architect Agent", "role": "Schema & Index Optimization"},
        {"name": "Database Migration Agent", "role": "DDL & DML Migration Scripts"},
        {"name": "Code Reviewer Agent", "role": "Static Analysis & Best Practices"},
        {"name": "Unit Test Generator Agent", "role": "Automated Test Suite Generation"},
        {"name": "QA & Automation Testing Agent", "role": "End-to-End Test Automation"},
        {"name": "Performance & Load Testing Agent", "role": "Benchmarking & Profiling"},
        {"name": "Security & Vulnerability Scanner Agent", "role": "SAST/DAST & OWASP Audit"},
        {"name": "DevOps CI/CD Agent", "role": "Pipeline Automation & Workflows"},
        {"name": "Cloud Infrastructure Agent", "role": "Terraform & Cloud Architecture"},
        {"name": "Deployment & Release Manager Agent", "role": "Zero-Downtime Releases"},
        {"name": "Site Reliability & Monitoring Agent", "role": "Metrics, Logs & Alerting"},
        {"name": "Technical Documentation Agent", "role": "API Docs & Knowledge Base"},
        {"name": "Project Orchestrator Agent", "role": "Multi-Agent Coordination"}
    ],
    "events": [
        {
            "title": "GDG DevFest Jaipur 2026 (15th Anniversary Edition)",
            "type": "Paid Onsite Tech Conference • GDG Jaipur",
            "badge": "🎟️ Paid Conference Attendee",
            "achievement": "Attended Paid Full-Day GDG DevFest Jaipur 2026 at Rajasthan International Center (RIC) — Built AI Kathputli (aikatputli.vercel.app) inspired by the Multimodal AI & Agentic Engineering sessions",
            "date": "Saturday, December 19, 2026 | 8:00 AM – 5:00 PM IST",
            "location": "Rajasthan International Center (RIC), Jhalana, Jaipur 302017",
            "organizer": "GDG Jaipur, GDG Cloud Jaipur & TFUG Jaipur (Hosts: Gaurav Kheterpal, Vikas Bajpai, Anukriti Bansal, Abhishek Jain)",
            "event_url": "https://gdg.community.dev/events/details/google-gdg-jaipur-presents-devfest-jaipur-2026/",
            "post_content": "Attended the 15th Anniversary DevFest Jaipur 2026 as a Paid Attendee at Rajasthan International Center (RIC)! Deep-dived into the complete full-day AI engineering track: Prompts, RAG, MCP & Agents, Spec-Driven Development with Gemini CLI, Real-Time Multimodal AI Agents with Gemini, Coding Agent Context Currency, Zero-Leakage Enterprise Agents, and Harness Engineering — then came back and created AI Kathputli (Jaipur Heritage Edition) combining webcam MediaPipe hand tracking, Ollama dialogue generation, and Jaipur heritage storytelling!",
            "images": [
                "images/devfest_jaipur_2026_1.jpg",
                "images/devfest_jaipur_2026_stage.jpg",
                "images/devfest_jaipur_2026_auditorium.jpg",
                "images/devfest_jaipur_2026_agenda.jpg",
                "images/devfest_jaipur_2026_swag.jpg",
                "images/devfest_jaipur_2026_standee.jpg",
                "images/devfest_jaipur_2026_namaste.jpg"
            ],
            "agenda": [
                {"time": "08:00 AM – 09:30 AM", "talk": "Registration and Breakfast", "speaker": "Check-in & Official DevFest Kit"},
                {"time": "09:30 AM – 10:00 AM", "talk": "Pre-Keynote and Quiz", "speaker": "Gaurav, Vikas, Anukriti, Abhishek"},
                {"time": "10:00 AM – 10:40 AM", "talk": "From Buzzwords to Blueprint: A Developer's Map to Prompts, RAG, MCP & Agents", "speaker": "Paras Thakur (Google)"},
                {"time": "10:40 AM – 11:20 AM", "talk": "Spec-Driven Development with Gemini CLI", "speaker": "Dhrumil Shah (GDE Flutter)"},
                {"time": "11:20 AM – 12:00 PM", "talk": "Beyond Chatbots: Building Real-Time Multimodal AI Agents with Gemini", "speaker": "Akshay Nandwana (GDE Android)"},
                {"time": "12:00 PM – 12:40 PM", "talk": "Build with Gemini 4: Hydrogen + Carbon", "speaker": "Diksha Rastogi (HP Inc)"},
                {"time": "02:00 PM – 02:40 PM", "talk": "Your AI Coding Agent Knows How to Code. Does It Know What's Current?", "speaker": "Ravi Rawal (Principal Engineer, OLX)"},
                {"time": "02:40 PM – 03:20 PM", "talk": "Your Agent Just Read the Salary Sheet: Shipping Enterprise Agents That Don't Leak", "speaker": "Sayed Imran (DevOps Engineer, Convin)"},
                {"time": "03:20 PM – 04:00 PM", "talk": "Beyond Prompt Engineering: Introduction to Harness Engineering", "speaker": "Divyanshu Bhati & Aditi Khandelwal"},
                {"time": "04:00 PM – 05:00 PM", "talk": "Closing Note, Swags Distribution, Tea & Networking", "speaker": "Sanjay, Vikas, Anukriti, Abhishek"}
            ],
            "learnings": [
                "Prompts -> RAG -> MCP -> Agents Blueprint (Paras Thakur): Clear architectural decision map for when to use prompt design, retrieval augmentation, Model Context Protocol tools, and stateful agent loops.",
                "Spec-Driven Development with Gemini CLI (Dhrumil Shah): Using structured specifications and Gemini CLI harnesses to drive deterministic AI code generation rather than ad-hoc prompting.",
                "Real-Time Multimodal Agents & Gemini 4 Hydrogen + Carbon (Akshay Nandwana & Diksha Rastogi): Designing ultra-low-latency voice, vision, and streaming AI agents beyond text chatbots.",
                "Zero-Leakage Enterprise Agents & Current Coding Context (Sayed Imran & Ravi Rawal): Enforcing strict tenant/RBAC boundaries so enterprise agents never leak salary/sensitive rows, paired with up-to-date library context.",
                "Harness Engineering (Divyanshu Bhati & Aditi Khandelwal): Building evaluation loops, guardrails, and execution harnesses around AI models—and immediately applying DevFest insights to build AI Kathputli (https://aikatputli.vercel.app/)."
            ]
        },
        {
            "title": "Claude Community Jaipur Meetup",
            "type": "Onsite / In-Person Event",
            "badge": "🏆 Top 5 Contest Winner",
            "achievement": "🏆 Top 5 Winner — Social Media Contest at Claude Community Jaipur Meetup Launch (Award presented on stage by Jason Sears, Origin Chicago)",
            "date": "Saturday, October 24, 2026 | 10:00 AM – 1:30 PM IST",
            "location": "JECRC Foundation, Jaipur, Rajasthan",
            "organizer": "Claude Community Jaipur in collaboration with Jaipur Data & AI Community (Sponsored by ORIGIN | Panellists: Jagmohan Rathore, Jobin Ephrem, Stuart Brown, Jaideep Singh, Arpit Bhargava | Award Presenter: Jason Sears - Engineering Lead, Origin Chicago)",
            "event_url": "https://luma.link/XxRFO63oFj",
            "ticket_url": "https://luma.link/rXSoj2F9sT",
            "map_url": "https://luma.link/7cBc9mWN8q",
            "linkedin_post": "https://www.linkedin.com/feed/update/urn:li:ugcPost:7519990052261625856/?openCollaboratorList=false",
            "post_content": "🏆 Honored to win the Social Media Contest (Top 5) at the Claude Community Jaipur Meetup launch! A huge thank you to Jason Sears (Origin) for presenting the award, and to everyone who engaged with my posts. Spent an electric Saturday morning at JECRC with 100+ builders discussing Enterprise Data and Agentic AI. My biggest takeaway? The future isn't humans vs. agents—it's humans WITH agents. The AI-native SDLC is already transforming how we plan, code, and deploy.",
            "images": [
                "images/claude_event_1.jpg",
                "images/claude_event_5.jpg",
                "images/claude_event_3.jpg",
                "images/claude_event_2.jpg",
                "images/claude_event_4.jpg",
                "images/claude_event_6.jpg"
            ],
            "learnings": [
                "🏆 Social Media Contest Winner (Top 5): Honored on stage with official Origin & Claude Community Jaipur award and swag kit presented directly by Jason Sears (Engineering Lead, Origin Chicago).",
                "Enterprise Data & Agentic AI: Engaged in deep technical sessions with 100+ builders on scaling enterprise workflows and navigating the transition from ad-hoc prompting to robust agentic architectures.",
                "The AI-Native SDLC (Humans WITH Agents): Explored the paradigm where autonomous agents collaborate with software engineers across planning, architecture, coding, unit testing, and deployment.",
                "Claude Code & Anthropic Model Context Protocol (MCP): Practical insights on MCP server architecture, prompt caching economics, and multi-agent systems from international engineering leaders."
            ]
        },
        {
            "title": "BrowserStack Testathon Jaipur 2026",
            "type": "Onsite Hackathon & Championship Competition",
            "is_champion": True,
            "rank": "1st Rank Champion",
            "prize": "$105 USD Prize Awarded by BrowserStack",
            "badge": "🥇 1st Rank Champion • $105 USD Prize",
            "achievement": "🏆 1st Rank Winner & Champion — Awarded 1st Prize of $105 USD from BrowserStack in Live 3-Hour Automation Hackathon",
            "date": "Saturday, September 5, 2026 | 10:00 AM IST onwards",
            "location": "Metacube Software Pvt. Ltd., Sitapura Industrial Area, Jaipur",
            "organizer": "BrowserStack Community Team – Jaipur (Hosted at Metacube Software Pvt. Ltd.)",
            "post_content": "Jaipur #Testathon, that's a wrap! 🚀 Huge congratulations to our winners who put their testing skills to the test and came out on top: 🥇 First Place: Rohit Jain, 🥈 Second Place: Satvik Choudhary, 🥉 Third Place: Bhomesh Razdan — BrowserStack Official Announcement",
            "images": [
                "images/browserstack_winner_announcement.jpg",
                "images/browserstack_reward_usd105.jpg"
            ],
            "learnings": [
                "🥇 1st Rank Champion (1st Prize of $105 USD): Secured the 1st Rank across all participating software engineers and QA professionals in Jaipur, winning the top cash prize of $105 USD awarded directly by BrowserStack.",
                "⚡ 3-Hour Live Hackathon & Bug Hunting: Built, documented, and executed a complete end-to-end automated test suite for an intentionally buggy live web application under strict 3-hour time constraints, maximizing defect discovery and assertion coverage.",
                "☁️ BrowserStack Cloud Test Suite: Mastered and deployed BrowserStack Automate (parallel cross-browser and real mobile device testing), BrowserStack Test Management, Test Companion, and Test Observability for automated failure and log analysis.",
                "🛠️ Framework & SDK Integration: Integrated automated Selenium/Playwright test scripts using BrowserStack SDK, configuring continuous test execution and publishing complete test suites to GitHub."
            ]
        },
        {
            "title": "UiPath Jaipur: Agentic Automation in Practice (Maestro Flow & Live Build)",
            "type": "Onsite / In-Person Event",
            "date": "Saturday, October 3, 2026 | 11:00 AM – 3:00 PM IST",
            "location": "Vanshiv Technologies, New Sanganer Road, Jaipur 302020",
            "organizer": "UiPath Community Jaipur Chapter (Host: Gaurav Kheterpal | Speakers: Umesh Dutt Sharma - AI Solutions Architect, Shashwat Raghuwanshi - Nagarro Senior Engineer, Aayushi Saxena)",
            "event_url": "https://community.uipath.com/events/details/uipath-jaipur-presents-agentic-automation-in-practice-maestro-flow-live-build-and-hands-on-lab-in-person-meetup/",
            "achievement": "🏆 Achieved 6th Rank in Live Technical Quiz & Received Official UiPath Swag Gift (Orange Multi-Cable Charger Set)",
            "images": [
                "images/uipath_speakers.jpg",
                "images/uipath_quiz_1.jpg",
                "images/uipath_quiz_2.jpg",
                "images/uipath_swag.jpg"
            ],
            "learnings": [
                "Agentic AI & Maestro Flow Orchestration: Built live and orchestrated Agentic AI workflows using UiPath Maestro Flow, Autopilot, and AI Agent Builder from an empty canvas to running execution.",
                "Hands-On Complaint Classifier Lab: Built a working AI-driven complaint intake & classification process with human-in-the-loop approval workflows.",
                "Real Enterprise Problem Solving: Mastered agentic vs rule-based architecture trade-offs, token economics, cost optimization at scale, and production observability logging."
            ]
        },

        {
            "title": "Microsoft Fabric & Data Community — AI & Unified Analytics",
            "type": "Community Learning & Credentials",
            "badge": "🎖️ Microsoft Community Badges",
            "achievement": "🎖️ Awarded Official Microsoft Fabric Community & Microsoft Data Community Member Badges",
            "date": "2026",
            "location": "Microsoft Community Hub / Virtual & In-Person Learning",
            "organizer": "Microsoft Fabric Community & Microsoft Data Community",
            "event_url": "https://community.fabric.microsoft.com/",
            "images": [
                "images/microsoft_fabric_community_badge.png",
                "images/microsoft_data_community_badge.png"
            ],
            "learnings": [
                "Microsoft Fabric Unified Analytics Platform: Explored Lakehouse architecture, Synapse Data Engineering, Data Factory pipelines, and OneLake multi-cloud SaaS data lakes.",
                "Real-Time Analytics & Power BI Direct Lake: Learned next-generation real-time intelligence, KQL event streaming, and Direct Lake mode for sub-second query performance over billions of rows.",
                "Active Microsoft Community Contributor: Recognized member in the official Microsoft Fabric Community and Microsoft Data Community, collaborating with data engineers and enterprise solutions architects."
            ]
        },
        {
            "title": "Cloud Coffee Connect — AI on AWS & Open Source",
            "type": "Onsite / In-Person Event",
            "date": "Saturday, September 19, 2026 | 10:00 AM – 1:00 PM IST",
            "location": "Pratham Software, Sitapura Industrial Area, Jaipur",
            "organizer": "AWS User Group Jaipur – Rajasthan",
            "learnings": [
                "AI Deployment on AWS: Learned practical strategies for deploying, optimizing, and scaling open-source LLMs and AI models on AWS infrastructure.",
                "AI/ML Architecture & Pipelines: Explored end-to-end open-source AI pipelines combined with AWS cloud services.",
                "Onsite Networking & Peer Learning: Engaged in live architectural discussions with cloud engineers, AI developers, and AWS community leaders in Jaipur."
            ]
        },
        {
            "title": "Atlassian × Tableau: Integrating Jira & Confluence with Tableau",
            "type": "Onsite / In-Person Event",
            "date": "Sunday, September 20, 2026 | 11:00 AM – 2:00 PM IST",
            "location": "Kundan Hall, The Fern Jaipur, Tonk Road, Jaipur",
            "organizer": "Atlassian Community Events – Jaipur",
            "learnings": [
                "Live Technical Integration (by Hemant Saini): Learned to architect and configure live connections between Jira Cloud, Confluence, and Tableau Server/Cloud using OAuth, SSO, and Personal Access Tokens (PATs).",
                "Embedding Metrics in Confluence: Mastered embedding live interactive Tableau dashboards directly into Confluence pages for real-time team visibility.",
                "Certification Pathways: Learned exam structures and preparation roadmaps for Atlassian Certification (Anamika Soni) and Tableau Certification (Tarun Gupta)."
            ]
        },
        {
            "title": "Agile Testing Alliance (ATA)",
            "type": "Onsite / In-Person Event",
            "date": "Saturday, September 26, 2026 | 10:00 AM – 2:00 PM IST",
            "registration_date": "Registered: August 28, 2026",
            "location": "Asymbl Technology - 1st floor, E-81 & 82, SL Marg, Lal Bahadur Nagar, Milap Nagar, Jaipur 302018",
            "map_url": "https://maps.app.goo.gl/U3gswhRJYYxN4H2f6?g_st=aw",
            "video_url": "rohit_ai_ata.mp4",
            "images": [
                "images/ata_1.jpg",
                "images/ata_2.jpg",
                "images/ata_3.jpg"
            ],
            "organizer": "Agile Testing Alliance (ATA)",
            "learnings": [
                "Agile QA & Quality Engineering: Learned modern agile testing methodologies, test automation standards, and continuous testing pipelines.",
                "Community Collaboration: Interacted and networked in-person with quality engineering leaders across the ATA Jaipur community."
            ]
        }
    ],
   "experience": [
        {
            "role": "Senior Software Developer",
            "company": "Data Ingenious Global Limited",
            "period": "April 2024 – Present",
            "details": [
                "Lead Developer for Board Dual-Stream & On-Demand Enterprise Portal — Architected major stack modernization: PHP 8.2.10 → 8.5.9, Laravel 8 → 13.39.0, and MariaDB 10.x → 12.3.3-MariaDB across 342 tables with 0.34ms latency.",
                "Spearheaded enterprise office work projects leveraging collaborative Human & Agentic Development methodologies.",
                "Architected full SDLC for a platform serving 100,000+ candidates.",
                "Engineered automated seat-allotment modules, cutting processing time by 40%.",
                "Implemented RBAC for 15+ user roles, achieving zero unauthorized access incidents.",
                "Deployed Ollama for AI code-assistance, reducing manual code-reviews by 30%.",
                "Integrated Gemini and Claude APIs into VS Code, reducing debugging time by 25%.",
                "Piloting Agentic AI workflows (n8n, LangChain) and .NET Core microservices."
            ]
        },
        {
            "role": "Software Developer",
            "company": "DevIT Solutions Pvt. Ltd.",
            "period": "February 2020 – April 2024",
            "details": [
                "Delivered large-scale government portals serving 50,000+ daily users in Rajasthan.",
                "Secured High Court/E-Court API integrations using AES encryption and tokens.",
                "Reduced Board result-generation time by 50% via optimized MySQL stored procedures.",
                "Built Paramedical Council seat-matrix algorithms with 99.9% accuracy.",
                "Designed Pentaho and Tableau BI dashboards for real-time reporting on 10+ KPIs.",
                "Managed full SDLC across Laravel, CakePHP, CodeIgniter, MySQL, and MSSQL."
            ]
        },
        {
            "role": "Software Developer",
            "company": "Akal Information Systems Ltd.",
            "period": "October 2017 – January 2020",
            "details": [
                "Developed enterprise web applications for government and corporate clients.",
                "Contributed to complex API integrations and database optimization projects.",
                "Collaborated with cross-functional teams to meet aggressive delivery timelines."
            ]
        },
        {
            "role": "Junior Software Developer",
            "company": "Vertex Plus Software Pvt. Ltd.",
            "period": "August 2016 – October 2017",
            "details": [
                "Built responsive web applications and client portals using PHP and Bootstrap.",
                "Gained foundational expertise in SOAP and REST API consumption."
            ]
        },
        {
            "role": "Junior Developer",
            "company": "On-Graph Technologies Pvt. Ltd.",
            "period": "December 2015 – August 2016",
            "details": [
                "Developed CMS-driven websites and community portals.",
                "Integrated SMS gateways and real-time notification systems."
            ]
        }
    ],
    "professional_services": [
        "Full-Stack Software Development",
        "AI Automation",
        "Agentic AI Development",
        "WebLLM & WebMCP Browser AI",
        "Python Development",
        "PHP and Laravel Development",
        ".NET Core API Development",
        "REST API Development",
        "RAG Applications",
        "LangChain and ChromaDB",
        "Business Process Automation"
    ],
    "service_pages": {
        "software-engineer-jaipur": {
            "slug": "software-engineer-jaipur",
            "title": "Software Engineer & Full-Stack Developer in Jaipur | Rohit Jain",
            "h1": "Software Engineer & Full-Stack Developer in Jaipur, Rajasthan",
            "meta_description": "Hire Rohit Jain, Senior Software Engineer and Full-Stack Developer in Jaipur, Rajasthan, India. 9+ years building PHP/Laravel, .NET Core, Python, and high-concurrency web platforms.",
            "badge": "Jaipur, Rajasthan • India & Global Remote",
            "summary": "Based in Jaipur, Rajasthan, India, Rohit Jain delivers end-to-end Full-Stack Software Development, REST API architecture, and legacy stack modernization for organizations across Jaipur, India, and international teams.",
            "focus_areas": [
                {
                    "heading": "Software Engineer in Jaipur",
                    "body": "With 9+ years of hands-on engineering in Jaipur across Data Ingenious Global Limited, DevIT Solutions, Akal Information Systems, Vertex Plus, and On-Graph Technologies, Rohit architects reliable enterprise platforms serving 100,000+ users."
                },
                {
                    "heading": "Full-Stack Developer in Jaipur",
                    "body": "Full lifecycle engineering spanning Angular SPAs, Bootstrap UI, .NET Core API Development, PHP 8.5.9 and Laravel 13.39.0 modernization, and sub-millisecond database tuning across MariaDB 12.3.3 and SQL Server stored procedures."
                },
                {
                    "heading": "REST API & Inter-Agency Systems",
                    "body": "Design and integration of secure REST and SOAP APIs with AES payload encryption, bearer token lifecycle management, role-based access control (RBAC), and multi-factor mobile OTP verification."
                }
            ],
            "services_included": [
                "Full-Stack Software Development",
                "PHP and Laravel Development",
                ".NET Core API Development",
                "REST API Development"
            ]
        },
        "python-ai-automation-india": {
            "slug": "python-ai-automation-india",
            "title": "Python Developer & AI Automation Developer in India | Rohit Jain",
            "h1": "Python Developer & AI Automation Developer in India",
            "meta_description": "Rohit Jain is a Python Developer and AI Automation Architect in Jaipur, India specializing in Business Process Automation, FastAPI/Flask backends, local LLMs, and REST APIs.",
            "badge": "India & Worldwide • Business Process Automation",
            "summary": "End-to-end Python Development, AI Automation, and Business Process Automation for teams in India and globally—turning manual email, reporting, and operational workflows into auditable, privacy-first pipelines.",
            "focus_areas": [
                {
                    "heading": "Python Developer in India",
                    "body": "Production Python systems using Flask, FastAPI, Pandas, PostgreSQL, and Dockerized cron pipelines—including live cloud portals and automated Excel/CSV reporting engines."
                },
                {
                    "heading": "AI Automation Developer in India",
                    "body": "Privacy-focused local LLM automation with Ollama and Llama running inside isolated Docker containers so sensitive enterprise emails, tickets, and documents never leave company infrastructure."
                },
                {
                    "heading": "Business Process Automation",
                    "body": "Automated email ingestion, structured JSON extraction, database persistence, and dashboard reporting that replace repetitive manual worksheet compilation and reduce operational bottlenecks."
                }
            ],
            "services_included": [
                "Python Development",
                "AI Automation",
                "Business Process Automation",
                "REST API Development"
            ]
        },
        "agentic-ai-rag-development": {
            "slug": "agentic-ai-rag-development",
            "title": "Agentic AI Developer & RAG Application Development | Rohit Jain",
            "h1": "Agentic AI Developer & RAG Application Development",
            "meta_description": "Agentic AI Development and RAG Application Development by Rohit Jain using LangGraph, LangChain, ChromaDB, Ollama, and Python for enterprise workflows in Jaipur, India, and worldwide.",
            "badge": "Agentic AI • LangChain & ChromaDB • RAG",
            "summary": "Custom Agentic AI Development and Retrieval-Augmented Generation (RAG) systems built with LangGraph, LangChain, ChromaDB, PostgreSQL, and local or cloud LLMs with human-in-the-loop reliability.",
            "focus_areas": [
                {
                    "heading": "Agentic AI Developer",
                    "body": "Stateful multi-step agentic workflows using LangGraph, validation fallbacks, and Human & Agentic SDLC practices—verified through real production projects and community leadership in Jaipur."
                },
                {
                    "heading": "RAG Application Development",
                    "body": "Document intelligence and private RAG pipelines combining structured relational databases with vector embeddings so teams can query internal policies, tickets, and knowledge bases accurately."
                },
                {
                    "heading": "LangChain and ChromaDB Integration",
                    "body": "Composable orchestration using LangChain, ChromaDB vector stores, FastAPI/Flask APIs, and local Ollama models or Gemini/Claude APIs tailored to security and budget requirements."
                }
            ],
            "services_included": [
                "Agentic AI Development",
                "RAG Applications",
                "LangChain and ChromaDB",
                "AI Automation"
            ]
        }
    }
}

user_data["learning_project"] = user_data["projects"][0]
user_data["faqs"] = user_data["help_center"]

# Compact, crisp metadata for multi-device project switcher cards (mobile dropdown + laptop explorer)
_PROJECT_CARD_META = {
    "support-task-dashboard": ("MailAI Task Automation", "Ollama • LangGraph • PostgreSQL", "🦙", "AI Automation", "ai"),
    "aimukeshajmera": ("Mukesh Ajmera LIC Portal", "Python • LIC MITRA AI • Live", "🛡️", "Live Production", "client"),
    "dual-stream-portal": ("Board Dual-Stream Portal", "PHP 8.5 • Laravel 13 • MariaDB 12", "🎓", "0.34ms Latency", "enterprise"),
    "ecourt-highcourt-gateway": ("E-Court & High Court API", "AES Crypto • REST/SOAP Gateway", "⚖️", "Gov Security", "enterprise"),
    "enterprise-grievance-portal": ("4-Tier Grievance Portal", ".NET Core • Angular • SQL Server", "🏛️", "Live Internal", "enterprise"),
    "rajmaster-ai": ("RajMaster AI (Chat & Audio)", "FastAPI • Postgres MCP • Angular", "🎙️", "Voice + RAG", "ai"),
    "finflow-nbfc-angular": ("FinFlow NBFC Client Plan", "Angular SPA • Firebase Demo", "🏦", "Live Demo URLs", "client"),
    "golang-laravel-performance-dashboard": ("Golang + Laravel Perf Dash", "Go Beta • PHP • Laravel", "⚡", "Go + Laravel", "enterprise"),
    "simpleecommerceai": ("SimpleCommerceAI", "LLM Learning • Commerce AI", "🛍️", "LLM Learning", "ai"),
    "sovereigncommerceai": ("SovereignCommerceAI", "Sovereign AI • E-Commerce", "🔐", "Sovereign AI", "ai"),
    "arpitportfolio": ("Arpit Jain Portfolio", "Responsive Web • Brand Hub", "👤", "Client Portfolio", "client"),
    "kidhardikactivity": ("KidHardikActivity (3–6 Yrs)", "Kids EdTech • Play & Learn", "🎨", "Kids Ages 3–6", "client"),
    "student-otr-portal": ("Jain's Student OTR & Admission", "Angular • WebGPU Photo AI • SSE", "🎓", "Agentic + Live", "ai"),
    "yatramind-ai": ("YatraMind AI Concierge (:4006)", "FastAPI • LangGraph • FastMCP • HITL", "✈️", "AI-Native Stack", "ai"),
    "chhabrafamily": ("Chhabra Family 3D Portal", "Three.js 3D • BhatJi Voice AI", "🌌", "Live 3D + Voice", "client"),
    "ai-kathputli": ("AI Kathputli (Jaipur Heritage)", "MediaPipe Vision • Ollama • DevFest", "🎭", "DevFest Idea", "ai"),
}
for _proj in user_data["projects"]:
    _st, _ss, _ic, _ct, _fg = _PROJECT_CARD_META.get(
        _proj["id"],
        (_proj.get("tab_title", _proj["title"])[:30], "Enterprise Solution", "🚀", "Project", "enterprise"),
    )
    _proj.setdefault("short_title", _st)
    _proj.setdefault("stack_summary", _ss)
    _proj.setdefault("project_icon", _ic)
    _proj.setdefault("category_tag", _ct)
    _proj.setdefault("filter_group", _fg)

# Initialize local PostgreSQL schema & id=1 Super Admin on startup when available
try:
    db.init_db_and_seed(user_data)
except Exception:
    pass


def login_required(view_func):
    @functools.wraps(view_func)
    def wrapped(*args, **kwargs):
        uid = session.get("user_id")
        if not uid:
            return redirect(url_for("login", next=request.path))
        user = db.get_user_by_id(int(uid))
        if not user or not user.get("is_active"):
            session.clear()
            flash("Your session expired or user is inactive. Please sign in again.", "warning")
            return redirect(url_for("login"))
        g.current_user = user
        return view_func(*args, **kwargs)
    return wrapped


def admin_required(view_func):
    @functools.wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if g.current_user.get("role") not in ("super_admin", "admin"):
            abort(403)
        return view_func(*args, **kwargs)
    return wrapped


def super_admin_required(view_func):
    @functools.wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if g.current_user.get("role") != "super_admin":
            abort(403)
        return view_func(*args, **kwargs)
    return wrapped

AGENTIC_CODE_PILLARS = [
    {
        "title": "Spec-Driven Agentic Coding",
        "detail": "Architects and ships full-stack features end-to-end using Google DeepMind Antigravity, Gemini CLI, Anthropic Claude Code, and Harness Engineering with automated test loops and verification.",
    },
    {
        "title": "Multi-Agent Graph & MCP Tool Execution",
        "detail": "Builds stateful LangGraph + FastMCP tool servers (server.py) and live browser WebMCP tools paired with Local-First Ollama & client WebGPU WebLLM inference.",
    },
    {
        "title": "Human-in-the-Loop (HITL) & Atomic Guardrails",
        "detail": "Implements strict approval gates, atomic database commits (sp_approve_hitl_swap_atomic), zero-price/grounded RAG guardrails, and per-model FinOps token telemetry.",
    },
    {
        "title": "Polyglot Agentic Code Delivery",
        "detail": "Ships production agentic workflows across Python (FastAPI/Flask), .NET Core, Angular 18+, PHP 8.5 / Laravel 13, Golang, SQL Server Stored Procedures, PostgreSQL & MariaDB 12.3.",
    },
]


def _build_ai_resume_context(u: Dict[str, Any]) -> Dict[str, Any]:
    """Build compact, complete site context for the AI Resume Generator & /ai-resume route."""
    compact_projects = [
        {
            "id": p.get("id", ""),
            "title": p.get("title", ""),
            "short_title": p.get("short_title", "") or p.get("title", ""),
            "tagline": p.get("tagline", ""),
            "summary": p.get("summary", ""),
            "stack_summary": p.get("stack_summary", ""),
            "category_tag": p.get("category_tag", ""),
            "filter_group": p.get("filter_group", ""),
            "highlights": list(p.get("highlights") or [])[:3],
        }
        for p in (u.get("projects") or [])
    ]
    compact_events = [
        {
            "title": ev.get("title", ""),
            "date": ev.get("date", ""),
            "badge": ev.get("badge", ""),
        }
        for ev in (u.get("events") or [])
    ]
    return {
        "header": u.get("header") or {},
        "summary": u.get("summary", ""),
        "stats": list(u.get("stats") or []),
        "agentic_code_pillars": AGENTIC_CODE_PILLARS,
        "services": list(u.get("services") or []),
        "professional_services": list(u.get("professional_services") or []),
        "projects": compact_projects,
        "experience": list(u.get("experience") or []),
        "skills": u.get("skills") or {},
        "events": compact_events,
        "agentic_team": list(u.get("agentic_team") or []),
    }


@app.route('/')
def index():
    # Renders the main resume and portfolio portal
    return render_template('index.html', user=user_data, ai_resume_ctx=_build_ai_resume_context(user_data))


@app.route('/ai-resume')
def ai_resume_page():
    focus_mode = (request.args.get("focus") or "all").strip().lower()
    if focus_mode not in ("all", "ai_job", "ai_service", "consulting"):
        focus_mode = "all"
    target_role = (request.args.get("target") or "").strip()[:120]
    autoprint = request.args.get("autoprint") == "1"
    return render_template(
        'ai_resume.html',
        resume_data=_build_ai_resume_context(user_data),
        focus_mode=focus_mode,
        target_role=target_role,
        autoprint=autoprint,
    )

@app.route('/services')
def services_page():
    return render_template('landing.html', user=user_data, page_type='services')

@app.route('/services/<slug>')
def service_detail_page(slug):
    page = user_data["service_pages"].get(slug)
    if not page:
        abort(404)
    return render_template('landing.html', user=user_data, page_type='service_detail', service_page=page)

@app.route('/projects')
def projects_page():
    return render_template('landing.html', user=user_data, page_type='projects')

@app.route('/contact')
def contact_page():
    return render_template('landing.html', user=user_data, page_type='contact')

@app.route('/client-ai-support')
def client_ai_support():
    # Chromium disables navigator.gpu (WebGPU) on plain HTTP LAN IPs (e.g. 172.18.x.x:5000).
    # Detect whether a plain-HTTP LAN request originated from this same host machine so the client
    # can safely switch to http://localhost:<port>/client-ai-support without HTTP 302 aborts.
    same_host_lan = False
    if (
        not os.getenv("VERCEL")
        and not request.is_secure
        and request.headers.get("X-Forwarded-Proto", "").lower() != "https"
        and request.args.get("no_redirect") != "1"
    ):
        raw_host = (request.host or "").strip()
        host_only = raw_host.split(":", 1)[0].lower() if ":" in raw_host and not raw_host.startswith("[") else raw_host.lower()
        if host_only not in {"localhost", "127.0.0.1", "[::1]", "::1"}:
            remote_ip = (request.remote_addr or "").split("%", 1)[0].strip()
            try:
                import socket
                local_ips = {"127.0.0.1", "::1"}
                for info in socket.getaddrinfo(socket.gethostname(), None):
                    local_ips.add(info[4][0].split("%", 1)[0])
            except Exception:
                local_ips = {"127.0.0.1", "::1"}
            same_host_lan = remote_ip in local_ips

    webllm_settings = db.get_webllm_settings()
    profile_chunks = build_knowledge_chunks(user_data)
    return render_template(
        'client_ai_support.html',
        user=user_data,
        webllm_settings=webllm_settings,
        profile_chunks=profile_chunks,
        same_host_lan=same_host_lan,
    )

@app.route('/images/<path:filename>')
def serve_images(filename):
    if filename.lower().endswith('.webp'):
        return send_from_directory('static/images', filename, mimetype='image/webp')
    return send_from_directory('static/images', filename)

@app.route('/googleZyFQCQo56hpbXwchfRdBF2OQ55EXuYsuCZymmKMbIwI.html')
def google_verification():
    return send_from_directory('static', 'googleZyFQCQo56hpbXwchfRdBF2OQ55EXuYsuCZymmKMbIwI.html')

@app.route('/robots.txt')
def robots():
    return send_from_directory('static', 'robots.txt')

@app.route('/og-image.jpg')
def og_image():
    return send_from_directory('static', 'og-image.jpg')

@app.route('/sitemap.xml')
def sitemap():
    return send_from_directory('static', 'sitemap.xml')

@app.route('/llms.txt')
@app.route('/.well-known/llms.txt')
def llms():
    return send_from_directory('static', 'llms.txt')

@app.route('/llms-full.txt')
@app.route('/.well-known/llms-full.txt')
def llms_full():
    return send_from_directory('static', 'llms-full.txt')

@app.route('/resume')
@app.route('/resume.pdf')
@app.route('/Resume_Original_Rohit_Jain.pdf')
@app.route('/download-cv')
def resume_file():
    return send_from_directory('static', 'Resume_Original_Rohit_Jain.pdf', mimetype='application/pdf')

@app.route('/presentation.pdf')
@app.route('/Enterprise_AI_Task_Automation_Executive_Presentation.pdf')
def presentation_pdf_file():
    return send_from_directory('static', 'Enterprise_AI_Task_Automation_Executive_Presentation.pdf', mimetype='application/pdf')

@app.route('/presentation.pptx')
@app.route('/Enterprise_AI_Task_Automation_Executive_Presentation.pptx')
def presentation_pptx_file():
    return send_from_directory('static', 'Enterprise_AI_Task_Automation_Executive_Presentation.pptx', mimetype='application/vnd.openxmlformats-officedocument.presentationml.presentation')

@app.route('/static/<path:filename>')
def serve_static(filename):
    if filename.lower().endswith('.webp'):
        return send_from_directory('static', filename, mimetype='image/webp')
    return send_from_directory('static', filename)

@app.route('/presentation')
def presentation():
    return redirect("https://view.officeapps.live.com/op/view.aspx?src=https%3A%2F%2Frohitjain-resume.vercel.app%2Fstatic%2FEnterprise_AI_Task_Automation_Executive_Presentation.pptx")

@app.route('/api/chat/status', methods=['GET'])
def chat_status():
    return jsonify({
        "status": "online",
        "ai_llm_model_name": "AskRohit",
        "environment": "local" if _is_local_ollama_mode() else "production",
        "ollama_configured": _is_local_ollama_mode(),
        "ollama_model": os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        "huggingface_configured": bool(os.getenv("HF_TOKEN", "").strip()),
        "huggingface_model": os.getenv("HF_MODEL", "meta-llama/Llama-3.2-3B-Instruct"),
        "features": ["askrohit-llm", "agentic-rag", "multimodel", "multimodal-attachments", "unified-text-audio", "no-price-discussion"]
    })

def _request_client_ip() -> str:
    xff = (request.headers.get("X-Forwarded-For") or "").strip()
    if xff:
        return xff.split(",")[0].strip()[:64]
    return (request.remote_addr or "").strip()[:64]


def _extract_last_user_turn(messages: list) -> tuple:
    for m in reversed(messages or []):
        if isinstance(m, dict) and m.get("role") == "user":
            return (m.get("content") or "").strip(), (m.get("source") or "text").strip()
    return "", "text"


@app.route('/api/chat', methods=['POST'])
def api_chat():
    try:
        payload = request.get_json(silent=True) or {}
        messages = payload.get("messages")
        if not isinstance(messages, list):
            single_msg = (payload.get("message") or "").strip()
            messages = [{"role": "user", "content": single_msg}] if single_msg else []

        preferred_model = str(payload.get("model") or "auto")
        attachments = payload.get("attachments") or []
        if not isinstance(attachments, list):
            attachments = []

        result = generate_chat_reply(
            messages=messages,
            user_data=user_data,
            preferred_model=preferred_model,
            attachments=attachments,
        )

        last_user_msg, src_mode = _extract_last_user_turn(messages)
        if attachments:
            src_mode = f"{src_mode}+attachment"
        provider = str(result.get("provider") or "")
        comm_status = (
            "blocked_pricing"
            if result.get("blocked_pricing")
            else ("fallback" if provider in ("fallback", "agentic-rag") else "success")
        )
        if last_user_msg or attachments:
            try:
                db.log_chat_communication(
                    channel="ollama_llm",
                    user_message=last_user_msg or f"[{len(attachments)} attachment(s)]",
                    assistant_reply=str(result.get("reply") or ""),
                    provider=provider,
                    model_name=str(result.get("model") or ""),
                    source_mode=src_mode,
                    status=comm_status,
                    latency_ms=int(result.get("latency_ms") or 0),
                    prompt_tokens=int(result.get("prompt_tokens") or 0),
                    completion_tokens=int(result.get("completion_tokens") or 0),
                    total_tokens=int(result.get("total_tokens") or 0),
                    session_id=str(payload.get("session_id") or ""),
                    visitor_token=str(payload.get("visitor_token") or ""),
                    metadata={
                        "environment": result.get("environment"),
                        "preferred_model": preferred_model,
                        "token_source": result.get("token_source") or "estimated",
                        "attachments": [a.get("name") for a in attachments if isinstance(a, dict) and a.get("name")],
                        "steps_count": len(result.get("steps") or []),
                    },
                    client_ip=_request_client_ip(),
                    user_agent=(request.headers.get("User-Agent") or "")[:255],
                )
            except Exception:
                pass

        if payload.get("stream"):
            def generate_sse():
                reply = result.get("reply", "")
                words = reply.split(" ")
                for i in range(0, len(words), 4):
                    chunk = " ".join(words[i:i+4]) + (" " if i + 4 < len(words) else "")
                    yield f"data: {json.dumps({'delta': chunk})}\n\n"
                meta = {k: v for k, v in result.items() if k != "reply"}
                yield f"data: {json.dumps({'done': True, **meta})}\n\n"
            return Response(stream_with_context(generate_sse()), mimetype="text/event-stream")

        return jsonify(result), 200
    except Exception:
        return jsonify({
            "reply": (
                "I ran into a temporary connection hiccup while processing that. "
                "Please reach out to me directly via Call / WhatsApp at +91 89469 19241 "
                "or email engrohitjain5@gmail.com."
            ),
            "provider": "fallback",
            "model": "error-safe-fallback",
            "steps": [{"step": "Fallback Guard", "detail": "Returned safe contact fallback on unexpected error."}],
        }), 200


@app.route('/api/chat/log-client', methods=['POST'])
def api_chat_log_client():
    """Log client-side WebLLM interactions (Chat Support & Upload Resume WebLLM) non-blockingly."""
    payload = request.get_json(silent=True)
    if payload is None and request.data:
        try:
            payload = json.loads(request.data.decode("utf-8"))
        except Exception:
            payload = {}
    payload = payload or {}

    channel = (payload.get("channel") or "webllm_chat_support").strip().lower()
    if channel not in ("webllm_chat_support", "webllm_upload_resume"):
        channel = "webllm_chat_support"

    user_message = (payload.get("user_message") or "").strip()
    assistant_reply = (payload.get("assistant_reply") or "").strip()
    if not user_message and not assistant_reply:
        return jsonify({"ok": False, "error": "Empty log payload."}), 400

    meta = payload.get("metadata")
    if not isinstance(meta, dict):
        meta = {}

    try:
        p_tok = _safe_int(payload.get("prompt_tokens"), 0, 0, 5_000_000)
        c_tok = _safe_int(payload.get("completion_tokens"), 0, 0, 5_000_000)
        t_tok = _safe_int(payload.get("total_tokens"), 0, 0, 10_000_000)
        log_id = db.log_chat_communication(
            channel=channel,
            user_message=user_message,
            assistant_reply=assistant_reply,
            provider=(payload.get("provider") or "webllm").strip(),
            model_name=(payload.get("model_name") or "").strip(),
            source_mode=(payload.get("source_mode") or "text").strip(),
            status=(payload.get("status") or "success").strip(),
            latency_ms=_safe_int(payload.get("latency_ms"), 0, 0, 600_000),
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            total_tokens=t_tok,
            session_id=(payload.get("session_id") or "").strip(),
            visitor_token=(payload.get("visitor_token") or "").strip(),
            metadata=meta,
            client_ip=_request_client_ip(),
            user_agent=(request.headers.get("User-Agent") or "")[:255],
        )
        return jsonify({"ok": True, "id": log_id}), 200
    except Exception:
        return jsonify({"ok": False}), 200

@app.route('/api/db/health', methods=['GET'])
def db_health():
    health = db.get_db_health()
    return jsonify(health), (200 if health.get("connected") else 503)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get("user_id"):
        existing = db.get_user_by_id(int(session["user_id"]))
        if existing and existing.get("is_active"):
            return redirect(url_for("admin_resumes"))

    error = None
    if request.method == 'POST':
        identifier = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        try:
            user = db.authenticate_user(identifier, password)
        except Exception as exc:
            error = f"Database connection error: {exc}"
            user = None

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            try:
                db.log_admin_action(user["id"], user["username"], "LOGIN", f"Signed in as {user['role']} (id={user['id']})")
            except Exception:
                pass
            next_url = request.args.get("next") or request.form.get("next") or ""
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("admin_resumes"))
        elif not error:
            error = "Invalid username/email or password."

    return render_template("login.html", error=error, db_health=db.get_db_health(), next_url=request.args.get("next", ""))


@app.route('/logout')
def logout():
    uid = session.get("user_id")
    uname = session.get("username", "")
    if uid:
        try:
            db.log_admin_action(int(uid), uname, "LOGOUT", "User logged out")
        except Exception:
            pass
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("login"))


@app.route('/admin')
@admin_required
def admin_root():
    return redirect(url_for("admin_resumes"))


PER_PAGE_OPTIONS = (5, 10, 25, 50)


def _safe_int(val, default: int, low: int, high: int) -> int:
    try:
        num = int(val)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, num))


def _parse_pagination_args(prefix: str, default_per_page: int = 10) -> tuple:
    page = _safe_int(request.args.get(f"{prefix}_page"), 1, 1, 100000)
    per_page = _safe_int(request.args.get(f"{prefix}_per_page"), default_per_page, 5, 100)
    return page, per_page


def _parse_sort_args(prefix: str, allowed_keys: set, default_sort: str = "id", default_dir: str = "desc") -> tuple:
    sort_by = (request.args.get(f"{prefix}_sort") or default_sort).strip().lower()
    if sort_by not in allowed_keys:
        sort_by = default_sort
    sort_dir = (request.args.get(f"{prefix}_dir") or default_dir).strip().lower()
    if sort_dir not in ("asc", "desc"):
        sort_dir = default_dir
    return sort_by, sort_dir


def _build_page_range(current_page: int, total_pages: int, window: int = 2) -> list:
    """Return page numbers with None representing an ellipsis gap."""
    if total_pages <= 1:
        return [1]
    pages = sorted({
        1,
        total_pages,
        *range(max(1, current_page - window), min(total_pages, current_page + window) + 1),
    })
    result = []
    prev = None
    for p in pages:
        if prev is not None and p - prev > 1:
            result.append(None)
        result.append(p)
        prev = p
    return result


def _empty_pagination(per_page: int = 10) -> dict:
    return {
        "items": [],
        "page": 1,
        "per_page": per_page,
        "total": 0,
        "total_pages": 1,
        "has_prev": False,
        "has_next": False,
        "start_idx": 0,
        "end_idx": 0,
        "pages": [1],
    }


def _build_excel_workbook(
    sheet_title: str,
    headers: list,
    data_rows: list,
    col_widths: list,
    meta_rows: list,
) -> io.BytesIO:
    """Build a styled Excel workbook with a primary data sheet and metadata sheet."""
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title

    header_fill = PatternFill(start_color="0C2340", end_color="0C2340", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Calibri", size=10, color="0F172A")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.append(headers)
    ws.row_dimensions[1].height = 24
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = thin_border

    for row in data_rows:
        ws.append(row)

    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=row_idx, column=col_idx)
            c.font = cell_font
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = thin_border

    for idx, width in enumerate(col_widths, start=1):
        col_letter = ws.cell(row=1, column=idx).column_letter
        ws.column_dimensions[col_letter].width = width

    ws.freeze_panes = "A2"

    meta_ws = wb.create_sheet("Export Metadata")
    meta_ws.append(["Field", "Value"])
    for col_idx in (1, 2):
        c = meta_ws.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = thin_border
    for mr in meta_rows:
        meta_ws.append(list(mr))
    for row_idx in range(2, meta_ws.max_row + 1):
        for col_idx in (1, 2):
            c = meta_ws.cell(row=row_idx, column=col_idx)
            c.font = cell_font
            c.border = thin_border
    meta_ws.column_dimensions["A"].width = 28
    meta_ws.column_dimensions["B"].width = 45

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def _send_excel_response(output: io.BytesIO, filename_prefix: str):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"rohitjain_{filename_prefix}_{ts}.xlsx",
    )


@app.route('/admin/resumes', methods=['GET'])
@admin_required
def admin_resumes():
    q = (request.args.get("q") or "").strip()
    status_filter = (request.args.get("status") or "all").strip().lower()
    source_filter = (request.args.get("source") or "all").strip().lower()
    pdf_filter = (request.args.get("has_pdf") or "all").strip().lower()
    log_action_filter = (request.args.get("log_action") or "all").strip()
    max_text_len = _safe_int(request.args.get("max_len"), 45, 20, 200)

    r_sort, r_dir = _parse_sort_args(
        "r",
        {"id", "full_name", "professional_title", "email", "location", "years_experience", "status", "source", "created_at"},
        default_sort="id",
        default_dir="desc",
    )
    r_page, r_per_page = _parse_pagination_args("resumes")
    resumes_pag = db.list_resumes_paginated(
        search_q=q,
        status_filter=status_filter,
        source_filter=source_filter,
        pdf_filter=pdf_filter,
        sort_by=r_sort,
        sort_dir=r_dir,
        page=r_page,
        per_page=r_per_page,
    )
    resumes_pag["pages"] = _build_page_range(resumes_pag["page"], resumes_pag["total_pages"])

    is_super_admin = g.current_user.get("role") == "super_admin"
    u_sort, u_dir = _parse_sort_args("u", {"id", "username", "email", "role", "last_login_at"}, default_sort="id", default_dir="desc")
    l_sort, l_dir = _parse_sort_args("l", {"id", "created_at", "username", "action"}, default_sort="id", default_dir="desc")
    if is_super_admin:
        u_page, u_per_page = _parse_pagination_args("users")
        users_pag = db.list_users_paginated(page=u_page, per_page=u_per_page, sort_by=u_sort, sort_dir=u_dir)
        users_pag["pages"] = _build_page_range(users_pag["page"], users_pag["total_pages"])

        l_page, l_per_page = _parse_pagination_args("logs")
        logs_pag = db.list_audit_logs_paginated(
            page=l_page,
            per_page=l_per_page,
            action_filter=log_action_filter,
            sort_by=l_sort,
            sort_dir=l_dir,
        )
        logs_pag["pages"] = _build_page_range(logs_pag["page"], logs_pag["total_pages"])
        audit_actions = db.list_audit_log_actions()
    else:
        users_pag = _empty_pagination()
        logs_pag = _empty_pagination()
        audit_actions = []

    health = db.get_db_health()
    resume_sources = db.list_resume_sources()
    webllm_settings = db.get_webllm_settings()
    resume_webllm_settings = db.get_resume_webllm_settings()
    comms_summary: Dict[str, Any] = {}
    if is_super_admin:
        try:
            comms_summary = db.get_chat_communications_summary()
        except Exception:
            comms_summary = {}

    base_args = {
        "q": q or None,
        "status": status_filter if status_filter != "all" else None,
        "source": source_filter if source_filter != "all" else None,
        "has_pdf": pdf_filter if pdf_filter != "all" else None,
        "max_len": max_text_len if max_text_len != 45 else None,
        "r_sort": r_sort,
        "r_dir": r_dir,
        "resumes_page": resumes_pag["page"],
        "resumes_per_page": resumes_pag["per_page"],
    }
    if is_super_admin:
        base_args.update({
            "log_action": log_action_filter if log_action_filter != "all" else None,
            "u_sort": u_sort,
            "u_dir": u_dir,
            "l_sort": l_sort,
            "l_dir": l_dir,
            "users_page": users_pag["page"],
            "users_per_page": users_pag["per_page"],
            "logs_page": logs_pag["page"],
            "logs_per_page": logs_pag["per_page"],
        })

    def page_url(_anchor=None, **overrides):
        merged = {**base_args, **overrides}
        cleaned = {k: v for k, v in merged.items() if v not in ("", None)}
        if _anchor:
            cleaned["_anchor"] = _anchor
        return url_for("admin_resumes", **cleaned)

    def sort_url(prefix: str, col_key: str, default_dir: str = "desc", _anchor=None):
        cur_map = {"r": (r_sort, r_dir, "resumes_page"), "u": (u_sort, u_dir, "users_page"), "l": (l_sort, l_dir, "logs_page")}
        cur_sort, cur_dir, page_key = cur_map[prefix]
        next_dir = ("asc" if cur_dir == "desc" else "desc") if cur_sort == col_key else default_dir
        return page_url(_anchor=_anchor, **{f"{prefix}_sort": col_key, f"{prefix}_dir": next_dir, page_key: 1})

    return render_template(
        "admin_resumes.html",
        current_user=g.current_user,
        resumes=resumes_pag["items"],
        resumes_pag=resumes_pag,
        users_list=users_pag["items"],
        users_pag=users_pag,
        audit_logs=logs_pag["items"],
        logs_pag=logs_pag,
        per_page_options=PER_PAGE_OPTIONS,
        page_url=page_url,
        sort_url=sort_url,
        db_health=health,
        webllm_settings=webllm_settings,
        resume_webllm_settings=resume_webllm_settings,
        search_q=q,
        status_filter=status_filter,
        source_filter=source_filter,
        pdf_filter=pdf_filter,
        resume_sources=resume_sources,
        log_action_filter=log_action_filter,
        audit_actions=audit_actions,
        r_sort=r_sort,
        r_dir=r_dir,
        u_sort=u_sort,
        u_dir=u_dir,
        l_sort=l_sort,
        l_dir=l_dir,
        max_text_len=max_text_len,
        comms_summary=comms_summary,
    )


def _save_webllm_settings_form(setting_id: int, action_name: str, label: str, anchor: str):
    try:
        saved = db.update_webllm_settings(request.form, updated_by=g.current_user["username"], setting_id=setting_id)
        db.log_admin_action(
            g.current_user["id"],
            g.current_user["username"],
            action_name,
            (
                f"model={saved['model_id']}, temp={saved['temperature']}, "
                f"max_tokens={saved['max_tokens']}, top_p={saved['top_p']}, "
                f"flag={saved['enable_profile_rag']}"
            ),
        )
        flash(
            f"{label} saved (Model: {saved['model_id']}, Temp: {saved['temperature']}, Max Tokens: {saved['max_tokens']}).",
            "success",
        )
    except Exception as exc:
        flash(f"Failed to update {label}: {exc}", "danger")
    return redirect(url_for("admin_resumes", _anchor=anchor))


@app.route('/admin/webllm-settings', methods=['POST'])
@admin_required
def admin_webllm_settings():
    return _save_webllm_settings_form(1, "UPDATE_WEBLLM_SETTINGS", "WebLLM Chat settings", "webllm-chat-section")


@app.route('/admin/resume-webllm-settings', methods=['POST'])
@admin_required
def admin_resume_webllm_settings():
    return _save_webllm_settings_form(
        2,
        "UPDATE_RESUME_WEBLLM_SETTINGS",
        "Resume Upload WebLLM settings",
        "resume-webllm-section",
    )


def _make_resume_update_token(resume_id: int) -> str:
    secret = str(app.secret_key).encode("utf-8")
    msg = f"widget-resume-update:{resume_id}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def _verify_resume_update_token(resume_id: int, token: str) -> bool:
    if not token:
        return False
    expected = _make_resume_update_token(resume_id)
    return hmac.compare_digest(expected, str(token).strip())


def _serialize_resume_record(rec: dict) -> dict:
    out = dict(rec)
    for dt_key in ("created_at", "updated_at"):
        if out.get(dt_key) is not None and hasattr(out[dt_key], "isoformat"):
            out[dt_key] = out[dt_key].isoformat()
    return out


@app.route('/api/resume-widget/config', methods=['GET'])
def api_resume_widget_config():
    cfg = db.get_resume_webllm_settings()
    return jsonify({
        "model_id": cfg["model_id"],
        "temperature": cfg["temperature"],
        "top_p": cfg["top_p"],
        "max_tokens": cfg["max_tokens"],
        "repetition_penalty": cfg["repetition_penalty"],
        "approx_asset_size_label": cfg["approx_asset_size_label"],
        "system_prompt": cfg["system_prompt"],
        "allow_fallback": bool(cfg.get("enable_profile_rag", True)),
    }), 200


@app.route('/api/resumes/extract-text', methods=['POST'])
def api_resumes_extract_text():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return jsonify({"ok": False, "error": "Please select a resume file to upload."}), 400
    raw_bytes = uploaded.read(5 * 1024 * 1024 + 1)
    if len(raw_bytes) > 5 * 1024 * 1024:
        return jsonify({"ok": False, "error": "File size exceeds 5 MB limit."}), 400

    text = extract_text_from_uploaded_file(uploaded.filename, raw_bytes)
    if not text or len(text.strip()) < 25:
        return jsonify({
            "ok": False,
            "invalid_resume": True,
            "error": "Rohit AI Agent: This is not a valid resume. Could not extract readable resume text from the file.",
        }), 400
    return jsonify({"ok": True, "filename": uploaded.filename, "text": text[:12000]}), 200


@app.route('/api/resumes/ai-parse', methods=['POST'])
def api_resumes_ai_parse():
    payload = request.get_json(silent=True) or {}
    resume_text = (payload.get("resume_text") or "").strip()
    cfg = db.get_resume_webllm_settings()
    if not cfg.get("enable_profile_rag", True):
        return jsonify({
            "ok": False,
            "error": "Rohit AI Agent: Server fallback parser is disabled in Admin WebLLM settings. Please run in a WebGPU-enabled browser.",
        }), 400

    result = parse_resume_text_with_ai(
        resume_text=resume_text,
        system_prompt=cfg.get("system_prompt", ""),
        temperature=float(cfg.get("temperature", 0.05)),
        max_tokens=int(cfg.get("max_tokens", 900)),
    )
    return jsonify({
        "ok": True,
        "parsed": result["parsed"],
        "engine": result["engine"],
        "prompt_tokens": int(result.get("prompt_tokens") or 0),
        "completion_tokens": int(result.get("completion_tokens") or 0),
        "total_tokens": int(result.get("total_tokens") or 0),
        "token_source": result.get("token_source") or "estimated",
    }), 200


@app.route('/api/resumes/upload-submit', methods=['POST'])
def api_resumes_upload_submit():
    payload = request.get_json(silent=True) or {}
    raw_text = (payload.get("raw_text") or "").strip()
    parser_engine = (payload.get("parser_engine") or "webllm").strip()[:120]
    manual_confirmed = bool(payload.get("manual_confirmed"))
    file_name = (payload.get("file_name") or "").strip()[:180]
    session_id = (payload.get("session_id") or "").strip()[:120]
    visitor_token = (payload.get("visitor_token") or "").strip()[:80]
    try:
        latency_ms = int(payload.get("latency_ms") or 0)
    except (TypeError, ValueError):
        latency_ms = 0
    prompt_tokens = _safe_int(payload.get("prompt_tokens"), 0, 0, 5_000_000)
    completion_tokens = _safe_int(payload.get("completion_tokens"), 0, 0, 5_000_000)
    total_tokens = _safe_int(payload.get("total_tokens"), 0, 0, 10_000_000)
    token_source = (payload.get("token_source") or "estimated").strip()[:30]

    provider_tag = "webllm" if "webllm" in parser_engine.lower() else "server-ai-fallback"
    model_label = parser_engine.split(":", 1)[1] if ":" in parser_engine else parser_engine
    user_summary_input = (f"[Resume File: {file_name}]\n" if file_name else "") + (
        raw_text[:2500]
        if raw_text
        else f"Manual submit: {payload.get('full_name', '')} | {payload.get('professional_title', '')}"
    )

    normalized = validate_and_normalize_resume_json(payload, raw_text="" if manual_confirmed else raw_text)
    if not normalized.get("is_valid_resume"):
        err_msg = (
            normalized.get("validation_reason")
            or "Rohit AI Agent: This is not a valid resume. No valid candidate information was found."
        )
        try:
            db.log_chat_communication(
                channel="webllm_upload_resume",
                user_message=user_summary_input,
                assistant_reply=err_msg,
                provider=provider_tag,
                model_name=model_label,
                source_mode="manual_confirm" if manual_confirmed else "file_upload",
                status="invalid_resume",
                latency_ms=latency_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                session_id=session_id,
                visitor_token=visitor_token,
                metadata={"file_name": file_name, "parser_engine": parser_engine, "token_source": token_source},
                client_ip=_request_client_ip(),
                user_agent=(request.headers.get("User-Agent") or "")[:255],
            )
        except Exception:
            pass
        return jsonify({
            "ok": False,
            "invalid_resume": True,
            "error": err_msg,
        }), 400

    missing_required = [f for f in ("full_name", "professional_title") if not normalized.get(f)]
    missing_optional = [
        f for f in RESUME_SCHEMA_FIELDS
        if f not in ("full_name", "professional_title") and not normalized.get(f)
    ]

    if missing_required:
        extracted_fields = {f: normalized.get(f, "") for f in RESUME_SCHEMA_FIELDS}
        msg_text = "Rohit AI Agent detected a valid resume, but some required details were not found. Please add them below to save."
        try:
            db.log_chat_communication(
                channel="webllm_upload_resume",
                user_message=user_summary_input,
                assistant_reply=f"{msg_text}\nExtracted JSON: {json.dumps(extracted_fields, ensure_ascii=False)}",
                provider=provider_tag,
                model_name=model_label,
                source_mode="file_upload",
                status="needs_manual",
                latency_ms=latency_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                session_id=session_id,
                visitor_token=visitor_token,
                metadata={"file_name": file_name, "missing_required": missing_required, "parser_engine": parser_engine, "token_source": token_source},
                client_ip=_request_client_ip(),
                user_agent=(request.headers.get("User-Agent") or "")[:255],
            )
        except Exception:
            pass
        return jsonify({
            "ok": True,
            "saved": False,
            "needs_manual_completion": True,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "extracted": extracted_fields,
            "message": msg_text,
        }), 200

    source_tag = "widget_webllm" if "webllm" in parser_engine.lower() else "widget_ai"
    record_data = {f: normalized.get(f, "") for f in RESUME_SCHEMA_FIELDS}
    record_data.update({
        "resume_pdf_url": (payload.get("resume_pdf_url") or "").strip(),
        "source": source_tag,
        "status": "active",
    })

    created = db.create_resume(record_data, user_id=None)
    saved_msg = f"Resume #{created['id']} analyzed by Rohit AI Agent and saved successfully!"
    try:
        db.log_admin_action(
            None,
            "public_widget",
            "WIDGET_UPLOAD_RESUME",
            f"Saved resume id={created['id']} ({created['full_name']}) via {parser_engine}",
        )
    except Exception:
        pass
    try:
        extracted_summary = {f: created.get(f, "") for f in RESUME_SCHEMA_FIELDS}
        db.log_chat_communication(
            channel="webllm_upload_resume",
            user_message=user_summary_input,
            assistant_reply=f"{saved_msg}\nExtracted JSON: {json.dumps(extracted_summary, ensure_ascii=False)}",
            provider=provider_tag,
            model_name=model_label,
            source_mode="manual_confirm" if manual_confirmed else "file_upload",
            status="saved",
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            session_id=session_id,
            visitor_token=visitor_token,
            metadata={"resume_id": created["id"], "file_name": file_name, "missing_fields": missing_optional, "parser_engine": parser_engine, "token_source": token_source},
            client_ip=_request_client_ip(),
            user_agent=(request.headers.get("User-Agent") or "")[:255],
        )
    except Exception:
        pass

    return jsonify({
        "ok": True,
        "saved": True,
        "resume_id": created["id"],
        "update_token": _make_resume_update_token(created["id"]),
        "resume": _serialize_resume_record(created),
        "missing_fields": missing_optional,
        "parser_engine": parser_engine,
        "message": saved_msg,
    }), 201


@app.route('/api/resumes/upload-update/<int:resume_id>', methods=['POST'])
def api_resumes_upload_update(resume_id: int):
    payload = request.get_json(silent=True) or {}
    token = (payload.get("update_token") or "").strip()
    if not _verify_resume_update_token(resume_id, token):
        return jsonify({"ok": False, "error": "Unauthorized or invalid update token."}), 403

    existing = db.get_resume(resume_id)
    if not existing:
        return jsonify({"ok": False, "error": f"Resume #{resume_id} not found."}), 404

    merged = {
        f: (payload.get(f) if payload.get(f) is not None else existing.get(f, ""))
        for f in RESUME_SCHEMA_FIELDS
    }
    if not str(merged["full_name"]).strip() or not str(merged["professional_title"]).strip():
        return jsonify({"ok": False, "error": "Full Name and Professional Title are required."}), 400

    merged["resume_pdf_url"] = (
        payload.get("resume_pdf_url")
        if payload.get("resume_pdf_url") is not None
        else existing.get("resume_pdf_url", "")
    )
    merged["status"] = existing.get("status", "active")

    updated = db.update_resume(resume_id, merged)
    update_msg = f"Resume #{resume_id} details updated successfully!"
    try:
        db.log_admin_action(
            None,
            "public_widget",
            "WIDGET_UPDATE_RESUME",
            f"Updated missing fields for resume id={resume_id} ({updated['full_name']})",
        )
    except Exception:
        pass
    try:
        db.log_chat_communication(
            channel="webllm_upload_resume",
            user_message=f"Manual Update for Resume #{resume_id} ({updated.get('full_name', '')})",
            assistant_reply=f"{update_msg}\nUpdated Fields: {json.dumps({f: updated.get(f, '') for f in RESUME_SCHEMA_FIELDS}, ensure_ascii=False)}",
            provider="manual-widget",
            model_name=(payload.get("parser_engine") or "manual-update").strip()[:120],
            source_mode="manual_update",
            status="saved",
            latency_ms=0,
            prompt_tokens=_safe_int(payload.get("prompt_tokens"), 0, 0, 5_000_000),
            completion_tokens=_safe_int(payload.get("completion_tokens"), 0, 0, 5_000_000),
            total_tokens=_safe_int(payload.get("total_tokens"), 0, 0, 10_000_000),
            session_id=(payload.get("session_id") or "").strip()[:120],
            visitor_token=(payload.get("visitor_token") or "").strip()[:80],
            metadata={"resume_id": resume_id, "file_name": (payload.get("file_name") or "").strip(), "token_source": (payload.get("token_source") or "estimated").strip()[:30]},
            client_ip=_request_client_ip(),
            user_agent=(request.headers.get("User-Agent") or "")[:255],
        )
    except Exception:
        pass

    missing_remaining = [
        f for f in RESUME_SCHEMA_FIELDS
        if not str((updated or {}).get(f) or "").strip()
    ]
    return jsonify({
        "ok": True,
        "resume": _serialize_resume_record(updated),
        "missing_fields": missing_remaining,
        "message": update_msg,
    }), 200


@app.route('/admin/resumes/add', methods=['POST'])
@admin_required
def admin_resumes_add():
    full_name = (request.form.get("full_name") or "").strip()
    professional_title = (request.form.get("professional_title") or "").strip()
    if not full_name or not professional_title:
        flash("Full Name and Professional Title are required.", "danger")
        return redirect(url_for("admin_resumes"))

    created = db.create_resume(request.form, g.current_user["id"])
    db.log_admin_action(
        g.current_user["id"],
        g.current_user["username"],
        "CREATE_RESUME",
        f"Created resume id={created['id']} ({created['full_name']})",
    )
    flash(f"Resume #{created['id']} ({created['full_name']}) saved.", "success")
    return redirect(url_for("admin_resumes"))


@app.route('/admin/resumes/<int:resume_id>/edit', methods=['POST'])
@admin_required
def admin_resumes_edit(resume_id):
    updated = db.update_resume(resume_id, request.form)
    if not updated:
        flash(f"Resume #{resume_id} not found.", "warning")
    else:
        db.log_admin_action(
            g.current_user["id"],
            g.current_user["username"],
            "UPDATE_RESUME",
            f"Updated resume id={resume_id} ({updated['full_name']})",
        )
        flash(f"Resume #{resume_id} updated.", "success")
    return redirect(url_for("admin_resumes"))


@app.route('/admin/resumes/<int:resume_id>/delete', methods=['POST'])
@admin_required
def admin_resumes_delete(resume_id):
    deleted = db.delete_resume(resume_id)
    if deleted:
        db.log_admin_action(
            g.current_user["id"],
            g.current_user["username"],
            "DELETE_RESUME",
            f"Deleted resume id={resume_id}",
        )
        flash(f"Resume #{resume_id} deleted.", "info")
    else:
        flash(f"Resume #{resume_id} not found.", "warning")
    return redirect(url_for("admin_resumes"))


@app.route('/admin/users/add', methods=['POST'])
@super_admin_required
def admin_users_add():
    username = (request.form.get("username") or "").strip()
    email = (request.form.get("email") or "").strip()
    full_name = (request.form.get("full_name") or "").strip()
    password = request.form.get("password") or ""
    role = (request.form.get("role") or "admin").strip()
    if role not in ("super_admin", "admin", "user"):
        role = "admin"
    if not username or not email or not full_name or len(password) < 6:
        flash("Username, email, full name, and password (6+ chars) are required.", "danger")
        return redirect(url_for("admin_resumes"))
    try:
        new_u = db.create_user(username, email, full_name, password, role=role)
        db.log_admin_action(
            g.current_user["id"],
            g.current_user["username"],
            "CREATE_USER",
            f"Created user id={new_u['id']} ({new_u['username']}, role={new_u['role']})",
        )
        flash(f"User #{new_u['id']} ({new_u['username']}) created.", "success")
    except Exception as exc:
        flash(f"Could not create user: {exc}", "danger")
    return redirect(url_for("admin_resumes"))


def _base_export_meta(total_records: int, extra_rows: list = None) -> list:
    rows = [
        ("Exported By User ID", g.current_user["id"]),
        ("Exported By Username", g.current_user["username"]),
        ("User Role", g.current_user["role"]),
        ("Database", db.get_db_config()["dbname"]),
    ]
    if extra_rows:
        rows.extend(extra_rows)
    rows.extend([
        ("Total Records Exported", total_records),
        ("Exported At (UTC)", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")),
    ])
    return rows


@app.route('/admin/resumes/export', methods=['GET'])
@admin_required
def admin_resumes_export():
    q = (request.args.get("q") or "").strip()
    status_filter = (request.args.get("status") or "all").strip().lower()
    source_filter = (request.args.get("source") or "all").strip().lower()
    pdf_filter = (request.args.get("has_pdf") or "all").strip().lower()
    r_sort, r_dir = _parse_sort_args(
        "r",
        {"id", "full_name", "professional_title", "email", "location", "years_experience", "status", "source", "created_at"},
        default_sort="id",
        default_dir="desc",
    )
    rows = db.list_resumes(
        search_q=q,
        status_filter=status_filter,
        source_filter=source_filter,
        pdf_filter=pdf_filter,
        sort_by=r_sort,
        sort_dir=r_dir,
    )

    headers = [
        "ID",
        "Full Name",
        "Professional Title",
        "Email",
        "Phone",
        "Location",
        "Years Experience",
        "Primary Skills",
        "Services Offered",
        "Summary",
        "Projects Summary",
        "Experience Summary",
        "Resume PDF URL",
        "Source",
        "Status",
        "Created By",
        "Created At",
    ]
    data_rows = [
        [
            r.get("id"),
            r.get("full_name", ""),
            r.get("professional_title", ""),
            r.get("email", ""),
            r.get("phone", ""),
            r.get("location", ""),
            r.get("years_experience", ""),
            r.get("primary_skills", ""),
            r.get("services_offered", ""),
            r.get("summary", ""),
            r.get("projects_summary", ""),
            r.get("experience_summary", ""),
            r.get("resume_pdf_url", ""),
            r.get("source", ""),
            r.get("status", ""),
            r.get("created_by_username") or f"user#{r.get('created_by_user_id') or ''}",
            r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("created_at") else "",
        ]
        for r in rows
    ]
    col_widths = [8, 28, 36, 26, 18, 24, 14, 42, 42, 48, 42, 42, 32, 14, 14, 16, 22]
    meta_rows = _base_export_meta(
        len(rows),
        [("Search Query", q or "(none)"), ("Status Filter", status_filter)],
    )
    output = _build_excel_workbook("Resumes Data", headers, data_rows, col_widths, meta_rows)

    db.log_admin_action(
        g.current_user["id"],
        g.current_user["username"],
        "EXPORT_EXCEL",
        f"Exported {len(rows)} resume(s) (q='{q}', status='{status_filter}')",
    )
    return _send_excel_response(output, "resumes_export")


@app.route('/admin/users/export', methods=['GET'])
@super_admin_required
def admin_users_export():
    rows = db.list_users()
    headers = [
        "ID",
        "Username",
        "Full Name",
        "Email",
        "Role",
        "Active",
        "Created At",
        "Last Login At",
    ]
    data_rows = [
        [
            u.get("id"),
            u.get("username", ""),
            u.get("full_name", ""),
            u.get("email", ""),
            u.get("role", ""),
            "Yes" if u.get("is_active") else "No",
            u["created_at"].strftime("%Y-%m-%d %H:%M:%S") if u.get("created_at") else "",
            u["last_login_at"].strftime("%Y-%m-%d %H:%M:%S") if u.get("last_login_at") else "",
        ]
        for u in rows
    ]
    col_widths = [8, 22, 28, 32, 16, 10, 22, 22]
    meta_rows = _base_export_meta(len(rows), [("Dataset", "Users (Super Admin Console)")])
    output = _build_excel_workbook("Users Data", headers, data_rows, col_widths, meta_rows)

    db.log_admin_action(
        g.current_user["id"],
        g.current_user["username"],
        "EXPORT_USERS_EXCEL",
        f"Exported {len(rows)} user(s)",
    )
    return _send_excel_response(output, "users_export")


@app.route('/admin/audit-logs/export', methods=['GET'])
@super_admin_required
def admin_audit_logs_export():
    rows = db.list_audit_logs(limit=None)
    headers = [
        "ID",
        "User ID",
        "Username",
        "Action",
        "Details",
        "Created At",
    ]
    data_rows = [
        [
            log.get("id"),
            log.get("user_id") or "",
            log.get("username", ""),
            log.get("action", ""),
            log.get("details", ""),
            log["created_at"].strftime("%Y-%m-%d %H:%M:%S") if log.get("created_at") else "",
        ]
        for log in rows
    ]
    col_widths = [10, 12, 22, 26, 60, 22]
    meta_rows = _base_export_meta(len(rows), [("Dataset", "Admin Activity Logs")])
    output = _build_excel_workbook("Admin Activity Logs", headers, data_rows, col_widths, meta_rows)

    db.log_admin_action(
        g.current_user["id"],
        g.current_user["username"],
        "EXPORT_AUDIT_LOGS_EXCEL",
        f"Exported {len(rows)} audit log(s)",
    )
    return _send_excel_response(output, "audit_logs_export")


@app.context_processor
def inject_visitor_stats():
    try:
        return {"visitor_stats": db.get_visitor_counter_summary()}
    except Exception:
        return {"visitor_stats": {"unique_visitors": 0, "total_page_views": 0}}


@app.route('/api/analytics/summary', methods=['GET'])
def api_analytics_summary():
    return jsonify(db.get_visitor_counter_summary())


@app.route('/api/analytics/visit', methods=['POST'])
def api_analytics_visit():
    data = request.get_json(silent=True) or {}
    visitor_token = (data.get("visitor_token") or "").strip()
    page_path = (data.get("page_path") or "/").strip()
    page_label = (data.get("page_label") or "").strip()
    try:
        stats = db.record_page_visit(visitor_token=visitor_token, page_path=page_path, page_label=page_label)
        return jsonify(stats)
    except Exception:
        return jsonify(db.get_visitor_counter_summary())


@app.route('/api/analytics/track', methods=['POST'])
def api_analytics_track():
    data = request.get_json(silent=True)
    if data is None and request.data:
        try:
            data = json.loads(request.data.decode("utf-8"))
        except Exception:
            data = {}
    data = data or {}
    page_path = (data.get("page_path") or "/").strip()
    items = data.get("items") or []
    try:
        db.record_analytics_batch(page_path=page_path, items=items)
    except Exception:
        pass
    return jsonify({"ok": True})


@app.route('/admin/analytics', methods=['GET'])
@admin_required
def admin_analytics():
    page_filter = (request.args.get("page") or "all").strip()
    search_q = (request.args.get("q") or "").strip()
    max_text_len = _safe_int(request.args.get("max_len"), 45, 20, 200)
    p_sort, p_dir = _parse_sort_args(
        "p",
        {"page_path", "page_label", "views_count", "total_seconds", "avg_seconds", "share_pct", "items_tracked", "last_visited_at"},
        default_sort="views_count",
        default_dir="desc",
    )
    i_sort, i_dir = _parse_sort_args(
        "i",
        {"page_path", "item_label", "item_key", "views_count", "total_seconds", "avg_seconds", "last_visited_at"},
        default_sort="total_seconds",
        default_dir="desc",
    )
    analytics_data = db.get_analytics_dashboard_data(
        page_filter=page_filter,
        search_q=search_q,
        p_sort=p_sort,
        p_dir=p_dir,
        i_sort=i_sort,
        i_dir=i_dir,
    )

    items_all = analytics_data.get("items", [])
    i_page, i_per_page = _parse_pagination_args("items", default_per_page=10)
    total_items = len(items_all)
    total_pages = max(1, (total_items + i_per_page - 1) // i_per_page)
    if i_page > total_pages:
        i_page = total_pages
    offset = (i_page - 1) * i_per_page
    paged_items = items_all[offset: offset + i_per_page]
    items_pag = {
        "items": paged_items,
        "page": i_page,
        "per_page": i_per_page,
        "total": total_items,
        "total_pages": total_pages,
        "has_prev": i_page > 1,
        "has_next": i_page < total_pages,
        "start_idx": (offset + 1) if total_items > 0 and paged_items else 0,
        "end_idx": (offset + len(paged_items)) if total_items > 0 and paged_items else 0,
        "pages": _build_page_range(i_page, total_pages),
    }

    base_args = {
        "page": page_filter if page_filter != "all" else None,
        "q": search_q or None,
        "max_len": max_text_len if max_text_len != 45 else None,
        "p_sort": p_sort,
        "p_dir": p_dir,
        "i_sort": i_sort,
        "i_dir": i_dir,
        "items_page": items_pag["page"],
        "items_per_page": items_pag["per_page"],
    }

    def page_url(_anchor=None, **overrides):
        merged = {**base_args, **overrides}
        cleaned = {k: v for k, v in merged.items() if v not in ("", None)}
        if _anchor:
            cleaned["_anchor"] = _anchor
        return url_for("admin_analytics", **cleaned)

    def sort_url(prefix: str, col_key: str, default_dir: str = "desc", _anchor=None):
        if prefix == "p":
            next_dir = ("asc" if p_dir == "desc" else "desc") if p_sort == col_key else default_dir
            return page_url(_anchor=_anchor or "pages-analytics", p_sort=col_key, p_dir=next_dir)
        next_dir = ("asc" if i_dir == "desc" else "desc") if i_sort == col_key else default_dir
        return page_url(_anchor=_anchor or "items-breakdown", i_sort=col_key, i_dir=next_dir, items_page=1)

    return render_template(
        "admin_analytics.html",
        current_user=g.current_user,
        analytics=analytics_data,
        items_pag=items_pag,
        per_page_options=PER_PAGE_OPTIONS,
        page_filter=page_filter,
        search_q=search_q,
        max_text_len=max_text_len,
        p_sort=p_sort,
        p_dir=p_dir,
        i_sort=i_sort,
        i_dir=i_dir,
        page_url=page_url,
        sort_url=sort_url,
    )


VALID_CHAT_CHANNELS = ("all", "ollama_llm", "webllm_upload_resume", "webllm_chat_support")


@app.route('/admin/chat-communications', methods=['GET'])
@super_admin_required
def admin_chat_communications():
    channel = (request.args.get("channel") or "all").strip().lower()
    if channel not in VALID_CHAT_CHANNELS:
        channel = "all"
    status_filter = (request.args.get("status") or "all").strip().lower()
    q = (request.args.get("q") or "").strip()
    max_text_len = _safe_int(request.args.get("max_len"), 45, 20, 200)
    c_sort, c_dir = _parse_sort_args(
        "c",
        {"id", "created_at", "channel", "source_mode", "provider", "model_name", "status", "latency_ms", "prompt_tokens", "completion_tokens", "total_tokens"},
        default_sort="id",
        default_dir="desc",
    )

    c_page, c_per_page = _parse_pagination_args("comms", default_per_page=10)
    comms_pag = db.list_chat_communications_paginated(
        channel=channel,
        search_q=q,
        status_filter=status_filter,
        sort_by=c_sort,
        sort_dir=c_dir,
        page=c_page,
        per_page=c_per_page,
    )
    comms_pag["pages"] = _build_page_range(comms_pag["page"], comms_pag["total_pages"])
    summary = db.get_chat_communications_summary()

    base_args = {
        "channel": channel if channel != "all" else None,
        "status": status_filter if status_filter != "all" else None,
        "q": q or None,
        "max_len": max_text_len if max_text_len != 45 else None,
        "c_sort": c_sort,
        "c_dir": c_dir,
        "comms_page": comms_pag["page"],
        "comms_per_page": comms_pag["per_page"],
    }

    def page_url(_anchor=None, **overrides):
        merged = {**base_args, **overrides}
        cleaned = {k: v for k, v in merged.items() if v not in ("", None)}
        if _anchor:
            cleaned["_anchor"] = _anchor
        return url_for("admin_chat_communications", **cleaned)

    def sort_url(col_key: str, default_dir: str = "desc", _anchor="comms-table-section"):
        next_dir = ("asc" if c_dir == "desc" else "desc") if c_sort == col_key else default_dir
        return page_url(_anchor=_anchor, c_sort=col_key, c_dir=next_dir, comms_page=1)

    return render_template(
        "admin_chat_communications.html",
        current_user=g.current_user,
        comms=comms_pag["items"],
        comms_pag=comms_pag,
        summary=summary,
        channel=channel,
        status_filter=status_filter,
        search_q=q,
        max_text_len=max_text_len,
        c_sort=c_sort,
        c_dir=c_dir,
        per_page_options=PER_PAGE_OPTIONS,
        channel_labels=db.CHAT_CHANNEL_LABELS,
        page_url=page_url,
        sort_url=sort_url,
    )


@app.route('/admin/chat-communications/export', methods=['GET'])
@super_admin_required
def admin_chat_communications_export():
    channel = (request.args.get("channel") or "all").strip().lower()
    if channel not in VALID_CHAT_CHANNELS:
        channel = "all"
    status_filter = (request.args.get("status") or "all").strip().lower()
    q = (request.args.get("q") or "").strip()
    c_sort, c_dir = _parse_sort_args(
        "c",
        {"id", "created_at", "channel", "source_mode", "provider", "model_name", "status", "latency_ms", "prompt_tokens", "completion_tokens", "total_tokens"},
        default_sort="id",
        default_dir="desc",
    )

    rows = db.list_chat_communications(
        channel=channel,
        search_q=q,
        status_filter=status_filter,
        sort_by=c_sort,
        sort_dir=c_dir,
    )

    headers = [
        "ID",
        "Channel",
        "Provider",
        "Model Name",
        "Source Mode",
        "Status",
        "Prompt Tokens",
        "Completion Tokens",
        "Total Tokens",
        "Token Source",
        "Latency (ms)",
        "Session ID",
        "Visitor Token",
        "User Message / Input",
        "Assistant Reply / Output",
        "Metadata JSON",
        "Client IP",
        "Created At",
    ]
    data_rows = []
    total_prompt_sum = 0
    total_comp_sum = 0
    total_all_sum = 0
    for r in rows:
        p_t = int(r.get("prompt_tokens") or 0)
        c_t = int(r.get("completion_tokens") or 0)
        t_t = int(r.get("total_tokens") or (p_t + c_t))
        total_prompt_sum += p_t
        total_comp_sum += c_t
        total_all_sum += t_t
        meta_obj = {}
        try:
            meta_obj = json.loads(r.get("metadata_json") or "{}")
        except Exception:
            meta_obj = {}
        data_rows.append([
            r.get("id"),
            r.get("channel_label") or r.get("channel", ""),
            r.get("provider", ""),
            r.get("model_name", ""),
            r.get("source_mode", ""),
            r.get("status", ""),
            p_t,
            c_t,
            t_t,
            meta_obj.get("token_source", "estimated"),
            r.get("latency_ms", 0),
            r.get("session_id", ""),
            r.get("visitor_token", ""),
            r.get("user_message", ""),
            r.get("assistant_reply", ""),
            r.get("metadata_json", "{}"),
            r.get("client_ip", ""),
            r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("created_at") else "",
        ])
    col_widths = [8, 28, 20, 34, 16, 16, 14, 16, 14, 14, 13, 24, 24, 52, 58, 36, 16, 22]
    meta_rows = _base_export_meta(
        len(rows),
        [
            ("Dataset", "SuperAdmin AI Chat Communications & Model Token Usage"),
            ("Channel Filter", db.CHAT_CHANNEL_LABELS.get(channel, "All Channels")),
            ("Status Filter", status_filter),
            ("Search Query", q or "(none)"),
            ("Total Tokens (Prompt / Completion / Combined)", f"{total_prompt_sum:,} / {total_comp_sum:,} / {total_all_sum:,}"),
        ],
    )
    output = _build_excel_workbook("Chat Communications", headers, data_rows, col_widths, meta_rows)

    db.log_admin_action(
        g.current_user["id"],
        g.current_user["username"],
        "EXPORT_CHAT_COMMS_EXCEL",
        f"Exported {len(rows)} chat communication log(s) (channel='{channel}', status='{status_filter}', q='{q}')",
    )
    return _send_excel_response(output, f"chat_communications_{channel}")


@app.route('/admin/chat-communications/<int:comm_id>/delete', methods=['POST'])
@super_admin_required
def admin_chat_communications_delete(comm_id: int):
    deleted = db.delete_chat_communication(comm_id)
    if deleted:
        db.log_admin_action(
            g.current_user["id"],
            g.current_user["username"],
            "DELETE_CHAT_COMM",
            f"Deleted chat communication log id={comm_id}",
        )
        flash(f"Communication log #{comm_id} deleted.", "info")
    else:
        flash(f"Communication log #{comm_id} not found.", "warning")

    return redirect(
        url_for(
            "admin_chat_communications",
            channel=request.args.get("channel") or None,
            status=request.args.get("status") or None,
            q=request.args.get("q") or None,
            comms_page=request.args.get("comms_page") or None,
            comms_per_page=request.args.get("comms_per_page") or None,
        )
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)