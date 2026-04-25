# Dashboard Call Center - Sistema Otimizado

Este projeto é um dashboard de performance para Call Center, integrando dados de telefonia (VoIP) e atendimento via WhatsApp.

## 🚀 Melhorias da Versão 2.0 (Jan 2026)
- **Performance:** Cálculos de TMA e TME migrados do Python para o MongoDB (Aggregation Pipeline), eliminando gargalos de memória.
- **Limpeza:** Remoção de scripts obsoletos e arquivos temporários.
- **Estrutura:** Logs e Scripts movidos para diretórios dedicados.
- **Código:** `server.py` refatorado para ser limpo, modular e de fácil manutenção.

## 📂 Estrutura de Diretórios
- `backend/`: Código fonte do frontend (HTML/JS/CSS) servido estaticamente.
- `logs/`: Logs de execução (`dashboard.log`) e PIDs.
- `scripts/`: Scripts utilitários e relatórios legados (`Relatorio-4meses.py`).
- `server.py`: Servidor principal FastAPI (Backend).
- `database.py`: Conexão com MongoDB.

## 🛠️ Como Rodar

### Pré-requisitos
- Python 3.11+
- MongoDB rodando localmente ou remotamente (configurado em `database.py`)

### Execução via Script (Windows)
Basta clicar duas vezes em `start_dashboard.bat` (se disponível) ou rodar:

```powershell
python server.py
```

O servidor iniciará em `http://localhost:8005`.

## 📊 Endpoints da API

### Ligações
- `GET /api/ligacoes/kpis`: Total, Atendidas, Taxa de Atendimento.
- `GET /api/ligacoes/por-setor`: Distribuição de chamadas por departamento.
- `GET /api/ligacoes/ativo-receptivo`: Comparativo de chamadas ativas vs receptivas.
- `GET /api/ligacoes/nao-atendidas-recuperadas`: Lista de chamadas perdidas e se foram recuperadas.

### Performance (TMA/TME)
- `GET /api/tma/kpis`: Médias globais de TMA, TME e TMR.
- `GET /api/tma/evolucao`: Gráfico temporal de performance por dia.

### Equipe
- `GET /api/equipe/performance`: Tabela detalhada de performance por agente.

### Exportação
- `GET /api/exportar/excel`: Download do relatório consolidado (.xlsx).

## ⚠️ Notas Técnicas
- **Migração de Dados:** O sistema usa uma estratégia híbrida (`query_calls_hybrid`) para buscar dados de ligações antigas (`voip_ligacoes`) e novas (`call_records`) com base na `MIGRATION_DATE` (07/01/2026).
- **Logs:** O nível de log padrão é `WARNING`. Para debug, altere `logging.basicConfig` em `server.py`.
