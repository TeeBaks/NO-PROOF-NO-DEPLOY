"""Trading returns: the app that has to prove it can be recovered."""
import os

import psycopg
from flask import Flask, Response, redirect, render_template, request

from returns import MONTHS, parse_month, proof, read_csv, totals

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # refuse uploads over 1 MB

SCHEMA = """
CREATE TABLE IF NOT EXISTS monthly_returns (
    account      text           NOT NULL,
    year         integer        NOT NULL,
    month        integer        NOT NULL CHECK (month BETWEEN 1 AND 12),
    gain_loss    numeric(14, 2) NOT NULL,
    interest_usd numeric(14, 2) NOT NULL CHECK (interest_usd >= 0),
    interest_cad numeric(14, 2) NOT NULL CHECK (interest_cad >= 0),
    PRIMARY KEY (account, year, month)
)
"""
# The primary key allows one row per account and month, so saving a month twice corrects it.
SAVE = """
INSERT INTO monthly_returns VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (account, year, month) DO UPDATE SET
    gain_loss = EXCLUDED.gain_loss,
    interest_usd = EXCLUDED.interest_usd,
    interest_cad = EXCLUDED.interest_cad
"""


def connect():
    # The address, user and password come from PGHOST, PGUSER, PGPASSWORD and PGDATABASE.
    return psycopg.connect(connect_timeout=3)


def ensure_table(conn):
    # The lock stops two new Pods from creating the table at the same moment.
    conn.execute("SELECT pg_advisory_xact_lock(4201)")
    conn.execute(SCHEMA)


def save(rows):
    # One transaction: either every row is saved or none is.
    with connect() as conn:
        ensure_table(conn)
        with conn.cursor() as cur:
            cur.executemany(SAVE, rows)


def load():
    with connect() as conn:
        ensure_table(conn)
        return conn.execute(
            "SELECT account, year, month, gain_loss, interest_usd, interest_cad"
            " FROM monthly_returns ORDER BY account, year, month").fetchall()


def page(error=None):
    rows = load()
    accounts = {}
    for row in rows:
        accounts.setdefault((row[0], row[1]), []).append(row)
    groups = [{"account": a, "year": y, "rows": r, "totals": totals(r)}
              for (a, y), r in accounts.items()]
    return render_template("index.html", groups=groups, total=totals(rows), months=MONTHS,
                           error=error, version=os.environ.get("APP_VERSION", "dev"))


@app.get("/")
def index():
    return page()


@app.post("/returns")
def save_month():
    try:
        row = parse_month(request.form)
    except ValueError as error:
        return page(str(error)), 400
    save([row])
    return redirect("/", code=303)


@app.post("/import")
def import_csv():
    upload = request.files.get("file")
    try:
        if upload is None:
            raise ValueError("choose a CSV file")
        rows = read_csv(upload.read().decode("utf-8-sig"))
    except UnicodeDecodeError:
        return Response("not a CSV text file\n", 400, mimetype="text/plain")
    except ValueError as error:
        return Response(f"{error}\n", 400, mimetype="text/plain")
    save(rows)
    return Response(f"saved {len(rows)} months\n", mimetype="text/plain")


@app.get("/proof")
def show_proof():
    return Response(proof(load()), mimetype="text/plain")


@app.get("/healthz")
def healthz():
    # Liveness: no database call, or a database outage would restart healthy Pods.
    return "ok"


@app.get("/readyz")
def readyz():
    # Readiness: take no traffic while the database is unreachable.
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return "database not reachable", 503
    return "ready"
