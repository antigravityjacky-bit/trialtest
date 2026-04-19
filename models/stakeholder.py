import pandas as pd
from database.connection import db_session

FREQUENCY_DAYS = {
    "Weekly": 7,
    "Fortnightly": 14,
    "Monthly": 30,
    "Ad Hoc": 999,
}


def get_stakeholders(project_id: int = None) -> pd.DataFrame:
    sql = """
        SELECT s.*,
               CAST(julianday('now') - julianday(s.last_contact_date) AS INTEGER) AS days_since_contact,
               GROUP_CONCAT(DISTINCT p.name) AS projects
        FROM stakeholders s
        LEFT JOIN stakeholder_project_links spl ON spl.stakeholder_id = s.id
        LEFT JOIN projects p ON p.id = spl.project_id
        {where}
        GROUP BY s.id
        ORDER BY days_since_contact DESC NULLS LAST
    """
    where = f"WHERE spl.project_id = {int(project_id)}" if project_id else ""
    with db_session() as conn:
        df = pd.read_sql_query(sql.format(where=where), conn)

    df["days_since_contact"] = pd.to_numeric(df["days_since_contact"], errors="coerce").fillna(999).astype(int)

    def is_overdue(row):
        threshold = FREQUENCY_DAYS.get(row["communication_frequency"], 30)
        return row["days_since_contact"] > threshold

    df["is_overdue"] = df.apply(is_overdue, axis=1)
    return df


def get_stakeholder_by_id(stakeholder_id: int) -> dict | None:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM stakeholders WHERE id=?", (stakeholder_id,)).fetchone()
    return dict(row) if row else None


def get_communication_log(stakeholder_id: int = None, project_id: int = None) -> pd.DataFrame:
    sql = """
        SELECT cl.*, s.name AS stakeholder_name, p.name AS project_name
        FROM communication_log cl
        JOIN stakeholders s ON s.id = cl.stakeholder_id
        LEFT JOIN projects p ON p.id = cl.project_id
        WHERE 1=1
    """
    params = []
    if stakeholder_id:
        sql += " AND cl.stakeholder_id=?"
        params.append(stakeholder_id)
    if project_id:
        sql += " AND cl.project_id=?"
        params.append(project_id)
    sql += " ORDER BY cl.contact_date DESC"
    with db_session() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def get_project_links(stakeholder_id: int) -> list[int]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT project_id FROM stakeholder_project_links WHERE stakeholder_id=?",
            (stakeholder_id,)
        ).fetchall()
    return [r[0] for r in rows]


def upsert_stakeholder(data: dict) -> int:
    allowed = {"name", "role", "department", "email", "phone", "engagement_level",
               "communication_frequency", "last_contact_date", "next_touchpoint_date", "notes"}
    data = {k: v for k, v in data.items() if k in allowed or k == "id"}
    with db_session() as conn:
        if data.get("id"):
            cols = [k for k in data if k != "id"]
            set_clause = ", ".join(f"{c}=:{c}" for c in cols)
            conn.execute(f"UPDATE stakeholders SET {set_clause} WHERE id=:id", data)
            return data["id"]
        else:
            cols = [k for k in data if k != "id"]
            cur = conn.execute(
                f"INSERT INTO stakeholders ({', '.join(cols)}) VALUES ({', '.join(':'+c for c in cols)})",
                data
            )
            return cur.lastrowid


def set_project_links(stakeholder_id: int, project_ids: list[int]):
    with db_session() as conn:
        conn.execute("DELETE FROM stakeholder_project_links WHERE stakeholder_id=?", (stakeholder_id,))
        conn.executemany(
            "INSERT INTO stakeholder_project_links (stakeholder_id, project_id) VALUES (?,?)",
            [(stakeholder_id, pid) for pid in project_ids]
        )


def log_contact(stakeholder_id: int, project_id: int | None, contact_date: str,
                method: str, summary: str, follow_up: str, logged_by: str):
    with db_session() as conn:
        conn.execute("""
            INSERT INTO communication_log
              (stakeholder_id, project_id, contact_date, method, summary, follow_up, logged_by)
            VALUES (?,?,?,?,?,?,?)
        """, (stakeholder_id, project_id, contact_date, method, summary, follow_up, logged_by))
        conn.execute(
            "UPDATE stakeholders SET last_contact_date=? WHERE id=?",
            (contact_date, stakeholder_id)
        )


def count_overdue() -> int:
    df = get_stakeholders()
    return int(df["is_overdue"].sum())
