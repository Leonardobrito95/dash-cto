
import os
import sys
import pandas as pd
import math
from datetime import datetime, timedelta

# Adicionar path do projeto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import get_db

class DimensionamentoEquipe:
    def __init__(self):
        self.db = None
        self.periodo_inicio = None
        self.periodo_fim = None
        self.dias_uteis = 22 * 4 # Aprox. 4 meses
        self.horas_por_dia = 8 # Turno padrão
        self.ocupacao_alvo = 0.80 # 80% ocupação
        
        # Benchmarks
        self.tma_mercado_tel = (3, 6) # Min, Max minutos
        self.tma_mercado_chat = (5, 10) # Min, Max minutos

    def conectar(self):
        print("Conectando ao MongoDB...")
        self.db = get_db()
        
    def definir_periodo(self):
        self.periodo_fim = datetime.now()
        # 4 meses atrás (aprox 120 dias)
        self.periodo_inicio = self.periodo_fim - timedelta(days=120)
        print(f"Período de Análise: {self.periodo_inicio.date()} a {self.periodo_fim.date()}")

    def get_dados_canal(self, canal):
        print(f"Buscando dados para canal: {canal}...")
        
        match_stage = {
            "createdAt": {"$gte": self.periodo_inicio, "$lte": self.periodo_fim},
            "canal": canal
        }
        
        # Filtros específicos (replicando lógica do dashboard)
        if canal == "whatsapp":
             match_stage["abertoPor"] = "contato"
        
        # Filtro essencial: Apenas atendimentos com agente (ignora abandonadas/robô)
        match_stage["id_atendente"] = {"$ne": None}

        pipeline = [
            {"$match": match_stage},
            {"$project": {
                "duration": {
                    "$divide": [
                        {"$subtract": [{"$ifNull": ["$fim", "$updatedAt"]}, "$createdAt"]}, 
                        1000 
                    ]
                }
            }},
            # Filtrar outliers (duração > 4 horas = 14400s) e negativos
            {"$match": {"duration": {"$gt": 0, "$lt": 14400}}},
            {"$group": {
                "_id": None,
                "total_atendimentos": {"$sum": 1},
                "total_duracao_sec": {"$sum": "$duration"},
                "avg_tma": {"$avg": "$duration"}
            }}
        ]
        
        result = list(self.db.atendimentos.aggregate(pipeline))
        if result:
            data = result[0]
            if data.get("avg_tma") is None:
                data["avg_tma"] = 0
            return data
        return {"total_atendimentos": 0, "total_duracao_sec": 0, "avg_tma": 0}

    def calcular_agentes(self, volume_mensal, tma_minutos, ocupacao=0.80):
        # Workload em Horas = (Volume * TMA_min) / 60
        workload_hours = (volume_mensal * tma_minutos) / 60
        
        # Capacidade de 1 Agente (horas produtivas)
        # 22 dias uteis * 6 horas produtivas (descontando pausas) ? 
        # Ou Turno de 8h * Ocupação ?
        # Vamos usar: Horas Úteis Mês * Ocupação
        horas_uteis_mes = 22 * 6 # Considerando 6h produtivas em turno de 8h (padrão call center) ou 176h totais * 0.8?
        # User pediu "Reference de mercado".
        # Padrão CLT: 180h ou 220h mensais. Call Center costuma ser 180h (6h/dia).
        # Vamos assumir turno de 6h diárias efetivas.
        
        horas_disponiveis_agente = 22 * 6 * ocupacao 
        
        agentes_necessarios = workload_hours / horas_disponiveis_agente
        return math.ceil(agentes_necessarios), workload_hours

    def gerar_relatorio(self):
        self.conectar()
        self.definir_periodo()
        
        dados_tel = self.get_dados_canal("pabx")
        dados_chat = self.get_dados_canal("whatsapp")
        
        # Dados Mensalizados (Média dos 4 meses)
        vol_mes_tel = dados_tel["total_atendimentos"] / 4
        tma_real_tel = dados_tel["avg_tma"] / 60 # Em minutos
        
        vol_mes_chat = dados_chat["total_atendimentos"] / 4
        tma_real_chat = dados_chat["avg_tma"] / 60 # Em minutos
        
        # === Cenários Telefone ===
        agentes_tel_real, wl_tel_real = self.calcular_agentes(vol_mes_tel, tma_real_tel)
        agentes_tel_mercado_min, wl_tel_mercado_min = self.calcular_agentes(vol_mes_tel, self.tma_mercado_tel[0])
        agentes_tel_mercado_max, wl_tel_mercado_max = self.calcular_agentes(vol_mes_tel, self.tma_mercado_tel[1])
        
        # === Cenários Chat ===
        # Chat tem simultaneidade? 
        # User requested update: 3 simultaneous chats.
        fator_simultaneidade = 3.0
        
        # Agentes = (Workload) / Capacidade -> Dividir por simultaneidade
        agentes_chat_real, wl_chat_real = self.calcular_agentes(vol_mes_chat, tma_real_chat)
        agentes_chat_real = math.ceil(agentes_chat_real / fator_simultaneidade)
        
        agentes_chat_min, wl_chat_mercado_min = self.calcular_agentes(vol_mes_chat, self.tma_mercado_chat[0])
        agentes_chat_min = math.ceil(agentes_chat_min / fator_simultaneidade)
        
        agentes_chat_max, wl_chat_mercado_max = self.calcular_agentes(vol_mes_chat, self.tma_mercado_chat[1])
        agentes_chat_max = math.ceil(agentes_chat_max / fator_simultaneidade)
        
        
        # === HTML Report ===
        html_content = f"""
        <!DOCTYPE html>
        <html lang="pt-BR">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Dimensionamento de Equipe | OPA</title>
            <style>
                :root {{ --primary: #2c3e50; --secondary: #3498db; --accent: #e74c3c; --bg: #f8f9fa; --card-bg: #ffffff; --text: #333333; }}
                body {{ font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; margin: 0; padding: 40px; background-color: var(--bg); color: var(--text); line-height: 1.6; }}
                .container {{ max-width: 900px; margin: 0 auto; }}
                
                /* Header */
                header {{ text-align: center; margin-bottom: 40px; border-bottom: 3px solid var(--secondary); padding-bottom: 20px; }}
                h1 {{ color: var(--primary); margin: 0; font-size: 2.5em; }}
                .subtitle {{ color: #7f8c8d; font-size: 1.1em; margin-top: 5px; }}
                
                /* Cards */
                .card {{ background: var(--card-bg); padding: 25px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; border: 1px solid #e1e8ed; }}
                h2 {{ color: var(--secondary); margin-top: 0; border-bottom: 1px solid #eee; padding-bottom: 10px; font-size: 1.5em; }}
                h3 {{ color: #555; font-size: 1.2em; margin-top: 20px; margin-bottom: 10px; }}
                
                /* Info Blocks */
                .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }}
                .info-box {{ background-color: #f1f8fc; padding: 15px; border-radius: 8px; border-left: 4px solid var(--secondary); }}
                .info-box.warning {{ background-color: #fef9e7; border-left-color: #f1c40f; }}
                .info-box strong {{ display: block; color: var(--primary); margin-bottom: 5px; }}
                
                /* Tables */
                table {{ width: 100%; border-collapse: collapse; margin-top: 15px; background: white; border-radius: 8px; overflow: hidden; }}
                th, td {{ padding: 12px 15px; text-align: center; border-bottom: 1px solid #eee; }}
                th {{ background-color: var(--secondary); color: white; font-weight: 600; text-transform: uppercase; font-size: 0.9em; }}
                tr:last-child td {{ border-bottom: none; }}
                tr:hover {{ background-color: #f5f5f5; }}
                .highlight {{ font-weight: 700; color: var(--accent); }}
                
                /* Calculation Section */
                .calc-step {{ margin-bottom: 10px; padding-left: 15px; border-left: 2px solid #ddd; }}
                code {{ background: #eee; padding: 2px 5px; border-radius: 4px; font-family: 'Consolas', monospace; color: #c0392b; }}
                
                /* Footer */
                footer {{ text-align: center; margin-top: 50px; color: #95a5a6; font-size: 0.9em; border-top: 1px solid #ddd; padding-top: 20px; }}
                .signature {{ font-weight: bold; color: var(--primary); }}
            </style>
        </head>
        <body>
            <div class="container">
                <header>
                    <h1>Relatório de Dimensionamento</h1>
                    <div class="subtitle">Análise de Capacidade e Demanda Call Center</div>
                </header>

                <!-- 1. ESCOPO E ORIGEM -->
                <div class="card">
                    <h2>1. Escopo e Origem dos Dados</h2>
                    <div class="info-grid">
                        <div class="info-box">
                            <strong>📅 Período Analisado</strong>
                            {self.periodo_inicio.strftime('%d/%m/%Y')} a {self.periodo_fim.strftime('%d/%m/%Y')} (4 Meses)
                        </div>
                        <div class="info-box">
                            <strong>💾 Fonte de Dados</strong>
                            Base de dados oficial <em>'atendimentos'</em> (MongoDB), filtrando apenas interações humanas válidas (sem robôs/abandonadas).
                        </div>
                    </div>
                    <p style="margin: 0; color: #666;">
                        <strong>Objetivo:</strong> Determinar a quantidade ideal de Posições de Atendimento (PAs) necessárias para atender a demanda atual, considerando tempos reais vs. benchmarks de mercado.
                    </p>
                </div>

                <!-- 2. MEMÓRIA DE CÁLCULO (Moved to Top) -->
                <div class="card">
                    <h2>2. Metodologia de Cálculo</h2>
                    <p>Para chegar aos números sugeridos, utilizamos a metodologia padrão de Erlang-C simplificada para capacidade:</p>
                    
                    <div class="info-grid">
                        <div class="info-box">
                            <strong>Passo A: Workload (Carga de Trabalho)</strong>
                            O volume total de horas que sua equipe precisa trabalhar para atender toda a demanda.<br>
                            <code>Carga = (Volume Chamadas × TMA) ÷ 60 minutos</code>
                        </div>
                        <div class="info-box">
                            <strong>Passo B: Capacidade Real por Agente</strong>
                            Quanto um agente consegue produzir em um mês padrão.<br>
                            <code>22 dias × 6 horas/dia × {int(self.ocupacao_alvo*100)}% Ocupação = {132 * self.ocupacao_alvo:.1f} horas/mês</code>
                        </div>
                    </div>
                    
                    <div class="info-box warning">
                         <strong>Fator de Simultaneidade (Apenas Chat)</strong><br>
                         Para o canal de Texto, dividimos a necessidade final por <strong>{fator_simultaneidade}</strong>, pois um agente atende 3 clientes simultaneamente.
                    </div>
                </div>

                <!-- 3. ANÁLISE TELEFONIA -->
                <div class="card">
                    <h2>3. Telefonia (PABX)</h2>
                    <div class="info-grid">
                         <div>
                            <strong>Volume Médio Mensal</strong>
                            <span style="font-size: 1.5em; display: block;">{int(vol_mes_tel)} chamadas</span>
                         </div>
                         <div>
                            <strong>TMA Real (Tempo Médio de Atendimento)</strong>
                            <span style="font-size: 1.5em; display: block; color: var(--accent);">{tma_real_tel:.2f} min</span>
                         </div>
                    </div>

                    <h3>Dimensionamento Sugerido (PAs)</h3>
                    <table>
                        <thead>
                            <tr>
                                <th>Cenário</th>
                                <th>TMA (min)</th>
                                <th>Carga (Horas/Mês)</th>
                                <th>Agentes Necessários</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><strong>Atual (TMA Real)</strong></td>
                                <td class="highlight">{tma_real_tel:.2f}</td>
                                <td>{wl_tel_real:.1f}</td>
                                <td class="highlight" style="font-size: 1.2em;">{agentes_tel_real}</td>
                            </tr>
                            <tr>
                                <td>Mercado Otimista (Meta)</td>
                                <td>{self.tma_mercado_tel[0]}</td>
                                <td>{wl_tel_mercado_min:.1f}</td>
                                <td>{agentes_tel_mercado_min}</td>
                            </tr>
                            <tr>
                                <td>Mercado Conservador</td>
                                <td>{self.tma_mercado_tel[1]}</td>
                                <td>{wl_tel_mercado_max:.1f}</td>
                                <td>{agentes_tel_mercado_max}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>

                <!-- 4. ANÁLISE CHAT -->
                <div class="card">
                    <h2>4. Chat / WhatsApp</h2>
                    <div class="info-grid">
                         <div>
                            <strong>Volume Médio Mensal</strong>
                            <span style="font-size: 1.5em; display: block;">{int(vol_mes_chat)} atendimentos</span>
                         </div>
                         <div>
                            <strong>TMA Real (Tempo Médio de Atendimento)</strong>
                            <span style="font-size: 1.5em; display: block; color: var(--accent);">{tma_real_chat:.2f} min</span>
                         </div>
                    </div>

                    <h3>Dimensionamento Sugerido (PAs)</h3>
                    <table>
                        <thead>
                            <tr>
                                <th>Cenário</th>
                                <th>TMA (min)</th>
                                <th>Carga (Horas/Mês)</th>
                                <th>Agentes (Simult. {fator_simultaneidade}x)</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><strong>Atual (TMA Real)</strong></td>
                                <td class="highlight">{tma_real_chat:.2f}</td>
                                <td>{wl_chat_real:.1f}</td>
                                <td class="highlight" style="font-size: 1.2em;">{agentes_chat_real}</td>
                            </tr>
                            <tr>
                                <td>Mercado Otimista (Meta)</td>
                                <td>{self.tma_mercado_chat[0]}</td>
                                <td>{wl_chat_mercado_min:.1f}</td>
                                <td>{agentes_chat_min}</td>
                            </tr>
                            <tr>
                                <td>Mercado Conservador</td>
                                <td>{self.tma_mercado_chat[1]}</td>
                                <td>{wl_chat_mercado_max:.1f}</td>
                                <td>{agentes_chat_max}</td>
                            </tr>
                        </tbody>
                    </table>

                     <div style="margin-top: 20px; padding: 15px; background: #fef9e7; border-radius: 8px; font-size: 0.9em;">
                        <strong>🔍 Entenda o cálculo do Chat (Cenário Real):</strong><br>
                        1. Workload Total: {int(vol_mes_chat)} atendimentos × {tma_real_chat:.2f} min ÷ 60 = <strong>{(vol_mes_chat * tma_real_chat / 60):.0f} horas mensais</strong>.<br>
                        2. Agentes Brutos: {(vol_mes_chat * tma_real_chat / 60):.0f}h ÷ {132 * self.ocupacao_alvo:.1f}h (capacidade) = <strong>{(vol_mes_chat * tma_real_chat / 60) / (132 * self.ocupacao_alvo):.1f} pessoas</strong>.<br>
                        3. Com Simultaneidade ({fator_simultaneidade}x): {(vol_mes_chat * tma_real_chat / 60) / (132 * self.ocupacao_alvo):.1f} ÷ {fator_simultaneidade} = <strong>{agentes_chat_real} agentes</strong>.
                    </div>
                </div>

                <!-- 5. CONCLUSÃO -->
                <div class="card" style="background-color: #e8f8f5; border: 1px solid #d1f2eb;">
                    <h2 style="color: #16a085; border-bottom-color: #a3e4d7;">5. Conclusão Executiva</h2>
                    <ul style="font-size: 1.1em;">
                        <li>Para atender a demanda de <strong>Telefonia</strong> com o TMA atual, são necessários <strong>{agentes_tel_real}</strong> agentes.</li>
                        <li>Para <strong>Chat</strong>, com o TMA atual (elevado) e simultaneidade de {fator_simultaneidade}, são necessários <strong>{agentes_chat_real}</strong> agentes.</li>
                    </ul>
                    <div style="text-align: center; margin-top: 30px; padding: 20px; background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                        <div style="font-size: 0.9em; text-transform: uppercase; color: #7f8c8d; letter-spacing: 1px;">Dimensionamento Total Recomendado</div>
                        <div style="font-size: 3em; font-weight: 800; color: #2c3e50; line-height: 1;">
                            {agentes_tel_real + agentes_chat_real} <span style="font-size: 0.4em; vertical-align: middle;">Agentes</span>
                        </div>
                    </div>
                </div>

                <footer>
                    <p class="signature">Relatório por Leonardo Brito</p>
                    <p>{datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
                </footer>
            </div>
        </body>
        </html>
        """

        
        # Ensure output directory exists (relative to script location)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(script_dir, "relatorios_gerados")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        file_path_html = os.path.join(output_dir, "relatorio_dimensionamento.html")
        with open(file_path_html, "w", encoding="utf-8") as f:
            f.write(html_content)
        
        
        print(f"Relatório HTML salvo em '{file_path_html}'.")

if __name__ == "__main__":
    DimensionamentoEquipe().gerar_relatorio()
