from database.connection import db_session


def run_seed():
    with db_session() as conn:
        _seed_projects(conn)
        _seed_team_members(conn)
        _seed_workstreams(conn)
        _seed_milestones(conn)
        _seed_risks(conn)
        _seed_project_updates(conn)
        _seed_action_items(conn)
        _seed_stakeholders(conn)
        _seed_stakeholder_links(conn)
        _seed_communication_log(conn)


def _seed_projects(conn):
    projects = [
        (1, "ERP Modernisation", "Replace legacy ERP with cloud-based SAP S/4HANA to improve operational efficiency and real-time reporting across all business units.",
         "David Chan", "Execution", "Amber",
         "Integration testing ongoing for Finance and HR modules. 2 critical interfaces delayed due to vendor resource constraints. Vendor delivered API specs 2 weeks late.",
         "1. Finalise API integration with payroll system by 30 Apr\n2. Complete UAT for Finance module\n3. Resolve data migration exceptions (1,200 records pending cleanse)",
         "2024-01-15", "2025-06-30", 14000000, 9100000, 62, 1, "Digital"),
        (2, "Customer Portal Relaunch", "Redesign and rebuild the customer self-service portal to reduce call centre volume by 30% and improve NPS by 15 points.",
         "Amy Leung", "Execution", "Green",
         "On track. Phase 2 UAT completed with 94% pass rate. Go-live scheduled for 15 May.",
         "1. Address 12 outstanding UAT defects (all minor)\n2. Prepare go-live comms plan\n3. Train frontline staff on new portal features",
         "2024-03-01", "2025-05-15", 3200000, 2500000, 78, 2, "Digital"),
        (3, "Finance Process Automation", "Automate month-end close, AP/AR reconciliation and financial reporting to reduce manual effort by 60% and close cycle from 10 to 5 days.",
         "Peter Ho", "Planning", "Green",
         "Business requirements signed off. RPA tool selection complete (UiPath). Pilot scope defined.",
         "1. Finalise detailed process maps for AP automation (due 25 Apr)\n2. Set up UiPath dev environment\n3. Schedule process owner workshops",
         "2024-06-01", "2025-09-30", 2100000, 520000, 25, 2, "Finance"),
        (4, "Data Governance Framework", "Establish enterprise data governance policies, data catalogue, and data quality standards to support analytics and regulatory compliance.",
         "Sarah Ng", "Initiation", "Red",
         "CRITICAL: Executive sponsor resigned. Framework scope disputed between IT and Finance. Timeline at risk.",
         "1. Escalate sponsor gap to Transformation Steering Committee by 22 Apr\n2. Facilitate scope alignment workshop with IT and Finance heads\n3. Revise project charter pending sponsor confirmation",
         "2024-09-01", "2026-03-31", 1100000, 110000, 10, 1, "Data & Analytics"),
        (5, "HR System Consolidation", "Consolidate 3 separate HR systems into a single Workday platform to improve people data accuracy and enable self-service HR.",
         "Tom Yip", "Execution", "Amber",
         "Workday configuration 70% complete. Benefits module delayed; vendor consultant availability issue.",
         "1. Escalate Workday consultant availability to account manager\n2. Parallel-track Benefits module configuration with Payroll\n3. Begin parallel run planning",
         "2024-02-01", "2025-08-31", 5000000, 2250000, 45, 2, "People"),
        (6, "Supply Chain Optimisation", "Optimise procurement and logistics processes through demand forecasting AI and supplier portal to reduce inventory cost by 20%.",
         "Jennifer Lam", "Closure", "Green",
         "Project 92% complete. Post-implementation review scheduled. Benefits realisation tracking active.",
         "1. Complete post-implementation review document\n2. Hand over to operations team\n3. Close out remaining 3 action items",
         "2023-07-01", "2025-04-30", 7000000, 6440000, 92, 3, "Operations"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO projects
          (id, name, objective, owner, phase, rag_status, as_is_status, next_steps,
           start_date, end_date, budget_hkd, spend_to_date, pct_complete, priority, programme)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, projects)


def _seed_team_members(conn):
    members = [
        # ERP (project 1)
        (1, "David Chan", "Project Manager", "david.chan@company.com.hk", "Transformation Office"),
        (1, "Eric Tam", "Technical Lead", "eric.tam@company.com.hk", "IT"),
        (1, "Wendy Fok", "Business Analyst", "wendy.fok@company.com.hk", "Finance"),
        (1, "SAP Consulting", "Vendor Lead", "sap.lead@sappartner.com", "External"),
        # Customer Portal (project 2)
        (2, "Amy Leung", "Project Manager", "amy.leung@company.com.hk", "Transformation Office"),
        (2, "Kevin Chow", "UX Lead", "kevin.chow@company.com.hk", "Digital"),
        (2, "Chloe Wu", "Dev Lead", "chloe.wu@company.com.hk", "IT"),
        # Finance Automation (project 3)
        (3, "Peter Ho", "Project Manager", "peter.ho@company.com.hk", "Finance"),
        (3, "RPA Developer", "UiPath Developer", "rpa@company.com.hk", "IT"),
        # Data Governance (project 4)
        (4, "Sarah Ng", "Project Manager", "sarah.ng@company.com.hk", "Transformation Office"),
        (4, "Ben Liu", "Data Architect", "ben.liu@company.com.hk", "IT"),
        # HR System (project 5)
        (5, "Tom Yip", "Project Manager", "tom.yip@company.com.hk", "HR"),
        (5, "Grace Cheung", "Workday Consultant", "grace.cheung@workday-partner.com", "External"),
        # Supply Chain (project 6)
        (6, "Jennifer Lam", "Project Manager", "jennifer.lam@company.com.hk", "Operations"),
        (6, "Mike So", "Business Analyst", "mike.so@company.com.hk", "Operations"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO project_team_members (project_id, name, role, email, department)
        VALUES (?,?,?,?,?)
    """, members)


def _seed_workstreams(conn):
    ws = [
        (1, "Finance Module", "Eric Tam", "Amber", 70),
        (1, "HR & Payroll Module", "Wendy Fok", "Red", 45),
        (1, "Data Migration", "Eric Tam", "Amber", 60),
        (1, "Training & Change", "David Chan", "Green", 80),
        (2, "UX & Design", "Kevin Chow", "Green", 95),
        (2, "Backend Development", "Chloe Wu", "Green", 85),
        (2, "Integration & Testing", "Chloe Wu", "Green", 70),
        (3, "Process Mapping", "Peter Ho", "Green", 90),
        (3, "RPA Build & Test", "RPA Developer", "Green", 10),
        (4, "Policy Framework", "Sarah Ng", "Red", 15),
        (4, "Data Catalogue", "Ben Liu", "Amber", 5),
        (5, "Core HR Config", "Tom Yip", "Green", 75),
        (5, "Benefits Module", "Grace Cheung", "Amber", 20),
        (5, "Payroll Integration", "Tom Yip", "Amber", 40),
        (6, "Demand Forecasting", "Jennifer Lam", "Green", 100),
        (6, "Supplier Portal", "Mike So", "Green", 95),
        (6, "Process Handover", "Jennifer Lam", "Green", 75),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO workstreams (project_id, name, lead, rag_status, pct_complete)
        VALUES (?,?,?,?,?)
    """, ws)


def _seed_milestones(conn):
    milestones = [
        # ERP (1)
        (1, "Project Kickoff",            "2024-01-15", "2024-01-15", "Complete",  "David Chan"),
        (1, "Blueprint Sign-off",          "2024-04-30", "2024-04-30", "Complete",  "David Chan"),
        (1, "Finance Module UAT Complete", "2025-04-30", None,         "At Risk",   "Wendy Fok"),
        (1, "HR Module UAT Complete",      "2025-05-31", None,         "Pending",   "Eric Tam"),
        (1, "Go-Live",                     "2025-06-30", None,         "Pending",   "David Chan"),
        # Customer Portal (2)
        (2, "Discovery Complete",          "2024-04-01", "2024-04-01", "Complete",  "Amy Leung"),
        (2, "Phase 1 Go-Live",             "2024-10-01", "2024-10-01", "Complete",  "Amy Leung"),
        (2, "Phase 2 UAT Passed",          "2025-04-10", "2025-04-10", "Complete",  "Chloe Wu"),
        (2, "Phase 2 Go-Live",             "2025-05-15", None,         "Pending",   "Amy Leung"),
        # Finance Automation (3)
        (3, "Process Maps Finalised",      "2025-04-25", None,         "Pending",   "Peter Ho"),
        (3, "Pilot RPA Build Complete",    "2025-07-31", None,         "Pending",   "RPA Developer"),
        (3, "Full Deployment",             "2025-09-30", None,         "Pending",   "Peter Ho"),
        # Data Governance (4)
        (4, "Project Charter Approved",    "2025-04-30", None,         "At Risk",   "Sarah Ng"),
        (4, "Policy Framework Draft",      "2025-08-31", None,         "Pending",   "Sarah Ng"),
        # HR System (5)
        (5, "Core HR Config Complete",     "2025-05-31", None,         "Pending",   "Tom Yip"),
        (5, "Benefits Module Complete",    "2025-06-30", None,         "At Risk",   "Grace Cheung"),
        (5, "Parallel Run Start",          "2025-07-15", None,         "Pending",   "Tom Yip"),
        (5, "Go-Live",                     "2025-08-31", None,         "Pending",   "Tom Yip"),
        # Supply Chain (6)
        (6, "AI Model Deployed",           "2024-12-01", "2024-12-01", "Complete",  "Jennifer Lam"),
        (6, "Supplier Portal Live",        "2025-02-28", "2025-02-28", "Complete",  "Mike So"),
        (6, "Post-Implementation Review",  "2025-04-30", None,         "Pending",   "Jennifer Lam"),
        (6, "Project Closure",             "2025-04-30", None,         "Pending",   "Jennifer Lam"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO milestones
          (project_id, name, due_date, completed_date, status, owner)
        VALUES (?,?,?,?,?,?)
    """, milestones)


def _seed_risks(conn):
    risks = [
        # ERP
        (1, "Vendor Resource Shortage", "SAP consulting team understaffed; 2 key consultants replaced mid-project", "Risk", "High", "High", "Escalate to SAP account director; add contract penalty clause", "David Chan", "Open"),
        (1, "Data Quality Issues", "1,200 legacy records with duplicate or missing fields blocking migration", "Issue", "High", "Medium", "Dedicated data cleanse sprint; Finance team allocated 2 FTE", "Wendy Fok", "Open"),
        # Customer Portal
        (2, "UAT Defect Resolution Delay", "12 outstanding defects could delay go-live if not resolved by 5 May", "Risk", "Low", "Medium", "Daily defect triage stand-up; dev team on standby", "Chloe Wu", "Open"),
        # Data Governance
        (4, "No Executive Sponsor", "Previous sponsor resigned; no replacement confirmed", "Issue", "High", "High", "Escalate to CEO office; steering committee convened 25 Apr", "Sarah Ng", "Open"),
        (4, "Scope Dispute IT vs Finance", "IT wants narrow technical scope; Finance wants enterprise-wide policy", "Risk", "High", "High", "Facilitated workshop scheduled 28 Apr with both department heads", "Sarah Ng", "Open"),
        # HR System
        (5, "Workday Consultant Availability", "Key Workday Benefits consultant booked on another client project until June", "Risk", "Medium", "High", "Engage Workday to provide alternate consultant; consider premium support", "Tom Yip", "Open"),
        (5, "Payroll Parallel Run Risk", "If Benefits delayed, parallel run cannot start on time, risking Aug go-live", "Risk", "Medium", "High", "Develop contingency plan to go-live Core HR first, Benefits phase 2", "Tom Yip", "Open"),
        # Supply Chain
        (6, "Benefits Realisation Gap", "Inventory cost reduction tracking 15% vs 20% target", "Risk", "Low", "Medium", "Review demand forecasting model parameters; additional supplier onboarding", "Jennifer Lam", "Open"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO risks
          (project_id, title, description, type, probability, impact, mitigation, owner, status)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, risks)


def _seed_project_updates(conn):
    updates = [
        # ERP
        (1, "2025-04-14", "David Chan", "Week 15 update: Integration testing 65% complete. Finance module interfaces on track; HR/Payroll facing vendor delays.", "Finance API testing passed 8/10 scenarios", "SAP consultant bandwidth — escalated to account manager", "Amber"),
        (1, "2025-03-31", "David Chan", "End of March: Data migration cleanse progressing. 800 of 1,200 exception records resolved.", "Data cleanse team making good progress", "Remaining 400 records require Finance sign-off on business rules", "Amber"),
        # Customer Portal
        (2, "2025-04-14", "Amy Leung", "Phase 2 UAT complete with 94% pass rate. 12 minor defects to resolve before go-live.", "UAT sign-off received from Customer Service Director", None, "Green"),
        # Finance Automation
        (3, "2025-04-07", "Peter Ho", "Process mapping workshops complete for AP and AR. RPA tool selection finalised — UiPath selected.", "Strong business engagement in workshops", None, "Green"),
        # Data Governance
        (4, "2025-04-14", "Sarah Ng", "CRITICAL: CFO (project sponsor) has resigned effective 11 Apr. Project on hold pending sponsor appointment.", None, "No executive sponsor. Steering committee escalation required urgently.", "Red"),
        # HR System
        (5, "2025-04-10", "Tom Yip", "Core HR configuration 75% complete. Benefits module stalled — Workday consultant unavailable until June.", "Core HR on track", "Benefits module 6-week delay risk to overall go-live", "Amber"),
        # Supply Chain
        (6, "2025-04-07", "Jennifer Lam", "92% complete. Post-implementation review draft ready for sign-off. Benefits tracking in progress.", "Demand forecasting model delivering 17% inventory reduction", "Final 3% to target — reviewing model tuning options", "Green"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO project_updates
          (project_id, update_date, author, summary, highlights, blockers, rag_status)
        VALUES (?,?,?,?,?,?,?)
    """, updates)


def _seed_action_items(conn):
    actions = [
        # ERP
        (1, "Resolve 400 data migration exceptions", "Wendy Fok", "2025-04-25", "In Progress", "High"),
        (1, "Escalate SAP consultant shortage to account director", "David Chan", "2025-04-20", "Open", "High"),
        (1, "Complete Finance module UAT test cases", "Eric Tam", "2025-04-30", "In Progress", "High"),
        # Customer Portal
        (2, "Fix 12 outstanding UAT defects", "Chloe Wu", "2025-05-05", "In Progress", "High"),
        (2, "Finalise go-live comms plan", "Amy Leung", "2025-05-01", "Open", "Medium"),
        # Finance Automation
        (3, "Complete AP process maps", "Peter Ho", "2025-04-25", "In Progress", "Medium"),
        (3, "Set up UiPath dev environment", "RPA Developer", "2025-05-01", "Open", "Medium"),
        # Data Governance
        (4, "Escalate sponsor gap to Steering Committee", "Sarah Ng", "2025-04-22", "Open", "High"),
        (4, "Schedule IT/Finance scope alignment workshop", "Sarah Ng", "2025-04-28", "Open", "High"),
        # HR System
        (5, "Contact Workday account manager re: consultant", "Tom Yip", "2025-04-18", "Open", "High"),
        (5, "Draft contingency plan for Benefits module delay", "Tom Yip", "2025-04-25", "Open", "High"),
        # Supply Chain
        (6, "Finalise post-implementation review document", "Jennifer Lam", "2025-04-28", "In Progress", "Medium"),
        (6, "Complete project closure checklist", "Jennifer Lam", "2025-04-30", "Open", "Low"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO action_items (project_id, title, owner, due_date, status, priority)
        VALUES (?,?,?,?,?,?)
    """, actions)


def _seed_stakeholders(conn):
    stakeholders = [
        (1, "CEO", "C-Suite", "ceo@company.com.hk", "", "Decision Maker", "Monthly", "2025-03-01"),
        (2, "CFO", "C-Suite", "cfo@company.com.hk", "", "Decision Maker", "Monthly", "2025-02-14"),
        (3, "COO", "C-Suite", "coo@company.com.hk", "", "Decision Maker", "Monthly", "2025-04-01"),
        (4, "IT Director", "IT", "it.director@company.com.hk", "", "Sponsor", "Fortnightly", "2025-04-07"),
        (5, "Finance Director", "Finance", "finance.director@company.com.hk", "", "Sponsor", "Fortnightly", "2025-03-24"),
        (6, "HR Director", "HR", "hr.director@company.com.hk", "", "Sponsor", "Fortnightly", "2025-04-14"),
        (7, "Operations Director", "Operations", "ops.director@company.com.hk", "", "Sponsor", "Fortnightly", "2025-04-10"),
        (8, "David Chan", "Transformation Office", "david.chan@company.com.hk", "9111 2222", "Workstream Lead", "Weekly", "2025-04-14"),
        (9, "Amy Leung", "Transformation Office", "amy.leung@company.com.hk", "9222 3333", "Workstream Lead", "Weekly", "2025-04-14"),
        (10, "Sarah Ng", "Transformation Office", "sarah.ng@company.com.hk", "9333 4444", "Workstream Lead", "Weekly", "2025-04-14"),
        (11, "Tom Yip", "HR", "tom.yip@company.com.hk", "9444 5555", "Workstream Lead", "Weekly", "2025-04-10"),
        (12, "Jennifer Lam", "Operations", "jennifer.lam@company.com.hk", "9555 6666", "Workstream Lead", "Weekly", "2025-04-07"),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO stakeholders
          (id, role, department, email, phone, engagement_level,
           communication_frequency, last_contact_date, name)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, [(s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8]) for s in
          [(i+1, s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[0])
           for i, s in enumerate(stakeholders)]])

    # Re-insert with correct column order
    conn.execute("DELETE FROM stakeholders")
    conn.executemany("""
        INSERT INTO stakeholders
          (id, name, role, department, email, phone, engagement_level,
           communication_frequency, last_contact_date)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, [(i+1, s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7])
          for i, s in enumerate(stakeholders)])


def _seed_stakeholder_links(conn):
    links = [
        # CEO linked to all
        (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6),
        # CFO → ERP, Finance Automation, Data Governance
        (2, 1), (2, 3), (2, 4),
        # COO → Supply Chain, HR
        (3, 5), (3, 6),
        # IT Director → ERP, Customer Portal, Data Governance
        (4, 1), (4, 2), (4, 4),
        # Finance Director → ERP, Finance Automation
        (5, 1), (5, 3),
        # HR Director → HR System
        (6, 5),
        # Operations Director → Supply Chain
        (7, 6),
        # Project managers linked to their projects
        (8, 1), (9, 2), (10, 4), (11, 5), (12, 6),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO stakeholder_project_links (stakeholder_id, project_id)
        VALUES (?,?)
    """, links)


def _seed_communication_log(conn):
    logs = [
        (1, 1, "2025-03-01", "Meeting", "Monthly steering committee. ERP progress reviewed.", "Follow up on SAP consultant issue"),
        (2, 3, "2025-02-14", "Meeting", "Finance Automation briefing to CFO. Budget approved.", "CFO to nominate Finance process owner"),
        (4, 1, "2025-04-07", "Teams", "ERP technical review. Interface specs discussed.", "IT Director to review API documentation"),
        (5, 3, "2025-03-24", "Meeting", "Finance Automation scope walkthrough.", "Finance Director to assign 2 FTE for UAT"),
        (6, 5, "2025-04-14", "Meeting", "HR System progress update. Benefits module delay discussed.", None),
        (7, 6, "2025-04-10", "Email", "Supply Chain post-implementation review draft shared.", "COO to approve closure by 30 Apr"),
        (8, 1, "2025-04-14", "Meeting", "Weekly ERP project team stand-up.", None),
        (9, 2, "2025-04-14", "Meeting", "Customer Portal go-live readiness review.", None),
    ]
    conn.executemany("""
        INSERT OR IGNORE INTO communication_log
          (stakeholder_id, project_id, contact_date, method, summary, follow_up)
        VALUES (?,?,?,?,?,?)
    """, logs)
