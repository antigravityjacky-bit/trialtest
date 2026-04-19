import pandas as pd
from database.connection import db_session


def get_all_projects(filters: dict = None) -> pd.DataFrame:
    sql = """
        SELECT p.*,
               GROUP_CONCAT(DISTINCT ptm.name || ' (' || COALESCE(ptm.role,'') || ')') AS team_members_str,
               COUNT(DISTINCT CASE WHEN m.status != 'Complete' THEN m.id END) AS open_milestones,
               COUNT(DISTINCT CASE WHEN a.status IN ('Open','In Progress')
                                    AND a.due_date < date('now') THEN a.id END) AS overdue_actions,
               COUNT(DISTINCT CASE WHEN r.status = 'Open' THEN r.id END) AS open_risks
        FROM projects p
        LEFT JOIN project_team_members ptm ON ptm.project_id = p.id
        LEFT JOIN milestones  m ON m.project_id = p.id
        LEFT JOIN action_items a ON a.project_id = p.id
        LEFT JOIN risks r ON r.project_id = p.id
        GROUP BY p.id
        ORDER BY p.priority ASC, p.name ASC
    """
    with db_session() as conn:
        df = pd.read_sql_query(sql, conn)
    if filters:
        for col, val in filters.items():
            if val and val != "All":
                df = df[df[col] == val]
    return df


def get_project_by_id(project_id: int) -> dict | None:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    return dict(row) if row else None


def get_team_members(project_id: int) -> pd.DataFrame:
    with db_session() as conn:
        return pd.read_sql_query(
            "SELECT * FROM project_team_members WHERE project_id=? ORDER BY name",
            conn, params=(project_id,)
        )


def get_workstreams(project_id: int) -> pd.DataFrame:
    with db_session() as conn:
        return pd.read_sql_query(
            "SELECT * FROM workstreams WHERE project_id=? ORDER BY name",
            conn, params=(project_id,)
        )


def get_risks(project_id: int = None, open_only: bool = False) -> pd.DataFrame:
    sql = """
        SELECT r.*, p.name AS project_name
        FROM risks r
        JOIN projects p ON p.id = r.project_id
        WHERE 1=1
    """
    params = []
    if project_id:
        sql += " AND r.project_id=?"
        params.append(project_id)
    if open_only:
        sql += " AND r.status='Open'"
    sql += " ORDER BY CASE r.probability WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END"
    with db_session() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def upsert_project(data: dict) -> int:
    allowed = {
        "name", "objective", "owner", "phase", "rag_status", "rag_rationale",
        "as_is_status", "next_steps", "start_date", "end_date",
        "budget_hkd", "spend_to_date", "pct_complete", "priority", "programme",
    }
    data = {k: v for k, v in data.items() if k in allowed or k == "id"}
    with db_session() as conn:
        if data.get("id"):
            cols = [k for k in data if k != "id"]
            set_clause = ", ".join(f"{c}=:{c}" for c in cols)
            set_clause += ", updated_at=datetime('now')"
            conn.execute(f"UPDATE projects SET {set_clause} WHERE id=:id", data)
            return data["id"]
        else:
            cols = [k for k in data if k != "id"]
            placeholders = ", ".join(f":{c}" for c in cols)
            col_list = ", ".join(cols)
            cur = conn.execute(
                f"INSERT INTO projects ({col_list}) VALUES ({placeholders})", data
            )
            return cur.lastrowid


def upsert_team_member(data: dict) -> int:
    with db_session() as conn:
        if data.get("id"):
            conn.execute("""
                UPDATE project_team_members
                SET name=:name, role=:role, email=:email, department=:department
                WHERE id=:id
            """, data)
            return data["id"]
        else:
            cur = conn.execute("""
                INSERT INTO project_team_members (project_id, name, role, email, department)
                VALUES (:project_id, :name, :role, :email, :department)
            """, data)
            return cur.lastrowid


def delete_team_member(member_id: int):
    with db_session() as conn:
        conn.execute("DELETE FROM project_team_members WHERE id=?", (member_id,))


def upsert_risk(data: dict) -> int:
    allowed = {"project_id", "title", "description", "type", "probability",
               "impact", "mitigation", "owner", "status", "raised_date"}
    data = {k: v for k, v in data.items() if k in allowed or k == "id"}
    with db_session() as conn:
        if data.get("id"):
            cols = [k for k in data if k != "id"]
            set_clause = ", ".join(f"{c}=:{c}" for c in cols)
            conn.execute(f"UPDATE risks SET {set_clause} WHERE id=:id", data)
            return data["id"]
        else:
            cols = [k for k in data if k != "id"]
            cur = conn.execute(
                f"INSERT INTO risks ({', '.join(cols)}) VALUES ({', '.join(':'+c for c in cols)})",
                data
            )
            return cur.lastrowid


def upsert_workstream(data: dict) -> int:
    with db_session() as conn:
        if data.get("id"):
            conn.execute("""
                UPDATE workstreams
                SET name=:name, lead=:lead, rag_status=:rag_status, pct_complete=:pct_complete, notes=:notes
                WHERE id=:id
            """, data)
            return data["id"]
        else:
            cur = conn.execute("""
                INSERT INTO workstreams (project_id, name, lead, rag_status, pct_complete, notes)
                VALUES (:project_id, :name, :lead, :rag_status, :pct_complete, :notes)
            """, data)
            return cur.lastrowid
