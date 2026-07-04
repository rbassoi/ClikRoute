# ClikMatch

Sistema de monitoramento de margem LCR (Least Cost Routing) para operadoras/ISPs: cruza CDRs
(bilhetes de chamada) com tabelas de custo de fornecedores de atacado e tabelas de venda ao
cliente final, calculando margem liquida por chamada e detectando rotas prejudiciais e desvios
por atraso de portabilidade numerica.

Ver [Projeto.md](Projeto.md) para a especificacao original.

## Stack

- **Banco**: PostgreSQL 16 (Docker) + Redis 7 (Docker, fila/cache)
- **Backend**: Python / FastAPI (API de ingestao + engine de calculo + worker assincrono via `arq`)
- **Frontend**: Next.js (App Router) + Tailwind + React Query + Recharts

## Estrutura

```
infra/docker-compose.yml   # orquestracao de todos os servicos
apps/api/                  # FastAPI: routers, services (engine de calculo), models, alembic
apps/web/                  # Next.js: dashboard, upload de CSV, listagem de chamadas
```

## Subindo o ambiente

1. Copie o `.env.example` para `.env` na raiz do projeto e ajuste os segredos:
   ```
   cp .env.example .env
   ```
2. Suba o banco e o cache primeiro para aplicar as migrations:
   ```
   cd infra
   docker compose --env-file ../.env -p clikroute up -d postgres redis
   ```
3. Aplique as migrations (schema completo: tabelas, indices, view e functions SQL):
   ```
   cd ../apps/api
   python -m venv .venv && ./.venv/Scripts/pip install -r requirements.txt   # (ou source .venv/bin/activate no Linux/Mac)
   ./.venv/Scripts/python -m alembic upgrade head
   ```
4. Crie o usuario admin inicial (usa `ADMIN_EMAIL`/`ADMIN_PASSWORD` do `.env`):
   ```
   ./.venv/Scripts/python scripts/seed_admin.py
   ```
5. Suba o resto da stack (API, worker, frontend):
   ```
   cd ../../infra
   docker compose --env-file ../.env -p clikroute up -d --build
   ```
6. Acesse o dashboard em `http://localhost:3011` (ou a porta definida em `WEB_PORT`) e faca
   login com o usuario semeado no passo 4.

Portas padrao usadas neste projeto (ajustaveis no `.env` caso conflitem com outros servicos):
Postgres `5437`, Redis `6380`, API `8001`, Web `3011`.

## Fluxo de uso (Fase 1 - Batch Simulator)

1. Na tela **Upload**, cadastre uma operadora e envie o CSV de tarifario de custo
   (`prefix, rate_per_minute, billing_increment, effective_from, effective_to`).
2. Envie o CSV de tabela de venda (`account_id, destination_prefix, price_per_minute, billing_increment`).
3. Envie o CSV de CDRs (`call_id, account_id, carrier_tech_identifier, destination_number,
   was_ported, original_carrier, current_carrier, duration_seconds`) — processado de forma
   assincrona por um worker `arq`.
4. O **Dashboard** atualiza automaticamente via WebSocket (Postgres `LISTEN/NOTIFY`) assim que o
   lote termina, mostrando receita, custo, margem e rotas com desvio.
5. A tela **Chamadas** lista o detalhe de cada CDR processado, com filtros de "sem margem" e
   "desvio de rota".

Arquivos de exemplo para teste em `apps/api/tests/fixtures/`.

## Fase 2 (stub)

`POST /webhooks/softswitch/call-ended` recebe um evento de fim de chamada equivalente a uma
linha de CDR (autenticado por header `X-Webhook-Secret`) e reaproveita o mesmo motor de calculo
usado pelo upload de CSV — o mesmo caminho de codigo atende tanto o modo batch quanto o modo
quase-tempo-real.

## Recursos inspirados no MatchLCR

Analisados a partir de https://www.matchlcr.com/products e portados para o nosso sistema:

