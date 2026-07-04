import json
import uuid

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, ValidationError

from app.core.arq_pool import get_pool
from app.core.config import settings

router = APIRouter(prefix="/integrations/freeswitch", tags=["integrations"])


class FreeswitchVariables(BaseModel):
    # Tolerante: o JSON do mod_json_cdr tem dezenas de chaves; so extraimos o necessario.
    model_config = ConfigDict(extra="ignore")
    uuid: str | None = None
    billsec: str | None = None
    duration: str | None = None
    destination_number: str | None = None
    # Variaveis customizadas injetadas pelo nosso dialplan de teste (prefixo "clikroute_" para
    # nao colidir com nenhuma variavel interna do FreeSWITCH):
    clikroute_account_id: str | None = None
    clikroute_carrier_tech_identifier: str | None = None
    clikroute_destination_number: str | None = None


class FreeswitchCdr(BaseModel):
    model_config = ConfigDict(extra="ignore")
    variables: FreeswitchVariables


@router.post("/cdr/{token}", status_code=202)
async def freeswitch_cdr(token: str, request: Request):
    """Recebe o CDR nativo do mod_json_cdr do FreeSWITCH.

    O token vai no PATH (nao query string): mod_json_cdr sempre acrescenta `?uuid=<call-uuid>`
    a URL configurada, usando `?` em vez de `&` -- se o token fosse um query param, a URL final
    ficaria `...?token=X?uuid=Y` (segundo `?` interpretado como parte literal do valor de
    `token`, quebrando a comparacao). Tambem le o body manualmente (em vez de deixar o FastAPI
    validar via Content-Type): mod_json_cdr envia JSON cru mesmo com `encode-values=false`, mas
    o header Content-Type continua `application/x-www-form-urlencoded` (quirk confirmado do
    modulo), o que faria o parsing automatico baseado em Content-Type falhar.
    """
    if token != settings.webhook_default_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    body = await request.body()
    try:
        raw = json.loads(body)
        payload = FreeswitchCdr.model_validate(raw)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid FreeSWITCH CDR payload: {exc}")

    v = payload.variables
    call_id = v.uuid

    account_id: uuid.UUID | None = None
    if v.clikroute_account_id:
        try:
            account_id = uuid.UUID(v.clikroute_account_id)
        except ValueError:
            account_id = None

    carrier = v.clikroute_carrier_tech_identifier
    destination = v.clikroute_destination_number or v.destination_number

    dur_raw = v.billsec or v.duration or "0"
    try:
        duration_seconds = int(dur_raw)
    except ValueError:
        duration_seconds = 0

    if not (call_id and account_id and carrier and destination):
        # CDR sem as variaveis de dominio (chamada nao instrumentada pelo nosso dialplan) -- ignora.
        raise HTTPException(status_code=422, detail="Missing clikroute_* CDR fields")

    mapped = {
        "call_id": call_id,
        "account_id": str(account_id),
        "carrier_tech_identifier": carrier,
        "destination_number": destination,
        "was_ported": False,
        "original_carrier": None,
        "current_carrier": None,
        "duration_seconds": duration_seconds,
    }
    await get_pool().enqueue_job("process_single_cdr", mapped)
    return {"status": "accepted", "call_id": call_id}
