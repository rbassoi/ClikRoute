# Avaliação: Integração com Kamailio

Este documento avalia como o Kamailio se encaixaria na arquitetura do ClikMatch, em contraste
com a integração real já implementada com FreeSWITCH (ver
[integrations_freeswitch.py](../apps/api/app/routers/integrations_freeswitch.py) e
`infra/freeswitch/`). Diferente do FreeSWITCH, esta seção é uma **avaliação escrita**, sem
provisionamento de infraestrutura real — o pedido original distinguia explicitamente "avaliar"
(Kamailio) de "implementar" (FreeSWITCH).

## O que é o Kamailio e onde ele se encaixa

Kamailio é um **SIP proxy/servidor** (não um softswitch de mídia como o FreeSWITCH) — ele roteia
sinalização SIP (INVITE, BYE, etc.) sem processar áudio/RTP diretamente. Isso o torna adequado
para ficar **na frente de vários FreeSWITCH/gateways**, decidindo para qual instância enviar cada
chamada, enquanto o FreeSWITCH (ou Asterisk/OpenSIPS) continua sendo quem efetivamente estabelece
a mídia e gera o CDR ao final.

Dois módulos do Kamailio são diretamente relevantes para LCR:

- **`dispatcher`**: mantém uma lista de gateways/destinos (carregada de um arquivo ou tabela
  `htable`) e escolhe um deles por chamada, com algoritmos de balanceamento (round-robin, peso,
  hash) e failover automático se um destino ficar indisponível (`ds_is_from_list`,
  `ds_select_dst`).
- **`htable` / `rtjson` / `http_client`**: permitem que o roteamento use dados **externos**
  (não apenas uma lista estática) — o `htable` pode ser populado via API HTTP ou MI (Management
  Interface), e o módulo `http_client` permite que o próprio Kamailio faça uma requisição HTTP
  síncrona (ex: para a nossa API) durante o processamento de um INVITE, antes de decidir a rota.

## Duas arquiteturas possíveis

### A) Abordagem atual: decide-depois (post-call, a que já implementamos)

```
Chamada -> FreeSWITCH decide a rota (ou já vem de um gateway fixo) -> chamada acontece
        -> CDR é gerado no hangup -> enviado ao nosso backend -> margem calculada
```

É exatamente o modelo do endpoint `/integrations/freeswitch/cdr` e do webhook genérico
`/webhooks/softswitch/call-ended`: o roteamento já aconteceu, e o sistema audita **depois** se a
rota usada foi a melhor (via `is_route_deviation`, `best_possible_cost`, `policy_carrier_id`).
Vantagem: zero impacto de latência na chamada, arquitetura simples (webhook fire-and-forget).
Desvantagem: uma rota ruim só é detectada **depois** que a chamada já ocorreu — não dá para
bloquear ou redirecionar em tempo real.

### B) Abordagem alternativa: decide-antes (pre-call, com Kamailio na frente)

```
Chamada chega no Kamailio -> Kamailio consulta nossa API (http_client, síncrono) perguntando
  "qual o carrier mais barato/permitido para este destino e esta conta?"
-> nossa API responde com o carrier/gateway (mesma lógica de find_cheapest_eligible_tariff e
   routing_engine.resolve_policy_carrier já implementadas em
   apps/api/app/services/tariff_resolver.py e routing_engine.py)
-> Kamailio usa dispatcher para rotear o INVITE para o gateway escolhido
-> chamada acontece -> CDR ainda é enviado ao final para fins de auditoria/billing
```

Isso tornaria o roteamento **prescritivo em tempo real** (o sistema decide a rota antes da
chamada, não apenas audita depois) e permitiria bloquear ativamente rotas deficitárias antes que
aconteçam — algo que hoje só é sinalizado retroativamente via `is_route_deviation`.

## Trade-offs

| | Decide-depois (atual) | Decide-antes (Kamailio + `http_client`) |
|---|---|---|
| Latência adicionada à chamada | Nenhuma | 1 requisição HTTP síncrona por INVITE (tipicamente poucos ms, mas é um novo ponto de falha síncrono no caminho de sinalização) |
| Complexidade operacional | Baixa (webhook fire-and-forget) | Média/alta (novo componente SIP em produção, exige tuning de timeout/fallback no Kamailio se a API estiver lenta/fora) |
| Capacidade de bloquear rota ruim | Não (só audita depois) | Sim (pode recusar/desviar antes da chamada) |
| Ponto único de falha | Não introduz (CDR chega depois, sem bloquear a chamada) | Sim — se a API cair, o `dispatcher` precisa ter uma política de fallback (ex: rota padrão) para não derrubar todas as chamadas |
| Reaproveitamento de código | Total (mesmo `margin_calculator.process_cdr`) | Parcial — a decisão de rota reaproveitaria `tariff_resolver`/`routing_engine`, mas exigiria um endpoint HTTP novo, síncrono e de baixa latência (diferente do fluxo assíncrono via `arq` usado hoje) |

## Recomendação

Para o estágio atual do produto (MVP com volume moderado, foco em visibilidade/auditoria de
margem), a abordagem **decide-depois** já implementada é a mais adequada: é o padrão descrito no
próprio `Projeto.md` (Fase 1 batch, Fase 2 quase-tempo-real via webhook) e evita introduzir uma
dependência síncrona em tempo real de chamada. O Kamailio como camada de decisão pre-call vale a
pena como evolução futura **apenas se** houver necessidade real de bloqueio automático de rotas
(não apenas alerta) — nesse ponto, o endpoint de decisão precisaria ser desenhado para latência
sub-100ms com cache agressivo (Redis, já disponível na stack) das tarifas mais consultadas, para
não colocar uma consulta Postgres síncrona no caminho crítico de cada chamada.
