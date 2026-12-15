"""MySQL data-access layer (PyMySQL). All queries are parameterized."""
import contextlib
import re
from datetime import date
from typing import Any, Dict, List, Optional

import pymysql
from pymysql.cursors import DictCursor

from config import (DB_CONFIG, DB_NAME, DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME,
                    SCHEMA_PATH)
from utils.security import hash_password, verify_password

DEFAULT_BRANDS = [  # name, tier, brand_factor
    ("Titan", "Mid-range", 1.00),
    ("Casio", "Value", 1.02),
    ("Seiko", "Premium", 1.06),
    ("Fossil", "Mid-range", 0.93),
    ("Timex", "Value", 0.92),
    ("Citizen", "Premium", 1.04),
    ("Other", "Value", 0.85),
]

SORT_OPTIONS = {
    "Newest first": "e.created_at DESC, e.id DESC",
    "Estimated price: High to Low": "e.estimated_price DESC, e.id DESC",
    "Estimated price: Low to High": "e.estimated_price ASC, e.id DESC",
}

ESTIMATION_SELECT = """
    SELECT e.id, b.name AS brand, e.brand_id, e.model_name, e.category,
           e.condition_grade AS `condition`, e.purchase_price, e.purchase_date,
           e.age_days, e.age_years, e.has_box, e.has_invoice, e.depreciation_pct,
           e.estimated_price, e.value_difference, e.image_path, e.record_source,
           e.source_note, e.created_at
    FROM watch_estimations e JOIN watch_brands b ON b.id = e.brand_id
"""


# ---------------------------------------------------------------- connection
def _connect(with_db: bool = True):
    kw = dict(DB_CONFIG, charset="utf8mb4", cursorclass=DictCursor, autocommit=False)
    if with_db:
        kw["database"] = DB_NAME
    return pymysql.connect(**kw)


@contextlib.contextmanager
def connection(with_db: bool = True):
    conn = _connect(with_db)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query(sql: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
    with connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params or ())
        return list(cur.fetchall())


def execute(sql: str, params: Optional[tuple] = None) -> int:
    """Run INSERT/UPDATE/DELETE. Returns lastrowid for inserts, else affected rows."""
    with connection() as conn, conn.cursor() as cur:
        affected = cur.execute(sql, params or ())
        return cur.lastrowid or affected


def check_connection() -> bool:
    with connection(with_db=False) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        return cur.fetchone()["ok"] == 1


# ------------------------------------------------------------------ bootstrap
def init_database() -> None:
    """Create database + tables from schema.sql, then seed admin, brands, reference data."""
    script = SCHEMA_PATH.read_text(encoding="utf-8")
    script = re.sub(r"--.*", "", script)
    statements = [s.strip() for s in script.split(";") if s.strip()]
    with connection(with_db=False) as conn, conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)

    if not query("SELECT id FROM users LIMIT 1"):
        execute("INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'admin')",
                (DEFAULT_ADMIN_USERNAME, hash_password(DEFAULT_ADMIN_PASSWORD)))
    if not query("SELECT id FROM watch_brands LIMIT 1"):
        for name, tier, factor in DEFAULT_BRANDS:
            execute("INSERT INTO watch_brands (name, tier, brand_factor) VALUES (%s, %s, %s)",
                    (name, tier, factor))

    from utils.seed_data import seed_reference_data  # local import avoids circularity
    seed_reference_data()


# ---------------------------------------------------------------------- users
def authenticate(username: str, password: str) -> Optional[Dict[str, Any]]:
    rows = query("SELECT id, username, password_hash, role FROM users WHERE username = %s", (username,))
    if rows and verify_password(password, rows[0]["password_hash"]):
        return rows[0]
    return None


def change_password(user_id: int, new_password: str) -> None:
    execute("UPDATE users SET password_hash = %s WHERE id = %s", (hash_password(new_password), user_id))


# --------------------------------------------------------------------- brands
def list_brands(active_only: bool = True) -> List[Dict[str, Any]]:
    sql = "SELECT id, name, tier, brand_factor, is_active, created_at FROM watch_brands"
    if active_only:
        sql += " WHERE is_active = 1"
    return query(sql + " ORDER BY (name = 'Other'), name")


def add_brand(name: str, tier: str, factor: float) -> int:
    return execute("INSERT INTO watch_brands (name, tier, brand_factor) VALUES (%s, %s, %s)",
                   (name.strip(), tier, factor))


def update_brand(brand_id: int, tier: str, factor: float, active: bool) -> int:
    return execute("UPDATE watch_brands SET tier = %s, brand_factor = %s, is_active = %s WHERE id = %s",
                   (tier, factor, int(active), brand_id))


def delete_brand(brand_id: int) -> int:
    return execute("DELETE FROM watch_brands WHERE id = %s", (brand_id,))


def brand_usage(brand_id: int) -> int:
    return query("SELECT COUNT(*) AS n FROM watch_estimations WHERE brand_id = %s", (brand_id,))[0]["n"]


