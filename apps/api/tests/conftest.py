import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings


@pytest.fixture(scope="session")
def test_engine():
    # NullPool: cada checkout abre uma conexao asyncpg nova (sem reuso entre
    # loops). Evita "attached to a different loop", ja que cada teste roda
    # em seu proprio event loop (asyncio_mode=auto, escopo por funcao) mas
    # este engine e' criado uma unica vez, de forma sincrona, na sessao.
    return create_async_engine(settings.database_url, poolclass=NullPool)


@pytest.fixture
async def db_session(test_engine):
    """Isola cada teste numa transacao externa que e' sempre revertida no final,
    mesmo quando o codigo testado chama `db.commit()` de verdade (ex:
    `generate_pricelist`). Sem isso, servicos que commitam explicitamente
    gravariam dados de teste permanentemente no banco de desenvolvimento
    compartilhado a cada execucao da suite (ja aconteceu: carriers/margin_policies
    de teste se acumulavam a cada `pytest` rodado).

    Usa o padrao de savepoint aninhado: a sessao roda dentro de uma
    transacao externa (never commitada); um SAVEPOINT interno absorve os
    `commit()` do codigo testado, e e recriado automaticamente apos cada um
    (via o evento `after_transaction_end`) para continuar interceptando.
    """
    async with test_engine.connect() as conn:
        outer_tx = await conn.begin()
        session_factory = async_sessionmaker(bind=conn, expire_on_commit=False)
        session = session_factory()

        nested = await conn.begin_nested()

        @event.listens_for(session.sync_session, "after_transaction_end")
        def _restart_savepoint(sync_session, transaction):
            nonlocal nested
            if not nested.is_active:
                nested = conn.sync_connection.begin_nested()

        try:
            yield session
        finally:
            await session.close()
            await outer_tx.rollback()
