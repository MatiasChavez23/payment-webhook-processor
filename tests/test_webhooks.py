import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.main import app
from app.security import WEBHOOK_SECRET


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test_pagos.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)
    with TestClient(app) as test_client:
        yield test_client


def signed_request_data(payload):
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    signature = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    return body, {
        "Content-Type": "application/json",
        "X-Webhook-Signature": signature,
    }


def read_saldo():
    connection = database.get_connection()
    try:
        return connection.execute(
            "SELECT saldo FROM billeteras WHERE id = 1"
        ).fetchone()[0]
    finally:
        connection.close()


def test_firma_invalida_devuelve_401(client):
    payload = {"event_id": "evt-firma", "comercio_id": 1, "monto": 100}
    body, headers = signed_request_data(payload)

    invalid = client.post(
        "/webhooks/pagos",
        content=body,
        headers={**headers, "X-Webhook-Signature": "firma-incorrecta"},
    )
    absent = client.post(
        "/webhooks/pagos",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert invalid.status_code == 401
    assert absent.status_code == 401
    assert invalid.json()["detail"] == "Firma de webhook inválida"
    assert absent.json()["detail"] == "Firma de webhook inválida"


def test_pago_nuevo_aprueba_y_suma_saldo(client):
    payload = {"event_id": "evt-nuevo", "comercio_id": 1, "monto": 275.5}
    body, headers = signed_request_data(payload)

    response = client.post("/webhooks/pagos", content=body, headers=headers)

    assert response.status_code == 200
    assert response.json()["estado"] == "aprobado"
    assert read_saldo() == 275.5


def test_reintento_duplicado_es_idempotente(client):
    payload = {"event_id": "evt-duplicado", "comercio_id": 1, "monto": 425}
    body, headers = signed_request_data(payload)

    first = client.post("/webhooks/pagos", content=body, headers=headers)
    second = client.post("/webhooks/pagos", content=body, headers=headers)

    assert first.status_code == second.status_code == 200
    assert first.json()["estado"] == "aprobado"
    assert second.json()["estado"] == "duplicado_ignorado"
    assert read_saldo() == 425


def test_comercio_inexistente_hace_rollback(client):
    payload = {"event_id": "evt-sin-comercio", "comercio_id": 999, "monto": 50}
    body, headers = signed_request_data(payload)

    response = client.post("/webhooks/pagos", content=body, headers=headers)

    connection = database.get_connection()
    try:
        event_count = connection.execute(
            "SELECT COUNT(*) FROM eventos_pago WHERE event_id = ?",
            (payload["event_id"],),
        ).fetchone()[0]
    finally:
        connection.close()

    assert response.status_code == 404
    assert event_count == 0


@pytest.mark.parametrize("monto", [0, -1])
def test_monto_negativo_devuelve_422(client, monto):
    payload = {"event_id": f"evt-monto-{monto}", "comercio_id": 1, "monto": monto}
    body, headers = signed_request_data(payload)

    response = client.post("/webhooks/pagos", content=body, headers=headers)

    assert response.status_code == 422


def test_concurrencia_mismo_event_id(client):
    payload = {"event_id": "evt-concurrente", "comercio_id": 1, "monto": 175}
    body, headers = signed_request_data(payload)

    def enviar_webhook():
        return client.post("/webhooks/pagos", content=body, headers=headers)

    with ThreadPoolExecutor(max_workers=10) as executor:
        responses = list(executor.map(lambda _: enviar_webhook(), range(10)))

    assert all(response.status_code == 200 for response in responses)
    estados = [response.json()["estado"] for response in responses]
    assert estados.count("aprobado") == 1
    assert estados.count("duplicado_ignorado") == 9
    assert read_saldo() == 175
