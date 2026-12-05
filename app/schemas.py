from pydantic import BaseModel, ConfigDict, Field


class WebhookRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    comercio_id: int
    monto: float = Field(gt=0)


class WebhookResponse(BaseModel):
    event_id: str
    estado: str
