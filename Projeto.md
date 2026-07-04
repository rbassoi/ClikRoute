# Plano do Projeto: Copiloto de Margem de Rota e Otimização LCR

Este documento consolida a especificação técnica, arquitetura de dados e engenharia de software para o sistema de monitoramento de margem LCR em Telecomunicações, utilizando **PostgreSQL/Supabase** como core de dados e **Next.js** no front-end.

---

## 1. Visão Geral do Produto

O **Copiloto de Margem de Rota** é um software de inteligência operacional focado em mitigar o **vazamento de receita** em operadoras e ISPs regionais. Ele cruza os dados de bilhetagem de chamadas com bases de portabilidade (ENUM) e tabelas tarifárias complexas de fornecedores de atacado em tempo real, gerando visibilidade sobre o lucro líquido por minuto trafegado.

### Principais Casos de Uso:
1.  **Detecção de Rotas Prejudiciais:** Identificar quando uma chamada portada custou mais caro do que o esperado por ter sido enviada ao tronco errado.
2.  **Previsão de Estouro de Franquia:** Monitorar o volume acumulado em contratos de atacado (*flat rates*) para prever multas e degraus tarifários.
3.  **Auditoria Operacional:** Painel visual com o ROI exato da rede de voz nas últimas horas ou dias.

---

## 2. Arquitetura da Solução e Fluxo de Dados

O sistema adota um modelo de processamento orientado a eventos assíncronos para garantir que o processamento matemático massivo dos bilhetes não gere latência na infraestrutura de rede (Softswitch).

[Gateway SIP / Softswitch] ──(Logs/Webhooks)──> [ API de Ingestão Fast API ]
│
(Fila / Redis Cache)
│
▼
[ Banco PostgreSQL / Supabase ] <────────────── [ Engine Worker / Cálculo ]
│
└─(Realtime Trigger)─> [ Dashboard Next.js (Métricas e Alertas) ]

---

## 3. Modelo de Dados Completo (Script PostgreSQL / Supabase)

O script abaixo cria a estrutura necessária, incluindo chaves primárias/estrangeiras, índices de performance para busca por prefixo e triggers/funções para automação.

