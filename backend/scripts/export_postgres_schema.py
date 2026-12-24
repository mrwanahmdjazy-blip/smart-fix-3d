"""Export a PostgreSQL migration (tables, indexes, constraints) from the SQLAlchemy models,
then append Row Level Security helper policies for user-owned tables.

Run from the backend folder:  .venv/Scripts/python.exe scripts/export_postgres_schema.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", "sqlite:///" + str(ROOT / "smartfix.db").replace("\\", "/"))

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import AddConstraint, CreateIndex, CreateTable, ForeignKeyConstraint

from app import models  # noqa: F401  (registers all tables)
from app.db import Base

OUT = ROOT / "migrations" / "001_initial.sql"
dialect = postgresql.dialect()

RLS_TABLES = {
    "profiles": "user_id",
    "diagnostics": "user_id",
    "diagnostic_images": "diagnostic_id",
    "diagnostic_observations": "diagnostic_id",
    "diagnostic_reports": "diagnostic_id",
    "notifications": "user_id",
    "user_favorites": "user_id",
    "saved_devices": "user_id",
}

lines: list[str] = [
    "-- SMART FIX 3D - initial PostgreSQL schema (generated from app/models.py)",
    "-- Usage: psql \"$DATABASE_URL\" -f migrations/001_initial.sql",
    "-- Row Level Security below assumes Supabase-style roles: anon + authenticated with JWT claim `sub` = user id.",
    "-- The FastAPI backend connects with the service/owner role and additionally enforces ownership in every query.",
    "",
]

fk_statements: list[str] = []
for table in Base.metadata.sorted_tables:
    # Defer foreign keys until every table exists (handles the device_models <-> three_d_assets cycle).
    fks = [c for c in table.constraints if isinstance(c, ForeignKeyConstraint)]
    for c in fks:
        table.constraints.discard(c)
    ddl = str(CreateTable(table).compile(dialect=dialect)).strip()
    lines.append(ddl + ";\n")
    for c in fks:
        fk_statements.append(str(AddConstraint(c).compile(dialect=dialect)).strip() + ";")
    for index in sorted(table.indexes, key=lambda i: i.name or ""):
        lines.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
    if table.indexes:
        lines.append("")
lines += ["-- ================= Foreign keys ==============================", *fk_statements, ""]
lines += [
    "-- ================= Row Level Security =========================",
    "ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;",
    "CREATE POLICY profiles_owner ON profiles FOR ALL TO authenticated",
    "  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);",
    "",
    "ALTER TABLE diagnostics ENABLE ROW LEVEL SECURITY;",
    "CREATE POLICY diagnostics_owner ON diagnostics FOR ALL TO authenticated",
    "  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);",
    "",
]
for tbl, fk in [
    ("diagnostic_images", "diagnostic_id"),
    ("diagnostic_observations", "diagnostic_id"),
    ("diagnostic_reports", "diagnostic_id"),
]:
    lines += [
        f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;",
        f"CREATE POLICY {tbl}_owner ON {tbl} FOR ALL TO authenticated",
        f"  USING (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = {tbl}.{fk} AND d.user_id::text = auth.uid()::text))",
        f"  WITH CHECK (EXISTS (SELECT 1 FROM diagnostics d WHERE d.id = {tbl}.{fk} AND d.user_id::text = auth.uid()::text));",
        "",
    ]
for tbl in ["notifications", "user_favorites", "saved_devices"]:
    lines += [
        f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;",
        f"CREATE POLICY {tbl}_owner ON {tbl} FOR ALL TO authenticated",
        "  USING (user_id::text = auth.uid()::text) WITH CHECK (user_id::text = auth.uid()::text);",
        "",
    ]
lines += [
    "-- Public read-only catalog and knowledge tables",
    "ALTER TABLE devices ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE manufacturers ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE device_models ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE components ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE three_d_assets ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE asset_versions ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE knowledge_articles ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE knowledge_references ENABLE ROW LEVEL SECURITY;",
    "CREATE POLICY catalog_read_devices ON devices FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY catalog_read_mfr ON manufacturers FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY catalog_read_models ON device_models FOR SELECT TO anon, authenticated USING (is_supported = true);",
    "CREATE POLICY catalog_read_components ON components FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY catalog_read_assets ON three_d_assets FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY catalog_read_versions ON asset_versions FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY knowledge_read_articles ON knowledge_articles FOR SELECT TO anon, authenticated USING (true);",
    "CREATE POLICY knowledge_read_refs ON knowledge_references FOR SELECT TO anon, authenticated USING (true);",
    "",
    "-- Tables without client policies (service role only): users, ai_usage_logs, audit_logs.",
    "-- Enable RLS with no permissive policies so anon/authenticated get no direct access.",
]
for tbl in ["users", "ai_usage_logs", "audit_logs"]:
    lines.append(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
lines.append("")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(Base.metadata.sorted_tables)} tables)")
