import os
from typing import Any, Dict, List, Optional
import psycopg2
import psycopg2.extras
from werkzeug.security import check_password_hash, generate_password_hash


def get_db_config() -> Dict[str, Any]:
    return {
        "db_type": os.getenv("DB_TYPE", "postgres"),
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", "Admin@123"),
        "dbname": os.getenv("DB_NAME", "rohitjain-resume"),
    }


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
    "5. Direct Contact: +91 8946919241 (Call/WhatsApp), engrohitjain5@gmail.com. Never quote pricing in chat; refer pricing requests to direct contact."
)


DEFAULT_WEBLLM_SETTINGS: Dict[str, Any] = {
    "id": 1,
    "model_id": "SmolLM2-360M-Instruct-q4f16_1-MLC",
    "temperature": 0.15,
    "top_p": 0.90,
    "max_tokens": 350,
    "repetition_penalty": 1.08,
    "context_window_turns": 6,
    "enable_profile_rag": True,
    "approx_asset_size_label": "~230 MB (376 MB VRAM)",
    "system_prompt": DEFAULT_WEBLLM_SYSTEM_PROMPT,
    "updated_by": "system",
}


def get_db_connection(dbname: Optional[str] = None):
    cfg = get_db_config()
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        dbname=dbname or cfg["dbname"],
        connect_timeout=5,
    )


def ensure_database_exists() -> None:
    cfg = get_db_config()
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


def init_db_and_seed(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure PostgreSQL database, schema, id=1 super_admin, and initial resumes exist."""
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
                        approx_asset_size_label, system_prompt, updated_by
                    ) VALUES (1, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'system')
                    ON CONFLICT (id) DO NOTHING;
                    """,
                    (
                        DEFAULT_WEBLLM_SETTINGS["model_id"],
                        DEFAULT_WEBLLM_SETTINGS["temperature"],
                        DEFAULT_WEBLLM_SETTINGS["top_p"],
                        DEFAULT_WEBLLM_SETTINGS["max_tokens"],
                        DEFAULT_WEBLLM_SETTINGS["repetition_penalty"],
                        DEFAULT_WEBLLM_SETTINGS["context_window_turns"],
                        DEFAULT_WEBLLM_SETTINGS["enable_profile_rag"],
                        DEFAULT_WEBLLM_SETTINGS["approx_asset_size_label"],
                        DEFAULT_WEBLLM_SETTINGS["system_prompt"],
                    ),
                )

                # Seed id = 1 Super Admin user
                cur.execute("SELECT id FROM users WHERE id = 1;")
                if not cur.fetchone():
                    admin_username = os.getenv("ADMIN_USERNAME", "superadmin").strip() or "superadmin"
                    admin_email = os.getenv("ADMIN_EMAIL", "engrohitjain5@gmail.com").strip() or "engrohitjain5@gmail.com"
                    admin_password = os.getenv("ADMIN_PASSWORD", "Admin@123")
                    pw_hash = generate_password_hash(admin_password)
                    cur.execute(
                        """
                        INSERT INTO users (id, username, email, full_name, password_hash, role, is_active)
                        VALUES (1, %s, %s, %s, %s, 'super_admin', TRUE)
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (admin_username, admin_email, "Rohit Jain (Super Admin)", pw_hash),
                    )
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
    ident = (identifier or "").strip()
    if not ident or not password:
        return None
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, username, email, full_name, password_hash, role, is_active, created_at, last_login_at
                    FROM users
                    WHERE (LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s))
                    LIMIT 1;
                    """,
                    (ident, ident),
                )
                user = cur.fetchone()
                if not user or not user["is_active"]:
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


def list_resumes(search_q: str = "", status_filter: str = "all") -> List[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        clauses: List[str] = []
        params: List[Any] = []
        q = (search_q or "").strip()
        if q:
            like = f"%{q}%"
            clauses.append(
                "(r.full_name ILIKE %s OR r.professional_title ILIKE %s OR r.email ILIKE %s "
                "OR r.location ILIKE %s OR r.primary_skills ILIKE %s OR r.services_offered ILIKE %s)"
            )
            params.extend([like, like, like, like, like, like])
        st = (status_filter or "all").strip().lower()
        if st and st != "all":
            clauses.append("LOWER(r.status) = %s")
            params.append(st)

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT r.*, u.username AS created_by_username
                FROM resumes r
                LEFT JOIN users u ON r.created_by_user_id = u.id
                {where_sql}
                ORDER BY r.id ASC;
                """,
                tuple(params),
            )
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def get_resume(resume_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM resumes WHERE id = %s;", (resume_id,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def create_resume(data: Dict[str, Any], user_id: int) -> Dict[str, Any]:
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
                        (data.get("resume_pdf_url") or "/static/Resume_Original_Rohit_Jain.pdf").strip(),
                        (data.get("source") or "admin_entry").strip(),
                        (data.get("status") or "active").strip(),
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


def list_audit_logs(limit: int = 20) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT id, user_id, username, action, details, created_at FROM admin_audit_logs ORDER BY id DESC LIMIT %s;",
                (limit,),
            )
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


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


def get_webllm_settings() -> Dict[str, Any]:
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
                cur.execute("SELECT * FROM webllm_settings WHERE id = 1;")
                row = cur.fetchone()
                if row:
                    cfg = dict(row)
                    cfg["temperature"] = round(float(cfg.get("temperature", 0.15)), 3)
                    cfg["top_p"] = round(float(cfg.get("top_p", 0.90)), 3)
                    cfg["repetition_penalty"] = round(float(cfg.get("repetition_penalty", 1.08)), 3)
                    if cfg.get("updated_at") is not None:
                        cfg["updated_at"] = cfg["updated_at"].isoformat()
                    return cfg
        finally:
            conn.close()
    except Exception:
        pass
    return dict(DEFAULT_WEBLLM_SETTINGS)


def update_webllm_settings(data: Dict[str, Any], updated_by: str = "admin") -> Dict[str, Any]:
    if str(data.get("reset_default") or "").lower() in ("1", "true", "yes"):
        payload = dict(DEFAULT_WEBLLM_SETTINGS)
    else:
        custom_model = (data.get("custom_model_id") or "").strip()
        selected_model = (data.get("model_id") or "").strip()
        model_id = custom_model or selected_model or DEFAULT_WEBLLM_SETTINGS["model_id"]

        raw_prompt = (data.get("system_prompt") or "").strip()
        system_prompt = raw_prompt if raw_prompt else DEFAULT_WEBLLM_SYSTEM_PROMPT

        raw_rag = data.get("enable_profile_rag")
        enable_rag = str(raw_rag).lower() in ("1", "true", "on", "yes")

        payload = {
            "model_id": model_id[:250],
            "temperature": _clamp_float(data.get("temperature"), 0.15, 0.0, 1.5),
            "top_p": _clamp_float(data.get("top_p"), 0.90, 0.1, 1.0),
            "max_tokens": _clamp_int(data.get("max_tokens"), 350, 64, 2048),
            "repetition_penalty": _clamp_float(data.get("repetition_penalty"), 1.08, 1.0, 1.5),
            "context_window_turns": _clamp_int(data.get("context_window_turns"), 6, 1, 20),
            "enable_profile_rag": enable_rag,
            "approx_asset_size_label": ((data.get("approx_asset_size_label") or "~700 MB").strip())[:45] or "~700 MB",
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
                    ) VALUES (1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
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
