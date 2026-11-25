"""
Ejecuta un archivo .sql contra EBS usando SQLcl (incluido en la extensión SQL Developer de VS Code)
y una conexión guardada (por defecto PROSE_LATAM_DEV).

Uso:
    python ebs_query.py queries/ebs/facturas_ar.sql
    python ebs_query.py queries/ebs/facturas_ar.sql --conn OTRA_CONEXION
    python ebs_query.py -q "select sysdate from dual"

Solo ejecuta lo que hay en el archivo; los scripts con DML no hacen COMMIT salvo que el archivo lo diga.
"""
import argparse
import glob
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_CONN = "PROSE_LATAM_DEV"
HEADER = "set pagesize 200 linesize 400 feedback on timing on serveroutput on size unlimited\n"


def find_sqlcl():
    pattern = os.path.expandvars(r"%USERPROFILE%\.vscode\extensions\oracle.sql-developer-*\dbtools\sqlcl\bin\sql.exe")
    found = sorted(glob.glob(pattern))
    if not found:
        raise SystemExit("No se encontró SQLcl en la extensión SQL Developer de VS Code.")
    return found[-1]


def main():
    p = argparse.ArgumentParser(description="Ejecuta SQL en EBS vía SQLcl")
    p.add_argument("sql_file", nargs="?")
    p.add_argument("-q", "--query")
    p.add_argument("--conn", default=DEFAULT_CONN, help=f"Conexión guardada (default {DEFAULT_CONN})")
    args = p.parse_args()
    if not (args.sql_file or args.query):
        p.error("indicar sql_file o --query")

    sql = args.query or Path(args.sql_file).read_text(encoding="utf-8")
    sql = sql.rstrip()
    if args.query and not sql.endswith(";"):
        sql += ";"

    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as f:
        f.write(HEADER + sql + "\nexit\n")
        script = f.name
    try:
        r = subprocess.run([find_sqlcl(), "-S", "-name", args.conn, "@" + script])
        sys.exit(r.returncode)
    finally:
        os.remove(script)


if __name__ == "__main__":
    main()
