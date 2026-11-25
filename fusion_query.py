"""
Ejecuta un SELECT contra Oracle Fusion vía BI Publisher (data model XXPROSQLEXECTION.xdm),
el mismo mecanismo que usa azerpapi/lib/execute_query.py (BIQuery).

Uso:
    python fusion_query.py DEV4 queries/fusion/facturas_ar.sql
    python fusion_query.py DEV4 queries/fusion/facturas_ar.sql --csv
    python fusion_query.py DEV4 -q "SELECT sysdate FROM dual"
    python fusion_query.py PROD queries/fusion/x.sql --yes-prod

Credenciales: connections.json de esta carpeta -> conexión ERP_BI_REPORT del entorno.
"""
import argparse
import base64
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import os

import requests
import xmltodict

BASE_DIR = Path(__file__).resolve().parent
# Entornos y credenciales propios de db_tools (connections.json, ignorado por git).
# Se puede apuntar a otro archivo con la variable FUSION_CONNECTIONS_FILE.
CONNECTIONS_FILE = Path(os.getenv("FUSION_CONNECTIONS_FILE", BASE_DIR / "connections.json"))
OUTPUT_DIR = BASE_DIR / "output"

CONNECTION_NAME = "ERP_BI_REPORT"
REPORT_PATH = "/Custom/Extracts/XXPROSQLEXECTION.xdm"
QUERY_PARAMS = ("query1", "query2", "query3")  # el data model recibe el SQL en base64 partido en 3
CHUNK_SIZE = 21820
TIMEOUT = 300


# ------------------------------------------------------------------
def get_connection(env):
    if not CONNECTIONS_FILE.exists():
        raise SystemExit(f"No existe {CONNECTIONS_FILE}. Copiar connections.example.json a connections.json y completar.")
    with open(CONNECTIONS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    for inst in data["instances"]:
        if inst["instance_name"] == env:
            for conn in inst["connections"]:
                if conn["connection_name"] == CONNECTION_NAME:
                    return conn
    envs = [i["instance_name"] for i in data["instances"]]
    raise SystemExit(f"No existe {CONNECTION_NAME} para '{env}'. Entornos: {', '.join(envs)}")


def clean_sql(sql):
    sql = sql.strip().rstrip(";").strip()
    # sacar comentarios para validar el tipo de sentencia
    body = re.sub(r"--[^\n]*|/\*.*?\*/", "", sql, flags=re.S).strip()
    if not re.match(r"(?is)^(select|with)\b", body):
        raise SystemExit("Solo se permiten consultas SELECT / WITH.")
    return sql


def build_envelope(sql, username, password):
    b64 = base64.b64encode(sql.encode("utf-8")).decode("utf-8")
    chunks = [b64[i:i + CHUNK_SIZE] for i in range(0, len(b64), CHUNK_SIZE)]
    if len(chunks) > len(QUERY_PARAMS):
        raise SystemExit("El SQL es demasiado largo para el data model (máx. ~48 KB).")
    chunks += [""] * (len(QUERY_PARAMS) - len(chunks))

    params = "".join(
        f"<v2:item><v2:dataType>STRING</v2:dataType><v2:name>{name}</v2:name>"
        f"<v2:values><v2:item>{value}</v2:item></v2:values></v2:item>"
        for name, value in zip(QUERY_PARAMS, chunks)
    )
    return (
        '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:v2="http://xmlns.oracle.com/oxp/service/v2"><soapenv:Header/><soapenv:Body>'
        "<v2:runDataModel><v2:reportRequest>"
        "<v2:attributeFormat>Text</v2:attributeFormat>"
        "<v2:byPassCache>True</v2:byPassCache>"
        "<v2:flattenXML>True</v2:flattenXML>"
        f"<v2:parameterNameValues><v2:listOfParamNameValues>{params}</v2:listOfParamNameValues></v2:parameterNameValues>"
        f"<v2:reportAbsolutePath>{REPORT_PATH}</v2:reportAbsolutePath>"
        "<v2:sizeOfDataChunkDownload>-1</v2:sizeOfDataChunkDownload>"
        "</v2:reportRequest>"
        f"<v2:userID>{escape(username)}</v2:userID><v2:password>{escape(password)}</v2:password>"
        "</v2:runDataModel></soapenv:Body></soapenv:Envelope>"
    )


def run_query(env, sql):
    conn = get_connection(env)
    envelope = build_envelope(sql, conn["username"], conn["password"])
    resp = requests.post(
        conn["connection_url"],
        data=envelope.encode("utf-8"),
        headers={"Content-Type": "text/xml;charset=UTF-8"},
        auth=(conn["username"], conn["password"]),
        timeout=TIMEOUT,
    )
    if resp.status_code in (401, 403):
        raise SystemExit(f"Login rechazado ({resp.status_code}) en {env}: revisar username/password en {CONNECTIONS_FILE.name}.")
    try:
        body = xmltodict.parse(resp.content)["soapenv:Envelope"]["soapenv:Body"]
    except Exception:
        raise SystemExit(f"Respuesta inesperada ({resp.status_code}) de {conn['connection_url']}: {resp.text[:300]}")
    if resp.status_code != 200:
        fault = body.get("soapenv:Fault", {}).get("faultstring", resp.text[:500])
        raise SystemExit(f"Error BI Publisher ({resp.status_code}): {fault}")

    report = body["runDataModelResponse"]["runDataModelReturn"]["reportBytes"] or ""
    result = xmltodict.parse(base64.b64decode(report)) if report else {}
    rowset = (result or {}).get("ROWSET") or {}
    rows = rowset.get("ROW") or []
    if isinstance(rows, dict):
        rows = [rows]
    return [{k: (v if v is not None else "") for k, v in r.items()} for r in rows]


# ------------------------------------------------------------------
def print_table(rows, max_width=40):
    if not rows:
        print("(sin filas)")
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    fmt = lambda v: str(v)[:max_width]
    widths = {c: max(len(c), *(len(fmt(r.get(c, ""))) for r in rows)) for c in cols}
    print(" | ".join(c.ljust(widths[c]) for c in cols))
    print("-+-".join("-" * widths[c] for c in cols))
    for r in rows:
        print(" | ".join(fmt(r.get(c, "")).ljust(widths[c]) for c in cols))


def save_csv(rows, name):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{name}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)
    return path


def main():
    p = argparse.ArgumentParser(description="Ejecuta SELECT en Oracle Fusion vía BI Publisher")
    p.add_argument("env", help="Entorno de connections.json (DEV4, TEST, PROD, ...)")
    p.add_argument("sql_file", nargs="?", help="Archivo .sql")
    p.add_argument("-q", "--query", help="SQL inline en lugar de archivo")
    p.add_argument("--csv", action="store_true", help="Guardar resultado en output/")
    p.add_argument("--yes-prod", action="store_true", help="Confirmar ejecución en PROD")
    args = p.parse_args()

    env = args.env.upper()
    if env == "PROD" and not args.yes_prod:
        raise SystemExit("Ejecución en PROD: agregar --yes-prod para confirmar.")
    if not (args.sql_file or args.query):
        p.error("indicar sql_file o --query")

    sql = clean_sql(args.query or Path(args.sql_file).read_text(encoding="utf-8"))

    t0 = time.monotonic()
    rows = run_query(env, sql)
    elapsed = time.monotonic() - t0

    print_table(rows)
    print(f"\n{len(rows)} fila(s) - {elapsed:.2f}s - entorno {env}")
    if args.csv and rows:
        name = Path(args.sql_file).stem if args.sql_file else "query"
        print(f"CSV: {save_csv(rows, name)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
