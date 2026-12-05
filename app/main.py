from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException

from app.database import init_db
from app.schemas import WebhookRequest, WebhookResponse
from app.security import validar_firma_webhook
from app.service import ComercioNoExisteError, procesar_pago


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Payment Webhook Processor", lifespan=lifespan)


@app.post(
    "/webhooks/pagos",
    response_model=WebhookResponse,
    dependencies=[Depends(validar_firma_webhook)],
)
def recibir_webhook(payload: WebhookRequest) -> WebhookResponse:
    try:
        estado = procesar_pago(
            payload.event_id,
            payload.comercio_id,
            payload.monto,
        )
    except ComercioNoExisteError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    return WebhookResponse(event_id=payload.event_id, estado=estado)
