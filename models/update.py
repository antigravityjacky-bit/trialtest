import pandas as pd
from database.connection import db_session


def get_updates(project_id: int = None) -> pd.DataFrame:
    sql = """
        SELECT pu.*, p.name AS project_name
        FROM project_updates pu
        JOIN projects p ON p.id = pu.project_id
        {where}
        ORDER BY pu.update_date DESC
    """
    where = f"WHERE pu.project_id={int(project_id)}" if project_id else ""
    with db_session() as conn:
        return pd.read_sql_query(sql.format(where=where), conn)


def add_update(data: dict) -> int:
    with db_session() as conn:
        cur = conn.execute("""
            INSERT INTO project_updates
              (project_id, update_date, author, summary, highlights, blockers, rag_status)
            VALUES (:project_id, :update_date, :author, :summary, :highlights, :blockers, :rag_status)
        """, data)
        if data.get("rag_status"):
            conn.execute(
                "UPDATE projects SET rag_status=?, updated_at=datetime('now') WHERE id=?",
                (data["rag_status"], data["project_id"])
            )
        return cur.lastrowid


def get_action_items(project_id: int = None, status_filter: list = None) -> pd.DataFrame:
    sql = """
        SELECT a.*, p.name AS project_name,
               CASE WHEN a.due_date < date('now') AND a.status IN ('Open','In Progress')
                    THEN 1 ELSE 0 END AS is_overdue
        FROM action_items a
        LEFT JOIN projects p ON p.id = a.project_id
        WHERE 1=1
    """
    params = []
    if project_id:
        sql += " AND a.project_id=?"
        params.append(project_id)
    if status_filter:
        placeholders = ",".join("?" * len(status_filter))
        sql += f" AND a.status IN ({placeholders})"
        params.extend(status_filter)
    sql += " ORDER BY CASE a.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, a.due_date ASC"
    with db_session() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def upsert_action_item(data: dict) -> int:
    allowed = {"project_id", "update_id", "title", "description", "owner",
               "due_date", "status", "priority", "closed_at"}
    data = {k: v for k, v in data.items() if k in allowed or k == "id"}
    with db_session() as conn:
        if data.get("id"):
            cols = [k for k in data if k != "id"]
            set_clause = ", ".join(f"{c}=:{c}" for c in cols)
            conn.execute(f"UPDATE action_items SET {set_clause} WHERE id=:id", data)
            return data["id"]
        else:
            cols = [k for k in data if k != "id"]
            cur = conn.execute(
                f"INSERT INTO action_items ({', '.join(cols)}) VALUES ({', '.join(':'+c for c in cols)})",
                data
            )
            return cur.lastrowid


def count_overdue_actions() -> int:
    with db_session() as conn:
        return conn.execute("""
            SELECT COUNT(*) FROM action_items
            WHERE status IN ('Open','In Progress') AND due_date < date('now')
        """).fetchone()[0]
