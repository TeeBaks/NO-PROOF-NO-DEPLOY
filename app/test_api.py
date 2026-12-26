"""Runs only when a database is available (PGHOST is set), as it is in CI."""
import io
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

if not os.environ.get("PGHOST"):
    pytest.skip("no database: set PGHOST to run these", allow_module_level=True)

from main import app, connect

SAMPLE = (Path(__file__).parent / "sample_returns.csv").read_bytes()
MAY = {"account": "Margin 1", "year": "2026", "month": "May", "gain_loss": "-1234.50"}


@pytest.fixture
def client():
    with connect() as conn:
        conn.execute("DROP TABLE IF EXISTS monthly_returns")
    return app.test_client()


def upload(client, data):
    return client.post("/import", data={"file": (io.BytesIO(data), "returns.csv")})


def test_health_and_empty_page(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
    assert "No months yet" in client.get("/").text


def test_save_then_correct_a_month(client):
    assert client.post("/returns", data=MAY).status_code == 303
    assert "-1,234.50" in client.get("/").text
    client.post("/returns", data=MAY | {"gain_loss": "99"})
    text = client.get("/proof").text
    assert "months: 1\n" in text and "gain_loss_usd: 99.00\n" in text


def test_bad_month_is_not_saved(client):
    assert client.post("/returns", data=MAY | {"gain_loss": "ten"}).status_code == 400
    assert "months: 0\n" in client.get("/proof").text


def test_import_twice_gives_the_same_proof(client):
    assert upload(client, SAMPLE).text == "saved 12 months\n"
    first = client.get("/proof").text
    upload(client, SAMPLE)
    assert client.get("/proof").text == first
    assert "gain_loss_usd: 1111.00\n" in first
    assert "1,044.90" in client.get("/").text


def test_bad_import_saves_nothing(client):
    assert upload(client, SAMPLE + b"Margin 1,2026,Mai,1,0,0\n").status_code == 400
    assert upload(client, b"\xff\xfe\x00").status_code == 400
    assert client.post("/import").status_code == 400
    assert "months: 0\n" in client.get("/proof").text


def test_account_name_cannot_inject_html(client):
    client.post("/returns", data=MAY | {"account": "<script>x</script>"})
    assert "<script>" not in client.get("/").text


def test_first_requests_in_parallel(client):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: app.test_client().get("/proof").status_code, range(24)))
    assert codes == [200] * 24