- **Routing Tables** (`/routing-tables`, pagina `Roteamento`): tabelas de politica de LCR
  versionadas (draft/active/archived), com clonagem e regras por prefixo/operadora/conta. Uma
  chamada faturada por operadora diferente da politica ativa tambem conta como desvio de rota
  (`policy_carrier_id` em `call_margin_logs`).
- **Intelligent Pricelist Generation** (`/margin-policies`, `/accounts/{id}/pricelist/generate`,
  secao "Pricelist" na tela de Upload): margem global com overrides por prefixo/regiao/pais (o
  mais especifico vence), gera `selling_rates` automaticamente a partir do menor custo elegivel.
- **Detailed CDR Insights**: `GET /reports/calls` ganhou filtros por `prefix` e `carrier_id`;
  cada chamada agora registra a regiao resolvida e as taxas de custo/venda por minuto realmente
  aplicadas.
- **Billing Portal** (`/billing/*`, pagina `Billing`): saldo e limite de credito por conta
  (cliente) e por operadora, pre-pago/pos-pago, com alerta visual de estouro de limite.
- **Rules Engine de alta performance e AI Assistant**: fora de escopo deste MVP (exigem
  infraestrutura dedicada nao justificada pelo volume atual).

## Integracao real com FreeSWITCH

Um container FreeSWITCH real (`safarov/freeswitch`, ja que a imagem oficial `signalwire/freeswitch`
exige `docker login`) roda como serviço `freeswitch` no compose, configurado para enviar CDRs
reais (via `mod_json_cdr`) para `POST /integrations/freeswitch/cdr/{token}` — endpoint dedicado
que reaproveita 100% do pipeline existente (`arq` → `margin_calculator.process_cdr`).

Detalhes tecnicos resolvidos durante a implementacao:
- `mod_json_cdr` nao envia headers HTTP customizados **e** sempre acrescenta `?uuid=<call-uuid>`
  a URL configurada usando `?` (nao `&`) — por isso o token de autenticacao vai no **path**
  (`/cdr/{token}`), nao em query string.
- O Content-Type enviado e sempre `application/x-www-form-urlencoded`, mesmo com
  `encode-values=false` (que produz o corpo como JSON cru) — o endpoint le o body manualmente
  via `json.loads`, sem depender do Content-Type.
- O dialplan de teste usa um **contexto dedicado** (`dialplan/clikroute.xml`, contexto
  `clikroute`), evitando as extensoes de demo do contexto `default` vanilla (`tod_example`,
  `holiday_example`, todas com `continue="true"`) que capturavam a chamada antes de chegar numa
  extensao customizada.

Para reproduzir o teste ponta a ponta (requer uma carrier `trunk_test_freeswitch` com tarifa/
selling-rate cadastradas, cobrindo o prefixo `5511`):
```
docker exec clikroute-freeswitch-1 fs_cli -x "originate loopback/9000/clikroute &echo()"
```
O CDR resultante aparece em `call_margin_logs` processado pelo mesmo engine de margem.

Avaliacao (sem implementacao) de uma integracao com **Kamailio** como SIP proxy/dispatcher em
`docs/kamailio-integration.md`.

## Testes

```
cd apps/api
./.venv/Scripts/python -m pytest tests/ -v
```

## Notas de seguranca (MVP)

- O JWT fica em um cookie legivel por JavaScript (nao `httpOnly`) de proposito: o WebSocket de
  realtime precisa do token como query param (handshake de WS no browser nao permite header
  `Authorization` custom) e o client-side fetch precisa le-lo para montar o header `Bearer`. Para
  producao, considere endurecer trocando por um proxy server-side (Route Handlers) para todas as
  chamadas, mantendo um cookie `httpOnly` separado para sessao.
- CORS da API esta liberado para qualquer origem (`allow_origins=["*"]`) para simplificar o MVP;
  restrinja para a origem real do frontend antes de ir para producao.