```sql
-- =====================================================================
-- 1. LIMPEZA DO AMBIENTE (OPCIONAL PARA TESTES)
-- =====================================================================
-- drop table if exists call_margin_logs cascade;
-- drop table if exists selling_rates cascade;
-- drop table if exists carrier_tariffs cascade;
-- drop table if exists carriers cascade;

-- =====================================================================
-- 2. CRIAÇÃO DAS TABELAS E ENTIDADES
-- =====================================================================

-- Tabela: Operadoras Parceiras (Troncos SIP de Atacado)
create table carriers (
    id uuid default gen_random_uuid() primary key,
    name text not null,
    tech_identifier text unique not null, -- Identificador que vem do Softswitch (ex: 'trunk_claro_sp')
    created_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Tabela: Tabelas de Custo (Compra - Quanto os parceiros cobram do seu cliente)
create table carrier_tariffs (
    id uuid default gen_random_uuid() primary key,
    carrier_id uuid references carriers(id) on delete cascade not null,
    prefix text not null, -- Prefixo de destino (ex: '119' para móvel SP, '21' para fixo RJ)
    rate_per_minute numeric(10, 4) not null, -- Custo por minuto
    billing_increment text default '60/6' not null, -- Estrutura de ciclos (carência / cadência)
    time_band jsonb default '{"type": "flat"}'::jsonb, -- Configurações de horário de pico/reduzido
    effective_from timestamp with time zone not null,
    effective_to timestamp with time zone,
    constraint unique_carrier_prefix_window unique (carrier_id, prefix, effective_from)
);

-- Tabela: Tabelas de Venda (Quanto o seu cliente cobra do cliente final dele)
create table selling_rates (
    id uuid default gen_random_uuid() primary key,
    account_id uuid not null, -- ID do cliente final na plataforma de billing
    destination_prefix text not null, -- Prefixo vendido
    price_per_minute numeric(10, 4) not null,
    billing_increment text default '60/6' not null,
    updated_at timestamp with time zone default timezone('utc'::text, now()) not null,
    constraint unique_account_prefix unique (account_id, destination_prefix)
);

-- Tabela: Log de Margem e Auditoria (Consolidação de cada chamada processada)
create table call_margin_logs (
    id uuid default gen_random_uuid() primary key,
    call_id text unique not null, -- ID Único gerado pelo Softswitch da operadora
    account_id uuid not null,
    carrier_id uuid references carriers(id) on delete set null,
    destination_number text not null,
    was_ported boolean default false,
    original_carrier text, -- Operadora original antes da portabilidade
    current_carrier text,  -- Operadora destino atual após consulta ENUM
    duration_seconds integer not null,
    estimated_cost numeric(10, 4) not null,
    estimated_revenue numeric(10, 4) not null,
    net_margin numeric(10, 4) not null, -- Receita - Custo
    processed_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- =====================================================================
-- 3. ENGENHARIA DE PERFORMANCE (ÍNDICES)
-- =====================================================================
-- Índices cruciais para buscas de prefixo por correspondência parcial (LIKE ou casamento de strings)
create index idx_carrier_tariffs_prefix on carrier_tariffs(prefix);
create index idx_selling_rates_prefix on selling_rates(account_id, destination_prefix);
create index idx_call_logs_processed on call_margin_logs(processed_at desc);
create index idx_call_logs_margin on call_margin_logs(net_margin);

-- =====================================================================
-- 4. VIEWS E FUNÇÕES DE ANALYTICS (AGREGAÇÕES)
-- =====================================================================

-- View para consolidar métricas financeiras globais do dia atual
create or replace view view_daily_telecom_margin as
select 
    count(id) as total_calls,
    sum(duration_seconds) / 60 as total_minutes,
    sum(estimated_revenue) as gross_revenue,
    sum(estimated_cost) as total_cost,
    sum(net_margin) as net_profit,
    case 
        when sum(estimated_revenue) > 0 then (sum(net_margin) / sum(estimated_revenue)) * 100
        else 0 
    end as margin_percentage
from call_margin_logs
where processed_at >= date_trunc('day', now());

-- Função para simular ou buscar tarifas retroativas via consulta otimizada
create or replace function find_best_carrier_tariff(p_carrier_id uuid, p_number text)
returns table (tariff_id uuid, rate numeric) as $$
begin
    return query
    select id, rate_per_minute
    from carrier_tariffs
    where carrier_id = p_carrier_id
      and p_number like prefix || '%'
    order by length(prefix) desc -- Pega o prefixo mais específico (ex: '1198' ganha de '11')
    limit 1;
end;
$$ language plpgsql;


4. Lógica do Motor de Cálculo (Algoritmo de Bilhetagem)Para cada evento de bilhete ou fim de chamada processado pelo Worker, a seguinte lógica matemática é executada no back-end:Cálculo da Duração Tarifada (Exemplo Modelo 60/6):Se duration_seconds < 30 e for a carência do contrato, custo = 0 (se aplicável).Caso contrário, se duration_seconds <= 60, assume-se 60 segundos.Acima de 60 segundos, arredonda-se para blocos fracionados de 6 em 6 segundos.Resolução de Tarifas:O back-end consulta a base local em cache (Redis) ou o banco PostgreSQL executando a função find_best_carrier_tariff para encontrar o custo da operadora parceira.Faz o mesmo cruzamento com a tabela selling_rates para descobrir o preço vendido ao cliente do ISP.Fórmula da Margem de Rota:$$\text{Margem Líquida} = \text{Receita} - \text{Custo}$$5. Roteiro de Desenvolvimento e Go-To-Market do MVPPara viabilizar este projeto e validar o valor comercial de forma ágil, dividiremos o desenvolvimento em duas etapas:Fase 1: Validador em Lote (Batch Simulator)Ação: Construir o dashboard em Next.js e a estrutura do PostgreSQL acima. Em vez de conectar a APIs de produção imediatamente, crie uma tela simples de upload de arquivos.Funcionamento: O cliente exporta o CSV de CDR (Logs de chamadas) e as tabelas tarifárias praticadas no dia anterior do sistema de billing dele e joga no sistema.Entrega de Valor: O sistema processa os dados retroativos e gera o relatório financeiro consolidado demonstrando de forma exata onde ocorreram prejuízos, chamadas sem margem e desvios de rota por atraso na base de portabilidade.Fase 2: Integração em Quase-Tempo-Real (Modo Operacional)Ação: Desenvolver endpoints de API protegidos para que o Softswitch/Gateway do cliente envie webhooks com os dados da chamada assim que ela for encerrada.Funcionamento: A ingestão alimenta o banco via queries assíncronas e atualiza dinamicamente o front-end via recursos de realtime ou websockets.Entrega de Valor: Transformação do sistema em uma ferramenta de monitoramento contínuo (NOC/Dashboard Financeiro) com geração de alertas imediatos de perda de margem.

