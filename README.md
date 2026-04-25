# Dash CTO

Dashboard executivo de performance para Call Center, integrando dados de telefonia VoIP e atendimento via WhatsApp em uma única visão.

## O problema que isso resolve

Os dados de atendimento ficavam espalhados: ligações no sistema VoIP, WhatsApp em outra ferramenta, análise de TMA e TME sendo feita manualmente em planilha. A gestão não tinha como acompanhar a performance da equipe em tempo real — só depois que alguém consolidava tudo.

## O que o sistema entrega

Um dashboard que conecta direto ao MongoDB, agrega os dados de telefonia e WhatsApp e calcula os KPIs de atendimento automaticamente. A gestão vê taxa de atendimento, TMA, TME, distribuição por setor, comparativo ativo vs. receptivo e a performance individual de cada agente — sem exportar nada manualmente.

Tem também exportação em Excel para relatórios consolidados.

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python + FastAPI |
| Banco de dados | MongoDB |
| Frontend | HTML + JS + CSS (servido estaticamente pelo FastAPI) |
| Cálculos de KPI | MongoDB Aggregation Pipeline |

## Endpoints da API

**Ligações**

| Método | Rota | Descrição |
|---|---|---|
| GET | /api/ligacoes/kpis | Total, atendidas e taxa de atendimento |
| GET | /api/ligacoes/por-setor | Distribuição por departamento |
| GET | /api/ligacoes/ativo-receptivo | Comparativo ativo vs. receptivo |
| GET | /api/ligacoes/nao-atendidas-recuperadas | Chamadas perdidas e recuperação |

**Performance**

| Método | Rota | Descrição |
|---|---|---|
| GET | /api/tma/kpis | Médias globais de TMA, TME e TMR |
| GET | /api/tma/evolucao | Evolução temporal por dia |
| GET | /api/equipe/performance | Performance individual por agente |

**Exportação**

| Método | Rota | Descrição |
|---|---|---|
| GET | /api/exportar/excel | Relatório consolidado em .xlsx |

## Estrutura de diretórios

```
dash-cto/
├── app/
├── backend/           # Frontend estático (HTML/JS/CSS)
├── reports/
├── scripts/           # Scripts utilitários e relatórios legados
├── server.py          # Servidor FastAPI principal
├── database.py        # Conexão com MongoDB
├── requirements.txt
└── .env.example
```

## Configuração

```bash
cp .env.example .env
# Preencha com a string de conexão do MongoDB e demais variáveis
```

## Rodando localmente

```bash
pip install -r requirements.txt
python server.py
# http://localhost:8005
```

## Notas técnicas

Os cálculos de TMA e TME rodam via MongoDB Aggregation Pipeline, não no Python. Isso eliminou os gargalos de memória que existiam quando o volume de registros cresceu.

O sistema usa uma estratégia híbrida de query (`query_calls_hybrid`) para buscar registros de duas coleções: `voip_ligacoes` (dados anteriores a janeiro/2026) e `call_records` (dados após a migração). A data de corte é configurável via `MIGRATION_DATE` no `.env`.
