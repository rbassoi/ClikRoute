from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.arq_pool import start_pool, stop_pool
from app.core.events import start_listener, stop_listener
from app.routers import (
    auth,
    billing,
    carrier_accounts,
    carrier_agreements,
    carriers,
    cdr_upload,
    integrations_freeswitch,
    margin_policies,
    reports,
    routing_tables,
    selling_rates,
    tariffs,
    uploads,
    webhooks,
    ws,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_listener()
    await start_pool()
    yield
    await stop_pool()
    await stop_listener()


app = FastAPI(title="ClikMatch", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(carriers.router)
app.include_router(carrier_accounts.router)
app.include_router(carrier_agreements.router)
app.include_router(tariffs.router)
app.include_router(selling_rates.router)
app.include_router(cdr_upload.router)
app.include_router(uploads.router)
app.include_router(reports.router)
app.include_router(webhooks.router)
app.include_router(ws.router)
app.include_router(routing_tables.router)
app.include_router(margin_policies.router)
app.include_router(billing.router)
app.include_router(integrations_freeswitch.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
