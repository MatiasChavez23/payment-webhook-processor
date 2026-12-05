import hashlib
import hmac
import os

from fastapi import Header, HTTPException, Request


WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "secreto_super_seguro_123")


async def validar_firma_webhook(
    request: Request,
    firma: str | None = Header(default=None, alias="X-Webhook-Signature"),
) -> None:
    if firma is None:
        raise HTTPException(status_code=401, detail="Firma de webhook inválida")

    cuerpo = await request.body()
    firma_esperada = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        cuerpo,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(firma, firma_esperada):
        raise HTTPException(status_code=401, detail="Firma de webhook inválida")