# ---------------------------------------------------------------- estimations
def insert_estimation(d: Dict[str, Any]) -> int:
    return execute(
        """INSERT INTO watch_estimations
           (user_id, brand_id, model_name, category, condition_grade, purchase_price, purchase_date,
            age_days, age_years, has_box, has_invoice, depreciation_pct, estimated_price,
            value_difference, image_path, record_source, source_note)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (d.get("user_id"), d["brand_id"], d["model_name"], d["category"], d["condition"],
         d["purchase_price"], d["purchase_date"], d["age_days"], d["age_years"],
         int(d["has_box"]), int(d["has_invoice"]), d["depreciation_pct"], d["estimated_price"],
         d["value_difference"], d.get("image_path"), d.get("record_source", "USER"),
         d.get("source_note")))


_UPDATABLE = {"model_name", "category", "condition_grade", "purchase_price", "purchase_date",
              "age_days", "age_years", "has_box", "has_invoice", "depreciation_pct",
              "estimated_price", "value_difference", "brand_id"}


def update_estimation(est_id: int, fields: Dict[str, Any]) -> int:
    cols = [c for c in fields if c in _UPDATABLE]
    if not cols:
        return 0
    sql = "UPDATE watch_estimations SET " + ", ".join(f"{c} = %s" for c in cols) + " WHERE id = %s"
    return execute(sql, tuple(fields[c] for c in cols) + (est_id,))


def _source_clause(source: Optional[str], params: list, prefix: str = "WHERE") -> str:
    if source in ("USER", "REFERENCE"):
        params.append(source)
        return f" {prefix} e.record_source = %s"
    return ""


def fetch_estimations(search: str = "", condition: str = "All", date_from: Optional[date] = None,
                      date_to: Optional[date] = None, source: Optional[str] = None,
                      sort: str = "Newest first", limit: Optional[int] = None) -> List[Dict[str, Any]]:
    where, params = [], []
    if search.strip():
        like = f"%{search.strip()}%"
        where.append("(b.name LIKE %s OR e.model_name LIKE %s)")
        params += [like, like]
    if condition and condition != "All":
        where.append("e.condition_grade = %s")
        params.append(condition)
    if date_from:
        where.append("DATE(e.created_at) >= %s")
        params.append(date_from)
    if date_to:
        where.append("DATE(e.created_at) <= %s")
        params.append(date_to)
    if source in ("USER", "REFERENCE"):
        where.append("e.record_source = %s")
        params.append(source)
    sql = ESTIMATION_SELECT + (" WHERE " + " AND ".join(where) if where else "")
    sql += " ORDER BY " + SORT_OPTIONS.get(sort, SORT_OPTIONS["Newest first"])
    if limit:
        sql += " LIMIT %s"
        params.append(int(limit))
    return query(sql, tuple(params))


def get_estimation(est_id: int) -> Optional[Dict[str, Any]]:
    rows = query(ESTIMATION_SELECT + " WHERE e.id = %s", (est_id,))
    return rows[0] if rows else None


def delete_estimation(est_id: int) -> int:
    return execute("DELETE FROM watch_estimations WHERE id = %s", (est_id,))


def delete_estimations(ids: List[int]) -> int:
    if not ids:
        return 0
    marks = ",".join(["%s"] * len(ids))
    return execute(f"DELETE FROM watch_estimations WHERE id IN ({marks})", tuple(int(i) for i in ids))


# ----------------------------------------------------------------- statistics
def get_stats(source: Optional[str] = None) -> Dict[str, Any]:
    params: list = []
    clause = _source_clause(source, params)
    row = query(
        f"""SELECT COUNT(*) AS total, COALESCE(AVG(e.estimated_price),0) AS avg_est,
                   COALESCE(MAX(e.estimated_price),0) AS max_est,
                   COALESCE(SUM(e.purchase_price),0) AS total_original,
                   COALESCE(SUM(e.estimated_price),0) AS total_estimated,
                   COALESCE(AVG(e.depreciation_pct),0) AS avg_dep
            FROM watch_estimations e{clause}""", tuple(params))[0]
    top = query(ESTIMATION_SELECT + (" WHERE e.record_source = %s" if source in ("USER", "REFERENCE") else "")
                + " ORDER BY e.estimated_price DESC LIMIT 1",
                (source,) if source in ("USER", "REFERENCE") else ())
    row["top_watch"] = f"{top[0]['brand']} {top[0]['model_name']}" if top else "-"
    return {k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in row.items()}


def _grouped(select_group: str, group_expr: str, source: Optional[str], order: str) -> List[Dict[str, Any]]:
    params: list = []
    clause = _source_clause(source, params)
    sql = f"""SELECT {select_group} AS grp, COUNT(*) AS n,
                     AVG(e.estimated_price) AS avg_est, AVG(e.purchase_price) AS avg_orig,
                     AVG(e.depreciation_pct) AS avg_dep
              FROM watch_estimations e JOIN watch_brands b ON b.id = e.brand_id{clause}
              GROUP BY {group_expr} ORDER BY {order}"""
    return query(sql, tuple(params))


def brand_stats(source: Optional[str] = None):
    return _grouped("b.name", "b.name", source, "n DESC, grp")


def condition_stats(source: Optional[str] = None):
    return _grouped("e.condition_grade", "e.condition_grade", source,
                    "FIELD(e.condition_grade,'Excellent','Good','Fair','Poor')")


def monthly_activity(source: Optional[str] = None):
    params: list = []
    clause = _source_clause(source, params)
    return query(
        f"""SELECT DATE_FORMAT(e.created_at, '%%Y-%%m') AS month, COUNT(*) AS n,
                   AVG(e.estimated_price) AS avg_est, AVG(e.depreciation_pct) AS avg_dep
            FROM watch_estimations e{clause}
            GROUP BY DATE_FORMAT(e.created_at, '%%Y-%%m') ORDER BY month""", tuple(params))
