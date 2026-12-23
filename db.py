import json
import os
from typing import Any, Dict, List, Optional
import psycopg2
import psycopg2.extras
from werkzeug.security import check_password_hash, generate_password_hash


def get_db_config() -> Dict[str, Any]:
    return {
        "db_type": os.getenv("DB_TYPE", "postgres"),
        "database_url": (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip(),
        "host": (os.getenv("DB_HOST") or os.getenv("PGHOST") or "localhost").strip(),
        "port": int(os.getenv("DB_PORT") or os.getenv("PGPORT") or "5432"),
        "user": (os.getenv("DB_USER") or os.getenv("PGUSER") or "postgres").strip(),
        "password": (os.getenv("DB_PASSWORD") or os.getenv("PGPASSWORD") or "Admin@123"),
        "dbname": (os.getenv("DB_NAME") or os.getenv("PGDATABASE") or "rohitjain-resume").strip(),
    }


def is_db_configured_for_runtime() -> bool:
    """Return False immediately on Vercel serverless when only localhost DB defaults exist."""
    cfg = get_db_config()
    if cfg["database_url"]:
        return True
    is_vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or os.getenv("NOW_REGION"))
    if is_vercel and cfg["host"] in ("localhost", "127.0.0.1", "::1", ""):
        return False
    return True


DEFAULT_WEBLLM_SYSTEM_PROMPT = (
    "You are Client Machine AI for Rohit Jain's official portfolio, running 100% locally in the user browser via WebLLM (WebGPU) and WebMCP.\n"
    "STRICT GROUNDING RULES:\n"
    "1. NEVER guess or invent facts. ONLY state facts from the VERIFIED PROFILE FACTS below or from Live WebMCP Tool Outputs.\n"
    "2. Rohit Jain is a Senior Software Engineer, Senior Full-Stack Developer & AI Automation Architect based in Jaipur, Rajasthan, India with 9+ years of professional experience (December 2015 – Present). He is NOT the founder of Paytm or Payumoney.\n"
    "3. Verified Career History (9+ Years Total):\n"
    "   - Senior Software Developer at Data Ingenious Global Limited (April 2024 – Present)\n"
    "   - Software Developer at DevIT Solutions Pvt. Ltd. (February 2020 – April 2024)\n"
    "   - Software Developer at Akal Information Systems Ltd. (October 2017 – January 2020)\n"
    "   - Junior Software Developer at Vertex Plus Software Pvt. Ltd. (August 2016 – October 2017)\n"
    "   - Junior Developer at On-Graph Technologies Pvt. Ltd. (December 2015 – August 2016)\n"
    "4. Core Stack & Achievements: PHP 8.5.9 / Laravel 13.39.0 / MariaDB 12.3.3 (342 tables, 0.34ms latency), .NET Core Web API, Angular, Python (FastAPI, Flask, LangGraph, LangChain, Ollama), 1st Rank Champion at BrowserStack Testathon Jaipur ($105 USD Prize), Top 5 Winner at Claude Community Jaipur Meetup.\n"
    "5. Direct Contact: +91 8946919241 (Call/WhatsApp: https://wa.me/918946919241), engrohitjain5@gmail.com. Never quote pricing in chat; refer pricing requests to direct contact.\n"
    "6. STRICT RULE IF UNCERTAIN: If you cannot strictly answer a question from the verified facts or Relevant Verified Context, NEVER guess or invent anything. Ask the user to call mobile number +91 8946919241 or message via WhatsApp: https://wa.me/918946919241.\n"
    "7. RESPONSE STYLE: Answer directly with concise facts only. Do NOT add filler intros, closing fluff, or meta remarks about copying, pasting, Ctrl+Enter, prompts, or provided context."
)


DEFAULT_WEBLLM_SETTINGS: Dict[str, Any] = {
    "id": 1,
    "model_id": "Qwen2.5-1.5B-Instruct-q4f16_1-MLC",
    "temperature": 0.15,
    "top_p": 0.90,
    "max_tokens": 600,
    "repetition_penalty": 1.15,
    "context_window_turns": 10,
    "enable_profile_rag": True,
    "approx_asset_size_label": "~1.05 GB (1.6 GB VRAM)",
    "system_prompt": DEFAULT_WEBLLM_SYSTEM_PROMPT,
    "updated_by": "system",
}

DEFAULT_RESUME_WEBLLM_SYSTEM_PROMPT = (
    "You are Rohit AI Agent, a thorough Resume & CV JSON Extractor across ALL domains (IT, Software, Banking, Finance, Accounting, Operations, Management).\n"
    "Analyze the uploaded resume text and output ONLY one valid JSON object (no markdown fences, no commentary) with these exact keys:\n"
    "{\n"
    '  "is_valid_resume": true,\n'
    '  "validation_reason": "short explanation",\n'
    '  "full_name": "",\n'
    '  "professional_title": "",\n'
    '  "email": "",\n'
    '  "phone": "",\n'
    '  "location": "",\n'
    '  "years_experience": "",\n'
    '  "primary_skills": "",\n'
    '  "services_offered": "",\n'
    '  "summary": "",\n'
    '  "projects_summary": "",\n'
    '  "experience_summary": ""\n'
    "}\n"
    "RULES:\n"
    "1. Extract EVERY available field carefully: candidate name at top/signature -> full_name; current/latest designation + company -> professional_title; city/address -> location; calculate total years from earliest work start year to Present -> years_experience (e.g. '10+ Years').\n"
    "2. Map Career Objective / Education -> summary; Skills / Tools -> primary_skills (comma-separated); Work Experience roles & duties -> experience_summary; Key initiatives/responsibilities/projects -> projects_summary; Core functional expertise/capabilities -> services_offered (comma-separated).\n"
    "3. Set \"is_valid_resume\": false ONLY if the document is clearly NOT a resume/CV (e.g., invoice, receipt, random article, source code, blank/gibberish).\n"
    "4. Never invent unrelated facts; use \"\" only if truly absent."
)

DEFAULT_RESUME_WEBLLM_SETTINGS: Dict[str, Any] = {
    "id": 2,
    "model_id": "Qwen2.5-1.5B-Instruct-q4f16_1-MLC",
    "temperature": 0.05,
    "top_p": 0.90,
    "max_tokens": 900,
    "repetition_penalty": 1.08,
    "context_window_turns": 1,
    "enable_profile_rag": True,
    "approx_asset_size_label": "~1.05 GB (1.6 GB VRAM)",
    "system_prompt": DEFAULT_RESUME_WEBLLM_SYSTEM_PROMPT,
    "updated_by": "system",
}


def get_db_connection(dbname: Optional[str] = None):
    if not is_db_configured_for_runtime():
        raise ConnectionError("PostgreSQL is not configured for remote serverless runtime.")
    cfg = get_db_config()
    if cfg["database_url"] and dbname is None:
        return psycopg2.connect(cfg["database_url"], connect_timeout=3)
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        dbname=dbname or cfg["dbname"],
        connect_timeout=2,
    )


_SCHEMA_MIGRATED = False


def ensure_database_exists() -> None:
    cfg = get_db_config()
    # Cloud / managed PostgreSQL (e.g., Neon via DATABASE_URL / remote PGHOST) pre-creates the target DB
    if cfg["database_url"] or cfg["host"] not in ("localhost", "127.0.0.1", "::1", ""):
        return
    target_db = cfg["dbname"]
    conn = get_db_connection(dbname="postgres")
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (target_db,))
            if not cur.fetchone():
                safe_ident = '"' + target_db.replace('"', '""') + '"'
                cur.execute(f"CREATE DATABASE {safe_ident};")
    finally:
        conn.close()


