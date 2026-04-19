import pandas as pd
from database.connection import db_session


def get_milestones(project_id: int = None, upcoming_days: int = None) -> pd.DataFrame:
    sql = """
        SELECT m.*, p.name AS project_name, p.rag_status AS project_rag
        FROM milestones m
        JOIN projects p ON p.id = m.project_id
        WHERE 1=1
    """
    params = []
    if project_id:
        sql += " AND m.project_id=?"
        params.append(project_id)
    if upcoming_days:
        sql += " AND m.due_date BETWEEN date('now') AND date('now', ?)"
        params.append(f"+{upcoming_days} days")
    sql += " ORDER BY m.due_date ASC"
    with db_session() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def auto_update_overdue(conn=None):
    sql = """
        UPDATE milestones
        SET status='Overdue'
        WHERE status='Pending' AND due_date < date('now')
    """
    if conn:
        conn.execute(sql)
    else:
        with db_session() as c:
            c.execute(sql)


def upsert_milestone(data: dict) -> int:
    allowed = {"project_id", "name", "due_date", "completed_date", "status", "description", "owner"}
    data = {k: v for k, v in data.items() if k in allowed or k == "id"}
    with db_session() as conn:
        if data.get("id"):
            cols = [k for k in data if k != "id"]
            set_clause = ", ".join(f"{c}=:{c}" for c in cols)
            conn.execute(f"UPDATE milestones SET {set_clause} WHERE id=:id", data)
            return data["id"]
        else:
            cols = [k for k in data if k != "id"]
            cur = conn.execute(
                f"INSERT INTO milestones ({', '.join(cols)}) VALUES ({', '.join(':'+c for c in cols)})",
                data
            )
            return cur.lastrowid