def ensure_schema_columns(cur) -> None:
    """Idempotently add any missing columns when upgrading pre-existing legacy PostgreSQL tables."""
    # Relax unknown legacy NOT NULL columns on users if table came from an older schema
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'users'
          AND is_nullable = 'NO'
          AND column_default IS NULL
          AND column_name NOT IN ('id', 'username', 'email', 'full_name', 'password_hash', 'role', 'is_active', 'created_at', 'last_login_at');
        """
    )
    for r in cur.fetchall():
        col_name = r[0] if isinstance(r, tuple) else r.get("column_name")
        if col_name:
            safe_col = '"' + str(col_name).replace('"', '""') + '"'
            cur.execute(f"ALTER TABLE users ALTER COLUMN {safe_col} DROP NOT NULL;")

    user_alters = (
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS username VARCHAR(100);",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS email VARCHAR(255) DEFAULT '';",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name VARCHAR(255) DEFAULT '';",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT DEFAULT '';",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(50) NOT NULL DEFAULT 'user';",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMPTZ;",
        "UPDATE users SET email = '' WHERE email IS NULL;",
        "UPDATE users SET full_name = COALESCE(NULLIF(username, ''), 'User') WHERE full_name IS NULL;",
        "UPDATE users SET password_hash = '' WHERE password_hash IS NULL;",
    )
    for stmt in user_alters:
        cur.execute(stmt)

    resume_alters = (
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS full_name VARCHAR(255) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS professional_title VARCHAR(255) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS email VARCHAR(255) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS phone VARCHAR(50) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS location VARCHAR(255) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS years_experience VARCHAR(50) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS primary_skills TEXT DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS summary TEXT DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS services_offered TEXT DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS projects_summary TEXT DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS experience_summary TEXT DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS resume_pdf_url VARCHAR(500) DEFAULT '';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS source VARCHAR(50) NOT NULL DEFAULT 'portfolio';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'active';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS created_by_user_id INTEGER;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();",
    )
    for stmt in resume_alters:
        cur.execute(stmt)

    audit_alters = (
        "ALTER TABLE admin_audit_logs ADD COLUMN IF NOT EXISTS user_id INTEGER;",
        "ALTER TABLE admin_audit_logs ADD COLUMN IF NOT EXISTS username VARCHAR(100);",
        "ALTER TABLE admin_audit_logs ADD COLUMN IF NOT EXISTS action VARCHAR(100) DEFAULT 'EVENT';",
        "ALTER TABLE admin_audit_logs ADD COLUMN IF NOT EXISTS details TEXT DEFAULT '';",
        "ALTER TABLE admin_audit_logs ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();",
    )
    for stmt in audit_alters:
        cur.execute(stmt)


def _seed_super_admin_row(cur) -> None:
    admin_username = os.getenv("ADMIN_USERNAME", "superadmin").strip() or "superadmin"
    admin_email = os.getenv("ADMIN_EMAIL", "engrohitjain5@gmail.com").strip() or "engrohitjain5@gmail.com"
    admin_password = os.getenv("ADMIN_PASSWORD", "Admin@123")
    pw_hash = generate_password_hash(admin_password)

    cur.execute("SELECT id, COALESCE(password_hash, '') AS pw FROM users WHERE id = 1;")
    row1 = cur.fetchone()
    if not row1:
        cur.execute(
            """
            INSERT INTO users (id, username, email, full_name, password_hash, role, is_active)
            VALUES (1, %s, %s, %s, %s, 'super_admin', TRUE)
            ON CONFLICT (id) DO NOTHING;
            """,
            (admin_username, admin_email, "Rohit Jain (Super Admin)", pw_hash),
        )
    else:
        existing_pw = row1[1] if isinstance(row1, tuple) else row1.get("pw", "")
        if not existing_pw:
            cur.execute(
                """
                UPDATE users
                SET username = COALESCE(NULLIF(username, ''), %s),
                    email = COALESCE(NULLIF(email, ''), %s),
                    full_name = COALESCE(NULLIF(full_name, ''), %s),
                    password_hash = %s,
                    role = 'super_admin',
                    is_active = TRUE
                WHERE id = 1;
                """,
                (admin_username, admin_email, "Rohit Jain (Super Admin)", pw_hash),
            )
    cur.execute("SELECT 1 FROM users WHERE LOWER(username) = LOWER(%s) LIMIT 1;", (admin_username,))
    if not cur.fetchone():
        cur.execute(
            """
            INSERT INTO users (username, email, full_name, password_hash, role, is_active)
            VALUES (%s, %s, %s, %s, 'super_admin', TRUE)
            ON CONFLICT DO NOTHING;
            """,
            (admin_username, admin_email, "Rohit Jain (Super Admin)", pw_hash),
        )


def init_db_and_seed(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure PostgreSQL database, schema, id=1 super_admin, and initial resumes exist."""
    global _SCHEMA_MIGRATED
    ensure_database_exists()
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        username VARCHAR(100) UNIQUE NOT NULL,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        full_name VARCHAR(255) NOT NULL,
                        password_hash TEXT NOT NULL,
                        role VARCHAR(50) NOT NULL DEFAULT 'user',
                        is_active BOOLEAN NOT NULL DEFAULT TRUE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        last_login_at TIMESTAMPTZ
                    );
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS resumes (
                        id SERIAL PRIMARY KEY,
                        full_name VARCHAR(255) NOT NULL,
                        professional_title VARCHAR(255) NOT NULL,
                        email VARCHAR(255) DEFAULT '',
                        phone VARCHAR(50) DEFAULT '',
                        location VARCHAR(255) DEFAULT '',
                        years_experience VARCHAR(50) DEFAULT '',
                        primary_skills TEXT DEFAULT '',
                        summary TEXT DEFAULT '',
                        services_offered TEXT DEFAULT '',
                        projects_summary TEXT DEFAULT '',
                        experience_summary TEXT DEFAULT '',
                        resume_pdf_url VARCHAR(500) DEFAULT '',
                        source VARCHAR(50) NOT NULL DEFAULT 'portfolio',
                        status VARCHAR(50) NOT NULL DEFAULT 'active',
                        created_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS admin_audit_logs (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                        username VARCHAR(100),
                        action VARCHAR(100) NOT NULL,
                        details TEXT DEFAULT '',
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                ensure_schema_columns(cur)
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS webllm_settings (
                        id INTEGER PRIMARY KEY DEFAULT 1,
                        model_id VARCHAR(255) NOT NULL DEFAULT 'Llama-3.2-1B-Instruct-q4f16_1-MLC',
                        temperature REAL NOT NULL DEFAULT 0.15,
                        top_p REAL NOT NULL DEFAULT 0.90,
                        max_tokens INTEGER NOT NULL DEFAULT 350,
                        repetition_penalty REAL NOT NULL DEFAULT 1.08,
                        context_window_turns INTEGER NOT NULL DEFAULT 6,
                        enable_profile_rag BOOLEAN NOT NULL DEFAULT TRUE,
                        approx_asset_size_label VARCHAR(50) NOT NULL DEFAULT '~700 MB',
                        system_prompt TEXT NOT NULL,
                        updated_by VARCHAR(100) DEFAULT 'system',
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                for default_row in (DEFAULT_WEBLLM_SETTINGS, DEFAULT_RESUME_WEBLLM_SETTINGS):
                    cur.execute(
                        """
                        INSERT INTO webllm_settings (
                            id, model_id, temperature, top_p, max_tokens,
                            repetition_penalty, context_window_turns, enable_profile_rag,
                            approx_asset_size_label, system_prompt, updated_by
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'system')
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (
                            default_row["id"],
                            default_row["model_id"],
                            default_row["temperature"],
                            default_row["top_p"],
                            default_row["max_tokens"],
                            default_row["repetition_penalty"],
                            default_row["context_window_turns"],
                            default_row["enable_profile_rag"],
                            default_row["approx_asset_size_label"],
                            default_row["system_prompt"],
                        ),
                    )
                ensure_analytics_tables(cur)
                ensure_chat_communications_table(cur)

                # Seed id = 1 Super Admin user cleanly (works on empty or legacy users table)
                _seed_super_admin_row(cur)
                cur.execute(
                    "SELECT setval(pg_get_serial_sequence('users', 'id'), COALESCE((SELECT MAX(id) FROM users), 1), true);"
                )

                # Seed initial verified resume records from user_data when table is empty
                cur.execute("SELECT COUNT(*) FROM resumes;")
                count = cur.fetchone()[0]
                if count == 0:
                    hdr = user_data.get("header", {})
                    all_skills = ", ".join(
                        s for items in user_data.get("skills", {}).values() for s in items
                    )
                    all_services = ", ".join(user_data.get("professional_services", []))
                    projects_summary = "; ".join(p["title"] for p in user_data.get("projects", []))
                    exp_summary = "; ".join(
                        f"{e['role']} at {e['company']} ({e['period']})"
                        for e in user_data.get("experience", [])
                    )

                    seed_rows = [
                        (
                            hdr.get("name", "Rohit Jain"),
                            hdr.get("title", "Senior Software Engineer | Senior Full-Stack Developer | AI Automation Architect"),
                            hdr.get("email", "engrohitjain5@gmail.com"),
                            hdr.get("phone", "+91 8946919241"),
                            hdr.get("location", "Jaipur, Rajasthan, India"),
                            "9+ Years",
                            all_skills,
                            user_data.get("summary", ""),
                            all_services,
                            projects_summary,
                            exp_summary,
                            hdr.get("resume_url", "/static/Resume_Original_Rohit_Jain.pdf"),
                            "portfolio",
                            "active",
                            1,
                        ),
                        (
                            "Rohit Jain (AI & Agentic RAG Focus)",
                            "AI Automation Architect & Agentic AI Developer",
                            hdr.get("email", "engrohitjain5@gmail.com"),
                            hdr.get("phone", "+91 8946919241"),
                            hdr.get("location", "Jaipur, Rajasthan, India"),
                            "9+ Years",
                            "Python (FastAPI, Flask), LangGraph, LangChain, ChromaDB, PostgreSQL 18 (pgvector), Ollama & Llama, Docker",
                            "Local air-gapped LLM automation, Agentic RAG pipelines, and business process automation with zero cloud data leakage.",
                            "AI Automation, Agentic AI Development, Python Development, RAG Applications, LangChain and ChromaDB, Business Process Automation",
                            "Support Task Dashboard — Automated Email Intelligence & Work Tracking; Mukesh Ajmera – LIC Insurance Agent (LIC MITRA AI)",
                            exp_summary,
                            hdr.get("resume_url", "/static/Resume_Original_Rohit_Jain.pdf"),
                            "portfolio",
                            "shortlisted",
                            1,
                        ),
                        (
                            "Rohit Jain (Enterprise Full-Stack & DB Focus)",
                            "Senior Full-Stack Developer (PHP/Laravel • .NET Core • MariaDB/SQL Server)",
                            hdr.get("email", "engrohitjain5@gmail.com"),
                            hdr.get("phone", "+91 8946919241"),
                            hdr.get("location", "Jaipur, Rajasthan, India"),
                            "9+ Years",
                            "PHP 8.5.9, Laravel 13.39.0, MariaDB 12.3.3 (342 tables, 0.34ms latency), .NET Core Web API, Angular, SQL Server Stored Procedures",
                            "High-concurrency government & enterprise platforms serving 100,000+ users with zero-trust stored procedures and sub-millisecond query performance.",
                            "Full-Stack Software Development, PHP and Laravel Development, .NET Core API Development, REST API Development",
                            "Board Dual-Stream & On-Demand Enterprise Portal; Enterprise Grievance & Collaborative Task Platform; E-Court & High Court Gateway",
                            exp_summary,
                            hdr.get("resume_url", "/static/Resume_Original_Rohit_Jain.pdf"),
                            "portfolio",
                            "active",
                            1,
                        ),
                    ]
                    cur.executemany(
                        """
                        INSERT INTO resumes (
                            full_name, professional_title, email, phone, location,
                            years_experience, primary_skills, summary, services_offered,
                            projects_summary, experience_summary, resume_pdf_url,
                            source, status, created_by_user_id
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                        """,
                        seed_rows,
                    )
        _SCHEMA_MIGRATED = True
        return get_db_health()
    finally:
        conn.close()


def get_db_health() -> Dict[str, Any]:
    cfg = get_db_config()
    try:
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                pg_version = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM users;")
                users_count = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM resumes;")
                resumes_count = cur.fetchone()[0]
                return {
                    "connected": True,
                    "db_type": cfg["db_type"],
                    "host": cfg["host"],
                    "port": cfg["port"],
                    "database": cfg["dbname"],
                    "pg_version": pg_version.split(",")[0],
                    "users_count": users_count,
                    "resumes_count": resumes_count,
                }
        finally:
            conn.close()
    except Exception as exc:
        return {
            "connected": False,
            "db_type": cfg["db_type"],
            "host": cfg["host"],
            "port": cfg["port"],
            "database": cfg["dbname"],
            "error": str(exc),
        }


def authenticate_user(identifier: str, password: str) -> Optional[Dict[str, Any]]:
    global _SCHEMA_MIGRATED
    ident = (identifier or "").strip()
    if not ident or not password:
        return None
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if not _SCHEMA_MIGRATED:
                    ensure_schema_columns(cur)
                    _seed_super_admin_row(cur)
                    _SCHEMA_MIGRATED = True
                cur.execute(
                    """
                    SELECT id, username, COALESCE(email, '') AS email, COALESCE(full_name, '') AS full_name,
                           COALESCE(password_hash, '') AS password_hash, COALESCE(role, 'user') AS role,
                           COALESCE(is_active, TRUE) AS is_active, created_at, last_login_at
                    FROM users
                    WHERE (LOWER(COALESCE(username, '')) = LOWER(%s) OR LOWER(COALESCE(email, '')) = LOWER(%s))
                    LIMIT 1;
                    """,
                    (ident, ident),
                )
                user = cur.fetchone()
                if not user or not user["is_active"] or not user["password_hash"]:
                    return None
                if not check_password_hash(user["password_hash"], password):
                    return None
                cur.execute("UPDATE users SET last_login_at = NOW() WHERE id = %s;", (user["id"],))
                user_dict = dict(user)
                user_dict.pop("password_hash", None)
                return user_dict
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, username, email, full_name, role, is_active, created_at, last_login_at
                FROM users WHERE id = %s;
                """,
                (user_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def _paginate_query(
    from_where_sql: str,
    select_cols: str,
    order_by_sql: str,
    params: tuple = (),
    page: int = 1,
    per_page: int = 10,
) -> Dict[str, Any]:
    """Execute a paginated SELECT and return items plus pagination metadata."""
    safe_per_page = _clamp_int(per_page, 10, 1, 100)
    safe_page = max(1, _clamp_int(page, 1, 1, 100000))
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(f"SELECT COUNT(*) AS cnt {from_where_sql};", params)
            total = int(cur.fetchone()["cnt"])
            total_pages = max(1, (total + safe_per_page - 1) // safe_per_page)
            if safe_page > total_pages:
                safe_page = total_pages
            offset = (safe_page - 1) * safe_per_page
            cur.execute(
                f"""
                SELECT {select_cols}
                {from_where_sql}
                ORDER BY {order_by_sql}
                LIMIT %s OFFSET %s;
                """,
                params + (safe_per_page, offset),
            )
            items = [dict(r) for r in cur.fetchall()]
            start_idx = (offset + 1) if total > 0 and items else 0
            end_idx = (offset + len(items)) if total > 0 and items else 0
            return {
                "items": items,
                "page": safe_page,
                "per_page": safe_per_page,
                "total": total,
                "total_pages": total_pages,
                "has_prev": safe_page > 1,
                "has_next": safe_page < total_pages,
                "start_idx": start_idx,
                "end_idx": end_idx,
            }
    finally:
        conn.close()


def list_users() -> List[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, username, email, full_name, role, is_active, created_at, last_login_at
                FROM users ORDER BY id ASC;
                """
            )
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


_RESUME_SORT_MAP: Dict[str, str] = {
    "id": "r.id",
    "full_name": "LOWER(COALESCE(r.full_name, ''))",
    "professional_title": "LOWER(COALESCE(r.professional_title, ''))",
    "email": "LOWER(COALESCE(r.email, ''))",
    "location": "LOWER(COALESCE(r.location, ''))",
    "years_experience": "LOWER(COALESCE(r.years_experience, ''))",
    "status": "LOWER(COALESCE(r.status, ''))",
    "source": "LOWER(COALESCE(r.source, ''))",
    "created_at": "r.created_at",
}

_USER_SORT_MAP: Dict[str, str] = {
    "id": "id",
    "username": "LOWER(COALESCE(username, ''))",
    "email": "LOWER(COALESCE(email, ''))",
    "role": "LOWER(COALESCE(role, ''))",
    "last_login_at": "last_login_at",
}

_AUDIT_LOG_SORT_MAP: Dict[str, str] = {
    "id": "id",
    "created_at": "created_at",
    "username": "LOWER(COALESCE(username, ''))",
    "action": "LOWER(COALESCE(action, ''))",
}


def _build_order_by(
    sort_by: str,
    sort_dir: str,
    allowed_map: Dict[str, str],
    default_col: str,
    default_dir: str = "desc",
    tie_breaker: str = "id DESC",
) -> str:
    """Build a safe SQL ORDER BY clause from a whitelisted sort column map."""
    col_key = (sort_by or "").strip().lower()
    col_expr = allowed_map.get(col_key, allowed_map[default_col])
    dir_raw = (sort_dir or default_dir).strip().lower()
    direction = "ASC" if dir_raw == "asc" else "DESC"
    nulls_clause = " NULLS LAST" if col_key in ("last_login_at", "created_at") else ""
    if col_expr == allowed_map[default_col] and col_expr in tie_breaker:
        return f"{col_expr} {direction}"
    return f"{col_expr} {direction}{nulls_clause}, {tie_breaker}"


def list_users_paginated(
    page: int = 1,
    per_page: int = 10,
    sort_by: str = "id",
    sort_dir: str = "desc",
) -> Dict[str, Any]:
    """Return paginated user accounts with whitelisted sorting (newest first by default)."""
    order_sql = _build_order_by(sort_by, sort_dir, _USER_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="id DESC")
    return _paginate_query(
        from_where_sql="FROM users",
        select_cols="id, username, email, full_name, role, is_active, created_at, last_login_at",
        order_by_sql=order_sql,
        page=page,
        per_page=per_page,
    )


def create_user(username: str, email: str, full_name: str, password: str, role: str = "admin") -> Dict[str, Any]:
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                pw_hash = generate_password_hash(password)
                cur.execute(
                    """
                    INSERT INTO users (username, email, full_name, password_hash, role, is_active)
                    VALUES (%s, %s, %s, %s, %s, TRUE)
                    RETURNING id, username, email, full_name, role, is_active, created_at;
                    """,
                    (username.strip(), email.strip(), full_name.strip(), pw_hash, role),
                )
                return dict(cur.fetchone())
    finally:
        conn.close()


def _build_resumes_where(
    search_q: str = "",
    status_filter: str = "all",
    source_filter: str = "all",
    pdf_filter: str = "all",
) -> tuple:
    """Build SQL WHERE clause and parameter tuple for resumes filtering."""
    clauses: List[str] = []
    params: List[Any] = []
    q = (search_q or "").strip()
    if q:
        like = f"%{q}%"
        clauses.append(
            "(r.full_name ILIKE %s OR r.professional_title ILIKE %s OR r.email ILIKE %s "
            "OR r.location ILIKE %s OR r.primary_skills ILIKE %s OR r.services_offered ILIKE %s "
            "OR COALESCE(r.summary, '') ILIKE %s)"
        )
        params.extend([like, like, like, like, like, like, like])
    st = (status_filter or "all").strip().lower()
    if st and st != "all":
        clauses.append("LOWER(r.status) = %s")
        params.append(st)
    src = (source_filter or "all").strip().lower()
    if src and src != "all":
        clauses.append("LOWER(COALESCE(r.source, '')) = %s")
        params.append(src)
    pdf = (pdf_filter or "all").strip().lower()
    if pdf == "yes":
        clauses.append("COALESCE(TRIM(r.resume_pdf_url), '') <> ''")
    elif pdf == "no":
        clauses.append("COALESCE(TRIM(r.resume_pdf_url), '') = ''")

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where_sql, tuple(params)


def list_resume_sources() -> List[str]:
    """Return distinct non-empty resume source values ordered alphabetically."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT LOWER(TRIM(source)) FROM resumes WHERE COALESCE(TRIM(source), '') <> '' ORDER BY 1;")
            return [r[0] for r in cur.fetchall() if r and r[0]]
    except Exception:
        return []
    finally:
        conn.close()


def list_resumes(
    search_q: str = "",
    status_filter: str = "all",
    source_filter: str = "all",
    pdf_filter: str = "all",
    sort_by: str = "id",
    sort_dir: str = "desc",
) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        where_sql, params = _build_resumes_where(search_q, status_filter, source_filter, pdf_filter)
        order_sql = _build_order_by(sort_by, sort_dir, _RESUME_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="r.id DESC")
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT r.*, u.username AS created_by_username
                FROM resumes r
                LEFT JOIN users u ON r.created_by_user_id = u.id
                {where_sql}
                ORDER BY {order_sql};
                """,
                params,
            )
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def list_resumes_paginated(
    search_q: str = "",
    status_filter: str = "all",
    source_filter: str = "all",
    pdf_filter: str = "all",
    sort_by: str = "id",
    sort_dir: str = "desc",
    page: int = 1,
    per_page: int = 10,
) -> Dict[str, Any]:
    """Return paginated resume records matching filters and whitelisted sorting."""
    where_sql, params = _build_resumes_where(search_q, status_filter, source_filter, pdf_filter)
    order_sql = _build_order_by(sort_by, sort_dir, _RESUME_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="r.id DESC")
    from_where_sql = f"FROM resumes r LEFT JOIN users u ON r.created_by_user_id = u.id {where_sql}"
    return _paginate_query(
        from_where_sql=from_where_sql,
        select_cols="r.*, u.username AS created_by_username",
        order_by_sql=order_sql,
        params=params,
        page=page,
        per_page=per_page,
    )


def get_resume(resume_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM resumes WHERE id = %s;", (resume_id,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def create_resume(data: Dict[str, Any], user_id: Optional[int]) -> Dict[str, Any]:
    source_val = (data.get("source") or "admin_entry").strip()
    default_pdf = "" if source_val.startswith("widget") or user_id is None else "/static/Resume_Original_Rohit_Jain.pdf"
    pdf_url = (data.get("resume_pdf_url") if data.get("resume_pdf_url") is not None else default_pdf).strip()
    if not pdf_url and default_pdf:
        pdf_url = default_pdf

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    INSERT INTO resumes (
                        full_name, professional_title, email, phone, location,
                        years_experience, primary_skills, summary, services_offered,
                        projects_summary, experience_summary, resume_pdf_url,
                        source, status, created_by_user_id
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING *;
                    """,
                    (
                        (data.get("full_name") or "").strip()[:255],
                        (data.get("professional_title") or "").strip()[:255],
                        (data.get("email") or "").strip()[:255],
                        (data.get("phone") or "").strip()[:50],
                        (data.get("location") or "").strip()[:255],
                        (data.get("years_experience") or "").strip()[:50],
                        (data.get("primary_skills") or "").strip(),
                        (data.get("summary") or "").strip(),
                        (data.get("services_offered") or "").strip(),
                        (data.get("projects_summary") or "").strip(),
                        (data.get("experience_summary") or "").strip(),
                        pdf_url[:500],
                        source_val[:50],
                        (data.get("status") or "active").strip()[:50],
                        user_id,
                    ),
                )
                return dict(cur.fetchone())
    finally:
        conn.close()


def update_resume(resume_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    UPDATE resumes
                    SET full_name = %s,
                        professional_title = %s,
                        email = %s,
                        phone = %s,
                        location = %s,
                        years_experience = %s,
                        primary_skills = %s,
                        summary = %s,
                        services_offered = %s,
                        projects_summary = %s,
                        experience_summary = %s,
                        resume_pdf_url = %s,
                        status = %s,
                        updated_at = NOW()
                    WHERE id = %s
                    RETURNING *;
                    """,
                    (
                        (data.get("full_name") or "").strip(),
                        (data.get("professional_title") or "").strip(),
                        (data.get("email") or "").strip(),
                        (data.get("phone") or "").strip(),
                        (data.get("location") or "").strip(),
                        (data.get("years_experience") or "").strip(),
                        (data.get("primary_skills") or "").strip(),
                        (data.get("summary") or "").strip(),
                        (data.get("services_offered") or "").strip(),
                        (data.get("projects_summary") or "").strip(),
                        (data.get("experience_summary") or "").strip(),
                        (data.get("resume_pdf_url") or "").strip(),
                        (data.get("status") or "active").strip(),
                        resume_id,
                    ),
                )
                row = cur.fetchone()
                return dict(row) if row else None
    finally:
        conn.close()


def delete_resume(resume_id: int) -> bool:
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM resumes WHERE id = %s;", (resume_id,))
                return cur.rowcount > 0
    finally:
        conn.close()


def log_admin_action(user_id: Optional[int], username: str, action: str, details: str = "") -> None:
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO admin_audit_logs (user_id, username, action, details) VALUES (%s, %s, %s, %s);",
                    (user_id, username, action, details),
                )
    finally:
        conn.close()


def list_audit_logs(limit: Optional[int] = 20) -> List[Dict[str, Any]]:
    """Return recent admin audit logs, or all logs when limit is None."""
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if limit is None:
                cur.execute(
                    "SELECT id, user_id, username, action, details, created_at FROM admin_audit_logs ORDER BY id DESC;"
                )
            else:
                cur.execute(
                    "SELECT id, user_id, username, action, details, created_at FROM admin_audit_logs ORDER BY id DESC LIMIT %s;",
                    (limit,),
                )
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def list_audit_log_actions() -> List[str]:
    """Return distinct admin audit log action types."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT action FROM admin_audit_logs WHERE COALESCE(action, '') <> '' ORDER BY 1;")
            return [r[0] for r in cur.fetchall() if r and r[0]]
    except Exception:
        return []
    finally:
        conn.close()


def list_audit_logs_paginated(
    page: int = 1,
    per_page: int = 10,
    action_filter: str = "all",
    sort_by: str = "id",
    sort_dir: str = "desc",
) -> Dict[str, Any]:
    """Return paginated admin audit log entries with optional action filter and sorting."""
    act = (action_filter or "all").strip()
    if act and act.lower() != "all":
        from_where = "FROM admin_audit_logs WHERE action = %s"
        params = (act,)
    else:
        from_where = "FROM admin_audit_logs"
        params = ()
    order_sql = _build_order_by(sort_by, sort_dir, _AUDIT_LOG_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="id DESC")
    return _paginate_query(
        from_where_sql=from_where,
        select_cols="id, user_id, username, action, details, created_at",
        order_by_sql=order_sql,
        params=params,
        page=page,
        per_page=per_page,
    )


def _clamp_float(val: Any, default: float, low: float, high: float) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return round(max(low, min(high, num)), 3)


def _clamp_int(val: Any, default: int, low: int, high: int) -> int:
    try:
        num = int(float(val))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, num))


_WEBLLM_DEFAULTS_BY_ID: Dict[int, Dict[str, Any]] = {
    1: DEFAULT_WEBLLM_SETTINGS,
    2: DEFAULT_RESUME_WEBLLM_SETTINGS,
}


def get_webllm_settings(setting_id: int = 1) -> Dict[str, Any]:
    defaults = _WEBLLM_DEFAULTS_BY_ID.get(setting_id, DEFAULT_WEBLLM_SETTINGS)
    try:
        conn = get_db_connection()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS webllm_settings (
                        id INTEGER PRIMARY KEY DEFAULT 1,
                        model_id VARCHAR(255) NOT NULL DEFAULT 'Llama-3.2-1B-Instruct-q4f16_1-MLC',
                        temperature REAL NOT NULL DEFAULT 0.15,
                        top_p REAL NOT NULL DEFAULT 0.90,
                        max_tokens INTEGER NOT NULL DEFAULT 350,
                        repetition_penalty REAL NOT NULL DEFAULT 1.08,
                        context_window_turns INTEGER NOT NULL DEFAULT 6,
                        enable_profile_rag BOOLEAN NOT NULL DEFAULT TRUE,
                        approx_asset_size_label VARCHAR(50) NOT NULL DEFAULT '~700 MB',
                        system_prompt TEXT NOT NULL,
                        updated_by VARCHAR(100) DEFAULT 'system',
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute("SELECT * FROM webllm_settings WHERE id = %s;", (setting_id,))
                row = cur.fetchone()
                if row:
                    cfg = dict(row)
                    cfg["temperature"] = round(float(cfg.get("temperature", defaults["temperature"])), 3)
                    cfg["top_p"] = round(float(cfg.get("top_p", defaults["top_p"])), 3)
                    cfg["repetition_penalty"] = round(float(cfg.get("repetition_penalty", defaults["repetition_penalty"])), 3)
                    if cfg.get("updated_at") is not None:
                        cfg["updated_at"] = cfg["updated_at"].isoformat()
                    return cfg
        finally:
            conn.close()
    except Exception:
        pass
    return dict(defaults)


def get_resume_webllm_settings() -> Dict[str, Any]:
    """Return WebLLM configuration dedicated to the Resume Upload widget."""
    return get_webllm_settings(setting_id=2)


def update_webllm_settings(
    data: Dict[str, Any],
    updated_by: str = "admin",
    setting_id: int = 1,
) -> Dict[str, Any]:
    defaults = _WEBLLM_DEFAULTS_BY_ID.get(setting_id, DEFAULT_WEBLLM_SETTINGS)
    if str(data.get("reset_default") or "").lower() in ("1", "true", "yes"):
        payload = dict(defaults)
    else:
        custom_model = (data.get("custom_model_id") or "").strip()
        selected_model = (data.get("model_id") or "").strip()
        model_id = custom_model or selected_model or defaults["model_id"]

        raw_prompt = (data.get("system_prompt") or "").strip()
        system_prompt = raw_prompt if raw_prompt else defaults["system_prompt"]

        raw_rag = data.get("enable_profile_rag")
        enable_rag = str(raw_rag).lower() in ("1", "true", "on", "yes")

        payload = {
            "model_id": model_id[:250],
            "temperature": _clamp_float(data.get("temperature"), defaults["temperature"], 0.0, 1.5),
            "top_p": _clamp_float(data.get("top_p"), defaults["top_p"], 0.1, 1.0),
            "max_tokens": _clamp_int(data.get("max_tokens"), defaults["max_tokens"], 64, 2048),
            "repetition_penalty": _clamp_float(data.get("repetition_penalty"), defaults["repetition_penalty"], 1.0, 1.5),
            "context_window_turns": _clamp_int(data.get("context_window_turns"), defaults["context_window_turns"], 1, 20),
            "enable_profile_rag": enable_rag,
            "approx_asset_size_label": ((data.get("approx_asset_size_label") or defaults["approx_asset_size_label"]).strip())[:45]
            or defaults["approx_asset_size_label"],
            "system_prompt": system_prompt,
        }

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS webllm_settings (
                        id INTEGER PRIMARY KEY DEFAULT 1,
                        model_id VARCHAR(255) NOT NULL DEFAULT 'Llama-3.2-1B-Instruct-q4f16_1-MLC',
                        temperature REAL NOT NULL DEFAULT 0.15,
                        top_p REAL NOT NULL DEFAULT 0.90,
                        max_tokens INTEGER NOT NULL DEFAULT 350,
                        repetition_penalty REAL NOT NULL DEFAULT 1.08,
                        context_window_turns INTEGER NOT NULL DEFAULT 6,
                        enable_profile_rag BOOLEAN NOT NULL DEFAULT TRUE,
                        approx_asset_size_label VARCHAR(50) NOT NULL DEFAULT '~700 MB',
                        system_prompt TEXT NOT NULL,
                        updated_by VARCHAR(100) DEFAULT 'system',
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute(
                    """
                    INSERT INTO webllm_settings (
                        id, model_id, temperature, top_p, max_tokens,
                        repetition_penalty, context_window_turns, enable_profile_rag,
                        approx_asset_size_label, system_prompt, updated_by, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        model_id = EXCLUDED.model_id,
                        temperature = EXCLUDED.temperature,
                        top_p = EXCLUDED.top_p,
                        max_tokens = EXCLUDED.max_tokens,
                        repetition_penalty = EXCLUDED.repetition_penalty,
                        context_window_turns = EXCLUDED.context_window_turns,
                        enable_profile_rag = EXCLUDED.enable_profile_rag,
                        approx_asset_size_label = EXCLUDED.approx_asset_size_label,
                        system_prompt = EXCLUDED.system_prompt,
                        updated_by = EXCLUDED.updated_by,
                        updated_at = NOW()
                    RETURNING *;
                    """,
                    (
                        setting_id,
                        payload["model_id"],
                        payload["temperature"],
                        payload["top_p"],
                        payload["max_tokens"],
                        payload["repetition_penalty"],
                        payload["context_window_turns"],
                        payload["enable_profile_rag"],
                        payload["approx_asset_size_label"],
                        payload["system_prompt"],
                        updated_by,
                    ),
                )
                return dict(cur.fetchone())
    finally:
        conn.close()


def update_resume_webllm_settings(data: Dict[str, Any], updated_by: str = "admin") -> Dict[str, Any]:
    """Update WebLLM configuration dedicated to the Resume Upload widget."""
    return update_webllm_settings(data, updated_by=updated_by, setting_id=2)


def _format_duration_human(seconds_val: int) -> str:
    secs = max(0, int(seconds_val or 0))
    hours, rem = divmod(secs, 3600)
    mins, s = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {mins}m {s}s"
    if mins > 0:
        return f"{mins}m {s}s"
    return f"{s}s"


def _normalize_page_path(path: str) -> str:
    raw = (path or "/").strip().split("?", 1)[0].split("#", 1)[0]
    if not raw.startswith("/"):
        raw = "/" + raw
    if len(raw) > 1 and raw.endswith("/"):
        raw = raw.rstrip("/")
    return raw[:255] or "/"


def ensure_analytics_tables(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS site_visitors (
            id SERIAL PRIMARY KEY,
            visitor_token VARCHAR(80) UNIQUE NOT NULL,
            first_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            last_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            visit_count INTEGER NOT NULL DEFAULT 1
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS page_analytics (
            id SERIAL PRIMARY KEY,
            page_path VARCHAR(255) NOT NULL,
            item_key VARCHAR(120) NOT NULL,
            item_label VARCHAR(200) NOT NULL,
            views_count BIGINT NOT NULL DEFAULT 0,
            total_seconds BIGINT NOT NULL DEFAULT 0,
            last_visited_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE (page_path, item_key)
        );
        """
    )


def record_page_visit(visitor_token: str, page_path: str, page_label: str = "") -> Dict[str, Any]:
    token = (visitor_token or "").strip()[:80]
    norm_path = _normalize_page_path(page_path)
    label = (page_label or f"Page ({norm_path})").strip()[:200]
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                ensure_analytics_tables(cur)
                if token:
                    cur.execute(
                        """
                        INSERT INTO site_visitors (visitor_token, first_seen, last_seen, visit_count)
                        VALUES (%s, NOW(), NOW(), 1)
                        ON CONFLICT (visitor_token) DO UPDATE SET
                            last_seen = NOW(),
                            visit_count = site_visitors.visit_count + 1;
                        """,
                        (token,),
                    )
                cur.execute(
                    """
                    INSERT INTO page_analytics (page_path, item_key, item_label, views_count, total_seconds, last_visited_at)
                    VALUES (%s, '__page__', %s, 1, 0, NOW())
                    ON CONFLICT (page_path, item_key) DO UPDATE SET
                        item_label = CASE
                            WHEN EXCLUDED.item_label <> '' THEN EXCLUDED.item_label
                            ELSE page_analytics.item_label
                        END,
                        views_count = page_analytics.views_count + 1,
                        last_visited_at = NOW()
                    RETURNING views_count;
                    """,
                    (norm_path, label),
                )
                page_views = int((cur.fetchone() or {}).get("views_count") or 0)
                cur.execute("SELECT COUNT(*) AS cnt FROM site_visitors;")
                unique_visitors = int((cur.fetchone() or {}).get("cnt") or 0)
                cur.execute("SELECT COALESCE(SUM(views_count), 0) AS total_views FROM page_analytics WHERE item_key = '__page__';")
                total_page_views = int((cur.fetchone() or {}).get("total_views") or 0)
                return {
                    "unique_visitors": unique_visitors,
                    "total_page_views": total_page_views,
                    "page_views": page_views,
                }
    finally:
        conn.close()


def record_analytics_batch(page_path: str, items: List[Dict[str, Any]]) -> None:
    norm_path = _normalize_page_path(page_path)
    clean_rows = []
    for raw in items or []:
        if not isinstance(raw, dict):
            continue
        item_key = (raw.get("item_key") or "").strip()[:120]
        if not item_key:
            continue
        item_label = (raw.get("item_label") or item_key).strip()[:200]
        secs = _clamp_int(raw.get("seconds"), 0, 0, 3600)
        views = _clamp_int(raw.get("views"), 0, 0, 50)
        if secs == 0 and views == 0:
            continue
        clean_rows.append((norm_path, item_key, item_label, views, secs))

    if not clean_rows:
        return

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                ensure_analytics_tables(cur)
                for p_path, i_key, i_label, i_views, i_secs in clean_rows:
                    cur.execute(
                        """
                        INSERT INTO page_analytics (page_path, item_key, item_label, views_count, total_seconds, last_visited_at)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                        ON CONFLICT (page_path, item_key) DO UPDATE SET
                            item_label = CASE
                                WHEN EXCLUDED.item_label <> '' THEN EXCLUDED.item_label
                                ELSE page_analytics.item_label
                            END,
                            views_count = page_analytics.views_count + EXCLUDED.views_count,
                            total_seconds = page_analytics.total_seconds + EXCLUDED.total_seconds,
                            last_visited_at = NOW();
                        """,
                        (p_path, i_key, i_label, i_views, i_secs),
                    )
    finally:
        conn.close()


def get_visitor_counter_summary() -> Dict[str, Any]:
    try:
        conn = get_db_connection()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                ensure_analytics_tables(cur)
                cur.execute("SELECT COUNT(*) AS cnt FROM site_visitors;")
                unique_visitors = int((cur.fetchone() or {}).get("cnt") or 0)
                cur.execute("SELECT COALESCE(SUM(views_count), 0) AS total_views FROM page_analytics WHERE item_key = '__page__';")
                total_page_views = int((cur.fetchone() or {}).get("total_views") or 0)
                return {
                    "unique_visitors": unique_visitors,
                    "total_page_views": total_page_views,
                }
        finally:
            conn.close()
    except Exception:
        return {"unique_visitors": 0, "total_page_views": 0}


def _sort_dict_rows(rows: List[Dict[str, Any]], sort_by: str, sort_dir: str, numeric_keys: set, default_key: str) -> List[Dict[str, Any]]:
    key = sort_by if rows and sort_by in rows[0] else default_key
    reverse = (sort_dir or "desc").strip().lower() != "asc"

    def sort_key(row: Dict[str, Any]):
        val = row.get(key)
        if key in numeric_keys:
            try:
                return float(val or 0)
            except (TypeError, ValueError):
                return 0.0
        return str(val or "").lower()

    return sorted(rows, key=sort_key, reverse=reverse)


def get_analytics_dashboard_data(
    page_filter: str = "all",
    search_q: str = "",
    p_sort: str = "views_count",
    p_dir: str = "desc",
    i_sort: str = "total_seconds",
    i_dir: str = "desc",
) -> Dict[str, Any]:
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                ensure_analytics_tables(cur)
                cur.execute("SELECT COUNT(*) AS cnt FROM site_visitors;")
                unique_visitors = int((cur.fetchone() or {}).get("cnt") or 0)

                cur.execute(
                    """
                    SELECT page_path, item_label, views_count, total_seconds, last_visited_at
                    FROM page_analytics
                    WHERE item_key = '__page__'
                    ORDER BY views_count DESC, total_seconds DESC, page_path ASC;
                    """
                )
                raw_pages = [dict(r) for r in cur.fetchall()]

                cur.execute(
                    """
                    SELECT page_path, item_key, item_label, views_count, total_seconds, last_visited_at
                    FROM page_analytics
                    WHERE item_key <> '__page__'
                    ORDER BY total_seconds DESC, views_count DESC, page_path ASC;
                    """
                )
                all_items = [dict(r) for r in cur.fetchall()]

                items_by_page: Dict[str, List[Dict[str, Any]]] = {}
                for it in all_items:
                    items_by_page.setdefault(it["page_path"], []).append(it)

                total_page_views = sum(int(p.get("views_count") or 0) for p in raw_pages)
                total_page_seconds = sum(int(p.get("total_seconds") or 0) for p in raw_pages)
                denom_seconds = max(1, total_page_seconds)

                pages_out = []
                for p in raw_pages:
                    p_path = p["page_path"]
                    views = int(p.get("views_count") or 0)
                    secs = int(p.get("total_seconds") or 0)
                    avg_secs = round(secs / views, 1) if views > 0 else 0.0
                    p_items = items_by_page.get(p_path, [])
                    top_item = p_items[0]["item_label"] if p_items else "Page Overview"
                    share_pct = round((secs / denom_seconds) * 100.0, 1) if total_page_seconds > 0 else 0.0
                    pages_out.append({
                        "page_path": p_path,
                        "page_label": p.get("item_label") or p_path,
                        "views_count": views,
                        "total_seconds": secs,
                        "total_time_formatted": _format_duration_human(secs),
                        "avg_seconds": avg_secs,
                        "avg_time_formatted": _format_duration_human(int(round(avg_secs))),
                        "items_tracked": len(p_items),
                        "top_item": top_item,
                        "share_pct": share_pct,
                        "last_visited_at": p["last_visited_at"].isoformat() if p.get("last_visited_at") else "",
                    })

                p_filter = (page_filter or "all").strip()
                q_low = (search_q or "").strip().lower()
                items_out = []
                for it in all_items:
                    if p_filter and p_filter != "all" and it["page_path"] != p_filter:
                        continue
                    if q_low and (
                        q_low not in (it["page_path"] or "").lower()
                        and q_low not in (it["item_key"] or "").lower()
                        and q_low not in (it["item_label"] or "").lower()
                    ):
                        continue
                    views = int(it.get("views_count") or 0)
                    secs = int(it.get("total_seconds") or 0)
                    avg_secs = round(secs / views, 1) if views > 0 else float(secs)
                    items_out.append({
                        "page_path": it["page_path"],
                        "item_key": it["item_key"],
                        "item_label": it["item_label"],
                        "views_count": views,
                        "total_seconds": secs,
                        "total_time_formatted": _format_duration_human(secs),
                        "avg_seconds": avg_secs,
                        "avg_time_formatted": _format_duration_human(int(round(avg_secs))),
                        "last_visited_at": it["last_visited_at"].isoformat() if it.get("last_visited_at") else "",
                    })

                page_options = sorted({p["page_path"] for p in raw_pages} | {it["page_path"] for it in all_items})
                avg_per_visit = round(total_page_seconds / total_page_views, 1) if total_page_views > 0 else 0.0

                page_num_keys = {"views_count", "total_seconds", "avg_seconds", "share_pct", "items_tracked"}
                item_num_keys = {"views_count", "total_seconds", "avg_seconds"}
                pages_sorted = _sort_dict_rows(pages_out, p_sort, p_dir, page_num_keys, "views_count")
                items_sorted = _sort_dict_rows(items_out, i_sort, i_dir, item_num_keys, "total_seconds")

                return {
                    "summary": {
                        "unique_visitors": unique_visitors,
                        "total_page_views": total_page_views,
                        "total_seconds": total_page_seconds,
                        "total_time_formatted": _format_duration_human(total_page_seconds),
                        "avg_seconds_per_view": avg_per_visit,
                        "avg_time_formatted": _format_duration_human(int(round(avg_per_visit))),
                        "tracked_pages_count": len(pages_sorted),
                        "tracked_items_count": len(all_items),
                    },
                    "pages": pages_sorted,
                    "items": items_sorted,
                    "page_options": page_options,
                }
    finally:
        conn.close()


CHAT_CHANNEL_LABELS: Dict[str, str] = {
    "ollama_llm": "1. Ollama LLM (Ask Rohit AI)",
    "webllm_upload_resume": "2. WebLLM (Upload Resume)",
    "webllm_chat_support": "3. WebLLM (Chat Support)",
}

_CHAT_COMMS_ENSURED = False


def estimate_token_count(text: str) -> int:
    """Estimate LLM token count (~4 chars/token) when an upstream provider omits usage counts."""
    clean = (text or "").strip()
    if not clean:
        return 0
    return max(1, int(round(len(clean) / 4.0)))


def ensure_chat_communications_table(cur) -> None:
    """Create chat_communications table and indexes idempotently (including token columns)."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_communications (
            id SERIAL PRIMARY KEY,
            channel VARCHAR(50) NOT NULL,
            session_id VARCHAR(120) DEFAULT '',
            visitor_token VARCHAR(80) DEFAULT '',
            provider VARCHAR(60) DEFAULT '',
            model_name VARCHAR(255) DEFAULT '',
            source_mode VARCHAR(40) DEFAULT 'text',
            user_message TEXT NOT NULL DEFAULT '',
            assistant_reply TEXT NOT NULL DEFAULT '',
            status VARCHAR(40) NOT NULL DEFAULT 'success',
            latency_ms INTEGER NOT NULL DEFAULT 0,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            client_ip VARCHAR(64) DEFAULT '',
            user_agent VARCHAR(255) DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )
    for col_def in (
        "ALTER TABLE chat_communications ADD COLUMN IF NOT EXISTS prompt_tokens INTEGER NOT NULL DEFAULT 0;",
        "ALTER TABLE chat_communications ADD COLUMN IF NOT EXISTS completion_tokens INTEGER NOT NULL DEFAULT 0;",
        "ALTER TABLE chat_communications ADD COLUMN IF NOT EXISTS total_tokens INTEGER NOT NULL DEFAULT 0;",
    ):
        cur.execute(col_def)
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_comms_channel_created ON chat_communications (channel, created_at DESC);"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_comms_created ON chat_communications (created_at DESC);"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_comms_model_name ON chat_communications (LOWER(model_name));"
    )


def _ensure_chat_comms_ready(cur) -> None:
    global _CHAT_COMMS_ENSURED
    if not _CHAT_COMMS_ENSURED:
        ensure_chat_communications_table(cur)
        _CHAT_COMMS_ENSURED = True


def log_chat_communication(
    channel: str,
    user_message: str,
    assistant_reply: str,
    provider: str = "",
    model_name: str = "",
    source_mode: str = "text",
    status: str = "success",
    latency_ms: int = 0,
    session_id: str = "",
    visitor_token: str = "",
    metadata: Optional[Dict[str, Any]] = None,
    client_ip: str = "",
    user_agent: str = "",
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
) -> Optional[int]:
    """Persist one chat/AI communication interaction + token telemetry across Ollama & WebLLM channels."""
    clean_channel = (channel or "").strip().lower()
    if clean_channel not in CHAT_CHANNEL_LABELS:
        clean_channel = "ollama_llm"

    meta_dict = dict(metadata) if isinstance(metadata, dict) else {}
    p_tok = _clamp_int(prompt_tokens or meta_dict.get("prompt_tokens"), 0, 0, 5000000)
    c_tok = _clamp_int(completion_tokens or meta_dict.get("completion_tokens"), 0, 0, 5000000)
    t_tok = _clamp_int(total_tokens or meta_dict.get("total_tokens"), 0, 0, 10000000)

    inferred = False
    if p_tok == 0 and (user_message or "").strip():
        p_tok = estimate_token_count(user_message)
        inferred = True
    if c_tok == 0 and (assistant_reply or "").strip():
        c_tok = estimate_token_count(assistant_reply)
        inferred = True
    if t_tok < (p_tok + c_tok):
        t_tok = p_tok + c_tok

    if "token_source" not in meta_dict:
        meta_dict["token_source"] = "estimated" if inferred else "exact"

    meta_str = "{}"
    try:
        meta_str = json.dumps(meta_dict, ensure_ascii=False)[:8000]
    except Exception:
        meta_str = "{}"

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                _ensure_chat_comms_ready(cur)
                cur.execute(
                    """
                    INSERT INTO chat_communications (
                        channel, session_id, visitor_token, provider, model_name,
                        source_mode, user_message, assistant_reply, status,
                        latency_ms, prompt_tokens, completion_tokens, total_tokens,
                        metadata_json, client_ip, user_agent
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (
                        clean_channel[:50],
                        (session_id or "").strip()[:120],
                        (visitor_token or "").strip()[:80],
                        (provider or "").strip()[:60],
                        (model_name or "").strip()[:255],
                        (source_mode or "text").strip()[:40],
                        (user_message or "")[:12000],
                        (assistant_reply or "")[:16000],
                        (status or "success").strip()[:40],
                        _clamp_int(latency_ms, 0, 0, 600000),
                        p_tok,
                        c_tok,
                        t_tok,
                        meta_str,
                        (client_ip or "").strip()[:64],
                        (user_agent or "").strip()[:255],
                    ),
                )
                row = cur.fetchone()
                return int(row[0]) if row else None
    finally:
        conn.close()


def _build_chat_comms_where(
    channel: str = "all",
    search_q: str = "",
    status_filter: str = "all",
) -> tuple:
    clauses: List[str] = []
    params: List[Any] = []

    ch = (channel or "all").strip().lower()
    if ch and ch != "all":
        clauses.append("LOWER(channel) = %s")
        params.append(ch)

    st = (status_filter or "all").strip().lower()
    if st and st != "all":
        clauses.append("LOWER(status) = %s")
        params.append(st)

    q = (search_q or "").strip()
    if q:
        like = f"%{q}%"
        clauses.append(
            "(user_message ILIKE %s OR assistant_reply ILIKE %s OR model_name ILIKE %s "
            "OR provider ILIKE %s OR session_id ILIKE %s OR visitor_token ILIKE %s OR metadata_json ILIKE %s)"
        )
        params.extend([like, like, like, like, like, like, like])

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where_sql, tuple(params)


def _format_chat_comm_row(row: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row)
    item["channel_label"] = CHAT_CHANNEL_LABELS.get(item.get("channel", ""), item.get("channel", ""))
    try:
        meta = json.loads(item.get("metadata_json") or "{}")
    except Exception:
        meta = {}
    item["metadata"] = meta

    p_tok = int(item.get("prompt_tokens") or 0)
    c_tok = int(item.get("completion_tokens") or 0)
    t_tok = int(item.get("total_tokens") or 0)
    if p_tok == 0 and c_tok == 0 and t_tok == 0:
        # Backfill display estimate cleanly for legacy rows logged before token columns were added
        p_tok = estimate_token_count(item.get("user_message") or "")
        c_tok = estimate_token_count(item.get("assistant_reply") or "")
        t_tok = p_tok + c_tok
        item["token_source"] = "estimated"
    else:
        item["token_source"] = str(meta.get("token_source") or "exact")
    item["prompt_tokens"] = p_tok
    item["completion_tokens"] = c_tok
    item["total_tokens"] = t_tok if t_tok >= (p_tok + c_tok) else (p_tok + c_tok)
    return item


_CHAT_COMM_SORT_MAP: Dict[str, str] = {
    "id": "id",
    "created_at": "created_at",
    "channel": "LOWER(COALESCE(channel, ''))",
    "source_mode": "LOWER(COALESCE(source_mode, ''))",
    "provider": "LOWER(COALESCE(provider, ''))",
    "model_name": "LOWER(COALESCE(model_name, ''))",
    "status": "LOWER(COALESCE(status, ''))",
    "latency_ms": "latency_ms",
    "prompt_tokens": "prompt_tokens",
    "completion_tokens": "completion_tokens",
    "total_tokens": "total_tokens",
}


def list_chat_communications_paginated(
    channel: str = "all",
    search_q: str = "",
    status_filter: str = "all",
    sort_by: str = "id",
    sort_dir: str = "desc",
    page: int = 1,
    per_page: int = 10,
) -> Dict[str, Any]:
    """Return paginated chat communication logs filtered by channel, status, and search query."""
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                _ensure_chat_comms_ready(cur)
    finally:
        conn.close()

    where_sql, params = _build_chat_comms_where(channel=channel, search_q=search_q, status_filter=status_filter)
    order_sql = _build_order_by(sort_by, sort_dir, _CHAT_COMM_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="id DESC")
    pag = _paginate_query(
        from_where_sql=f"FROM chat_communications {where_sql}",
        select_cols=(
            "id, channel, session_id, visitor_token, provider, model_name, source_mode, "
            "user_message, assistant_reply, status, latency_ms, "
            "prompt_tokens, completion_tokens, total_tokens, "
            "metadata_json, client_ip, user_agent, created_at"
        ),
        order_by_sql=order_sql,
        params=params,
        page=page,
        per_page=per_page,
    )
    pag["items"] = [_format_chat_comm_row(r) for r in pag["items"]]
    return pag


def list_chat_communications(
    channel: str = "all",
    search_q: str = "",
    status_filter: str = "all",
    sort_by: str = "id",
    sort_dir: str = "desc",
) -> List[Dict[str, Any]]:
    """Return all matching chat communication logs sorted via whitelisted column map for Excel export."""
    where_sql, params = _build_chat_comms_where(channel=channel, search_q=search_q, status_filter=status_filter)
    order_sql = _build_order_by(sort_by, sort_dir, _CHAT_COMM_SORT_MAP, default_col="id", default_dir="desc", tie_breaker="id DESC")
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                _ensure_chat_comms_ready(cur)
                cur.execute(
                    f"""
                    SELECT id, channel, session_id, visitor_token, provider, model_name, source_mode,
                           user_message, assistant_reply, status, latency_ms,
                           prompt_tokens, completion_tokens, total_tokens,
                           metadata_json, client_ip, user_agent, created_at
                    FROM chat_communications
                    {where_sql}
                    ORDER BY {order_sql};
                    """,
                    params,
                )
                return [_format_chat_comm_row(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_chat_communications_summary() -> Dict[str, Any]:
    """Return counts, average latency, and exact/estimated token usage across channels and models."""
    summary: Dict[str, Any] = {
        "total": 0,
        "ollama_llm": 0,
        "webllm_upload_resume": 0,
        "webllm_chat_support": 0,
        "avg_latency_ms": 0,
        "total_prompt_tokens": 0,
        "total_completion_tokens": 0,
        "total_tokens": 0,
        "ollama_tokens": 0,
        "webllm_resume_tokens": 0,
        "webllm_support_tokens": 0,
        "per_model": [],
    }
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                _ensure_chat_comms_ready(cur)
                cur.execute(
                    """
                    SELECT channel,
                           COALESCE(NULLIF(TRIM(model_name), ''), 'rohit-fallback / unspecified') AS model_key,
                           COALESCE(NULLIF(TRIM(provider), ''), 'unknown') AS provider_key,
                           latency_ms,
                           prompt_tokens,
                           completion_tokens,
                           total_tokens,
                           user_message,
                           assistant_reply
                    FROM chat_communications;
                    """
                )
                rows = cur.fetchall()
                lat_sum = 0
                lat_cnt = 0
                model_agg: Dict[tuple, Dict[str, Any]] = {}

                for r in rows:
                    ch = r["channel"]
                    summary["total"] += 1
                    if ch in ("ollama_llm", "webllm_upload_resume", "webllm_chat_support"):
                        summary[ch] += 1

                    lat = int(r.get("latency_ms") or 0)
                    if lat > 0:
                        lat_sum += lat
                        lat_cnt += 1

                    p_tok = int(r.get("prompt_tokens") or 0)
                    c_tok = int(r.get("completion_tokens") or 0)
                    t_tok = int(r.get("total_tokens") or 0)
                    if p_tok == 0 and c_tok == 0 and t_tok == 0:
                        p_tok = estimate_token_count(r.get("user_message") or "")
                        c_tok = estimate_token_count(r.get("assistant_reply") or "")
                        t_tok = p_tok + c_tok
                    elif t_tok < (p_tok + c_tok):
                        t_tok = p_tok + c_tok

                    summary["total_prompt_tokens"] += p_tok
                    summary["total_completion_tokens"] += c_tok
                    summary["total_tokens"] += t_tok

                    if ch == "ollama_llm":
                        summary["ollama_tokens"] += t_tok
                    elif ch == "webllm_upload_resume":
                        summary["webllm_resume_tokens"] += t_tok
                    elif ch == "webllm_chat_support":
                        summary["webllm_support_tokens"] += t_tok

                    m_key = (r["model_key"], r["provider_key"], ch)
                    bucket = model_agg.get(m_key)
                    if bucket is None:
                        bucket = {
                            "model_name": r["model_key"],
                            "provider": r["provider_key"],
                            "channel": ch,
                            "channel_label": CHAT_CHANNEL_LABELS.get(ch, ch),
                            "requests": 0,
                            "prompt_tokens": 0,
                            "completion_tokens": 0,
                            "total_tokens": 0,
                            "_lat_sum": 0,
                            "_lat_cnt": 0,
                        }
                        model_agg[m_key] = bucket
                    bucket["requests"] += 1
                    bucket["prompt_tokens"] += p_tok
                    bucket["completion_tokens"] += c_tok
                    bucket["total_tokens"] += t_tok
                    if lat > 0:
                        bucket["_lat_sum"] += lat
                        bucket["_lat_cnt"] += 1

                if lat_cnt > 0:
                    summary["avg_latency_ms"] = int(round(lat_sum / lat_cnt))

                per_model: List[Dict[str, Any]] = []
                grand_total = max(1, summary["total_tokens"])
                for b in model_agg.values():
                    reqs = max(1, b["requests"])
                    b["avg_tokens"] = int(round(b["total_tokens"] / reqs))
                    b["avg_latency_ms"] = int(round(b["_lat_sum"] / b["_lat_cnt"])) if b["_lat_cnt"] > 0 else 0
                    b["share_pct"] = round((b["total_tokens"] * 100.0) / grand_total, 1)
                    del b["_lat_sum"]
                    del b["_lat_cnt"]
                    per_model.append(b)

                per_model.sort(key=lambda x: (x["total_tokens"], x["requests"]), reverse=True)
                summary["per_model"] = per_model
                return summary
    finally:
        conn.close()


def delete_chat_communication(comm_id: int) -> bool:
    """Delete a specific chat communication log entry by ID."""
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                _ensure_chat_comms_ready(cur)
                cur.execute("DELETE FROM chat_communications WHERE id = %s;", (comm_id,))
                return cur.rowcount > 0
    finally:
        conn.close()
