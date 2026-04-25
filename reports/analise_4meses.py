
import os
import sys
import pandas as pd
from datetime import datetime, timedelta

# Adicionar path do projeto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import get_db
from app.config import DB_NAME

# ================= CONFIGURAÇÕES =================
COL_ATENDIMENTOS = "atendimentos"
COL_MENSAGENS = "atendimentos_mensagens"
COL_VOIP = "voip_ligacoes"
COL_USUARIOS = "usuarios"
COL_DEPARTAMENTOS = "departamentos"

OUTPUT_FILE = f"relatorio_atendimento{datetime.now().strftime('%Y%m%d')}"

class RelatorioAtendimento:
    def __init__(self):
        self.db = None
        self.df_geral = pd.DataFrame()
        self.df_chat = pd.DataFrame()
        self.df_telefonia = pd.DataFrame()
        self.df_ligacoes_nao_atendidas = pd.DataFrame()
        self.stats_recuperacao = {}

    def conectar(self):
        print("Obtendo conexão MongoDB compartilhada...")
        self.db = get_db()

    def desconectar(self):
        # A conexão é gerenciada pelo app.database, não fechamos aqui explicitamente
        pass

    def buscar_dados(self):
        # 2. Definição do Período (Últimos 4 meses)
        data_fim = datetime.now()
        data_inicio = data_fim - timedelta(days=130)

        print(f"Consultando dados de {data_inicio.date()} até {data_fim.date()}...")

        pipeline = [
            {
                "$match": {
                    "createdAt": {
                        "$gte": data_inicio,
                        "$lte": data_fim
                    }
                }
            },
            # Join com Usuarios
            {
                "$lookup": {
                    "from": COL_USUARIOS,
                    "localField": "id_atendente",
                    "foreignField": "_id",
                    "as": "agente_info"
                }
            },
            # Join com Departamentos
            {
                "$lookup": {
                    "from": COL_DEPARTAMENTOS,
                    "localField": "setor",
                    "foreignField": "_id",
                    "as": "setor_info"
                }
            },
            # Join com VoIP
            {
                "$lookup": {
                    "from": COL_VOIP,
                    "localField": "_id",
                    "foreignField": "idAtendimento",
                    "as": "voip_info"
                }
            },
            # Join com Mensagens (id_rota)
            {
                "$lookup": {
                    "from": COL_MENSAGENS,
                    "localField": "_id",
                    "foreignField": "id_rota",
                    "as": "mensagens_info"
                }
            }
        ]

        print(f"Executando agregação em {COL_ATENDIMENTOS}...")
        cursor = self.db[COL_ATENDIMENTOS].aggregate(pipeline)
        
        dados = []
        for doc in cursor:
            canal = doc.get('canal', 'Indefinido')
            
            # Filtros de Receptivo (Entrada) - Mantendo lógica original
            if canal == 'whatsapp' and doc.get('abertoPor') != 'contato':
                continue
            
            # Processamento VoIP
            status_final = doc.get('status')
            if canal == 'pabx' and doc.get('voip_info'):
                voip_data = doc['voip_info'][0]
                if voip_data.get('tipo') != 'E': # Apenas Entrada
                    continue
                
                st_voip = voip_data.get('status')
                status_final = 'Atendida' if st_voip == 'F' else 'Abandonada' if st_voip == 'NA' else st_voip

            nome_agente = doc['agente_info'][0]['nome'] if doc.get('agente_info') else 'N/A'
            nome_setor = doc['setor_info'][0]['nome'] if doc.get('setor_info') else 'Indefinido'

            # Função Helper para formatar tempo
            def sec_to_hms(seconds):
                if not seconds: return "00:00:00"
                m, s = divmod(seconds, 60)
                h, m = divmod(m, 60)
                return "{:02d}:{:02d}:{:02d}".format(int(h), int(m), int(s))

            # Data de entrada
            dt_entrada = doc.get('createdAt')
            if not dt_entrada:
                dt_entrada = doc.get('data_entrada')

            # --- CÁLCULO DE MÉTRICAS ---
            tempo_espera_sec = 0
            tempo_resposta_sec = 0
            tempo_atendimento_sec = 0

            # 1. Chat - Calcular TME e TMR
            msgs = doc.get('mensagens_info', [])
            qtd_mensagens = len(msgs)
            
            # Ordenar mensagens por timestamp
            msgs_sorted = sorted([m for m in msgs if m.get('createdAt')], 
                               key=lambda x: x.get('createdAt'))
            
            first_client_msg_time = None
            for msg in msgs_sorted:
                if msg.get('tipoDestinatario') == 'usuarios':
                    first_client_msg_time = msg.get('createdAt')
                    break
            
            # Calcular TME (Tempo Médio de Espera)
            operacoes = doc.get('operacoes', [])
            
            transferir_time = None
            primeira_interacao_time = None
            
            for op in operacoes:
                tipo = op.get('tipo', '')
                if tipo.startswith('transferir') and not transferir_time:
                    transferir_time = op.get('date')
                if tipo == 'primeiraInteracaoAtendente':
                    primeira_interacao_time = op.get('date')
                    break
            
            # Calcular TME
            if transferir_time and primeira_interacao_time:
                if isinstance(transferir_time, datetime) and isinstance(primeira_interacao_time, datetime):
                    tme_seconds = (primeira_interacao_time - transferir_time).total_seconds()
                    tempo_espera_sec = max(0, round(tme_seconds))
            
            # Calcular TMR (Tempo Médio de Resposta)
            total_response_seconds = 0
            
            i = 0
            while i < len(msgs_sorted):
                msg = msgs_sorted[i]
                if msg.get('tipoDestinatario') == 'usuarios':
                    first_client_msg_time = msg.get('createdAt')
                    j = i + 1
                    while j < len(msgs_sorted) and msgs_sorted[j].get('tipoDestinatario') == 'usuarios':
                        j += 1
                    agent_response_time = None
                    if j < len(msgs_sorted) and msgs_sorted[j].get('tipoDestinatario') == 'clientes_users':
                        agent_response_time = msgs_sorted[j].get('createdAt')
                    if first_client_msg_time and agent_response_time:
                        if isinstance(first_client_msg_time, datetime) and isinstance(agent_response_time, datetime):
                            wait_interval = (agent_response_time - first_client_msg_time).total_seconds()
                            total_response_seconds += wait_interval
                    i = j - 1
                i += 1
            
            tempo_resposta_sec = max(0, round(total_response_seconds))
            
            # Tempo de Atendimento
            atendentes_list = doc.get('atendentes', [])
            if atendentes_list:
                total_duration = 0
                for agent_session in atendentes_list:
                    ini = agent_session.get('inicio')
                    fim = agent_session.get('fim')
                    
                    if ini and isinstance(ini, datetime):
                        if fim and isinstance(fim, datetime):
                             total_duration += (fim - ini).total_seconds()
                        else:
                            ref_fim = doc.get('updatedAt') or datetime.now()
                            if isinstance(ref_fim, datetime):
                                total_duration += (ref_fim - ini).total_seconds()
                
                tempo_atendimento_sec = max(0, round(total_duration))

            # 2. VoIP
            if canal == 'pabx' and doc.get('voip_info'):
                voip_data = doc['voip_info'][0]
                v_inicio = voip_data.get('date')
                v_fim = voip_data.get('fim')
                
                if v_inicio and v_fim and isinstance(v_inicio, datetime) and isinstance(v_fim, datetime):
                    dur = (v_fim - v_inicio).total_seconds()
                    tempo_atendimento_sec = max(0, round(dur))
                    if dt_entrada and isinstance(dt_entrada, datetime):
                        wait_voip = (v_inicio - dt_entrada).total_seconds()
                        tempo_espera_sec = max(0, round(wait_voip))

            dados.append({
                "protocolo": doc.get('protocolo', 'N/A'),
                "data_entrada": dt_entrada,
                "status": status_final,
                "tempo_espera": sec_to_hms(tempo_espera_sec),
                "tempo_resposta": sec_to_hms(tempo_resposta_sec) if canal == 'whatsapp' else '00:00:00',
                "tempo_atendimento": sec_to_hms(tempo_atendimento_sec),
                "setor": nome_setor,
                "agente": nome_agente,
                "canal": canal,
                "qtd_mensagens": qtd_mensagens
            })

        self.df_geral = pd.DataFrame(dados)
        self.processar_dataframes()
        self.buscar_ligacoes_nao_atendidas(data_inicio, data_fim)
    
    def buscar_ligacoes_nao_atendidas(self, data_inicio, data_fim):
        """
        Busca ligações não atendidas (status NA) e verifica quantas foram recuperadas
        """
        print("Analisando ligações não atendidas...")
        
        ligacoes_na = list(self.db[COL_VOIP].find({
            "status": "NA",
            "tipo": "E",
            "date": {"$gte": data_inicio, "$lte": data_fim}
        }).sort("date", 1))
        
        print(f"Encontradas {len(ligacoes_na)} ligações não atendidas.")
        
        if not ligacoes_na:
            self.df_ligacoes_nao_atendidas = pd.DataFrame()
            return
        
        numeros_na = [lig.get('de') for lig in ligacoes_na if lig.get('de')]
        
        ligacoes_finalizadas = list(self.db[COL_VOIP].find({
            "de": {"$in": numeros_na},
            "status": "F",
            "tipo": "E",
            "date": {"$gte": data_inicio}
        }).sort("date", 1))
        
        recuperacoes_voip = {}
        for lig_f in ligacoes_finalizadas:
            numero = lig_f.get('de')
            if numero and numero not in recuperacoes_voip:
                recuperacoes_voip[numero] = {
                    'date': lig_f.get('date'),
                    'canal': 'Telefone'
                }
        
        print(f"Processando {len(ligacoes_na)} ligações...")
        
        dados_na = []
        recuperadas = 0
        
        for lig in ligacoes_na:
            numero_cliente = lig.get('de')
            data_ligacao_na = lig.get('date')
            id_atendimento = lig.get('idAtendimento')
            
            foi_recuperada = False
            data_recuperacao = None
            canal_recuperacao = None
            tempo_ate_recuperacao = None
            
            if numero_cliente and data_ligacao_na:
                if numero_cliente in recuperacoes_voip:
                    recup = recuperacoes_voip[numero_cliente]
                    if recup['date'] > data_ligacao_na:
                        foi_recuperada = True
                        data_recuperacao = recup['date']
                        canal_recuperacao = recup['canal']
                        tempo_ate_recuperacao = (data_recuperacao - data_ligacao_na).total_seconds() / 3600
            
            if foi_recuperada:
                recuperadas += 1
            
            dados_na.append({
                "numero": numero_cliente,
                "data_ligacao_na": data_ligacao_na,
                "id_atendimento": id_atendimento,
                "foi_recuperada": "Sim" if foi_recuperada else "Não",
                "data_recuperacao": data_recuperacao if foi_recuperada else None,
                "canal_recuperacao": canal_recuperacao if foi_recuperada else None,
                "tempo_ate_recuperacao_horas": round(tempo_ate_recuperacao, 2) if tempo_ate_recuperacao else None
            })
        
        self.df_ligacoes_nao_atendidas = pd.DataFrame(dados_na)
        
        total_na = len(ligacoes_na)
        taxa_recuperacao = (recuperadas / total_na * 100) if total_na > 0 else 0
        
        self.stats_recuperacao = {
            "total_nao_atendidas": total_na,
            "total_recuperadas": recuperadas,
            "total_nao_recuperadas": total_na - recuperadas,
            "taxa_recuperacao_pct": round(taxa_recuperacao, 2)
        }
        
        print(f"Ligações recuperadas: {recuperadas}/{total_na} ({taxa_recuperacao:.2f}%)")
    
    def formatar_tempo_inteligente(self, segundos):
        if not segundos or segundos == 0:
            return "00:00"
        
        dias = int(segundos // 86400)
        resto = segundos % 86400
        horas = int(resto // 3600)
        resto = resto % 3600
        minutos = int(resto // 60)
        secs = int(resto % 60)
        
        if dias > 0:
            return f"{dias}d {horas:02d}:{minutos:02d}:{secs:02d}"
        elif horas > 0:
            return f"{horas:02d}:{minutos:02d}:{secs:02d}"
        else:
            return f"{minutos:02d}:{secs:02d}"
    
    def calcular_performance_atendentes(self):
        print("Calculando performance por atendente...")
        
        if self.df_geral.empty:
            print("Sem dados para calcular performance.")
            return pd.DataFrame()
        
        performance_data = []
        
        for agente in self.df_geral['agente'].unique():
            df_agente = self.df_geral[self.df_geral['agente'] == agente]
            
            total_atendimentos = len(df_agente)
            tma_segundos = df_agente['tempo_atendimento_sec'].mean() if 'tempo_atendimento_sec' in df_agente.columns else 0
            tme_segundos = df_agente['tempo_espera_sec'].mean() if 'tempo_espera_sec' in df_agente.columns else 0
            tmr_segundos = df_agente['tempo_resposta_sec'].mean() if 'tempo_resposta_sec' in df_agente.columns else 0
            
            performance_data.append({
                'Atendente': agente,
                'Total Atendimentos': total_atendimentos,
                'TMA (Tempo Médio Atendimento)': self.formatar_tempo_inteligente(tma_segundos),
                'TME (Tempo Médio Espera)': self.formatar_tempo_inteligente(tme_segundos),
                'TMR (Tempo Médio Resposta)': self.formatar_tempo_inteligente(tmr_segundos),
                'TMA_segundos': tma_segundos,
                'TME_segundos': tme_segundos,
                'TMR_segundos': tmr_segundos
            })
        
        df_performance = pd.DataFrame(performance_data)
        
        if not df_performance.empty:
            media_row = {
                'Atendente': '📊 MÉDIA COLETIVA',
                'Total Atendimentos': df_performance['Total Atendimentos'].sum(),
                'TMA (Tempo Médio Atendimento)': self.formatar_tempo_inteligente(df_performance['TMA_segundos'].mean()),
                'TME (Tempo Médio Espera)': self.formatar_tempo_inteligente(df_performance['TME_segundos'].mean()),
                'TMR (Tempo Médio Resposta)': self.formatar_tempo_inteligente(df_performance['TMR_segundos'].mean()),
                'TMA_segundos': df_performance['TMA_segundos'].mean(),
                'TME_segundos': df_performance['TME_segundos'].mean(),
                'TMR_segundos': df_performance['TMR_segundos'].mean()
            }
            df_performance = pd.concat([df_performance, pd.DataFrame([media_row])], ignore_index=True)
        
        df_performance = df_performance.drop(columns=['TMA_segundos', 'TME_segundos', 'TMR_segundos'])
        
        df_performance_sorted = df_performance[:-1].sort_values('Total Atendimentos', ascending=False)
        df_performance = pd.concat([df_performance_sorted, df_performance.tail(1)], ignore_index=True)
        
        print(f"Performance calculada para {len(df_performance)-1} atendentes.")
        return df_performance

    def processar_dataframes(self):
        if self.df_geral.empty:
            print("Nenhum dado encontrado.")
            return

        if 'data_entrada' in self.df_geral.columns:
            self.df_geral['data_entrada'] = pd.to_datetime(self.df_geral['data_entrada'])

        self.df_geral.fillna({'tempo_espera': 0, 'tempo_atendimento': 0, 'agente': 'N/A', 'setor': 'Indefinido'}, inplace=True)

        self.df_chat = self.df_geral[self.df_geral['canal'] == 'whatsapp'].copy()
        self.df_telefonia = self.df_geral[self.df_geral['canal'] == 'pabx'].copy()

    def gerar_excel(self):
        filename = f"{OUTPUT_FILE}.xlsx"
        print(f"Gerando Excel: {filename}...")
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            self.df_geral.to_excel(writer, sheet_name='Geral_Detalhado', index=False)
            
            if not self.df_telefonia.empty:
                self.df_telefonia.to_excel(writer, sheet_name='Telefonia_Detalhado', index=False)
                piv_tel = self.df_telefonia.pivot_table(index='setor', columns='status', values='protocolo', aggfunc='count', fill_value=0, margins=True)
                piv_tel.to_excel(writer, sheet_name='Telefonia_Volumetria')

            if not self.df_chat.empty:
                self.df_chat.to_excel(writer, sheet_name='Chat_Detalhado', index=False)
                piv_chat = self.df_chat.pivot_table(index='setor', columns='status', values='protocolo', aggfunc='count', fill_value=0, margins=True)
                piv_chat.to_excel(writer, sheet_name='Chat_Volumetria')

            if not self.df_geral.empty and 'data_entrada' in self.df_geral.columns:
                self.df_geral['mes_ano'] = self.df_geral['data_entrada'].dt.to_period('M')
                df_mensal = self.df_geral.groupby(['mes_ano', 'setor']).size().unstack(fill_value=0)
                df_mensal.to_excel(writer, sheet_name='Evolucao_Mensal')
            
            df_performance = self.calcular_performance_atendentes()
            if not df_performance.empty:
                df_performance.to_excel(writer, sheet_name='Performance_Atendentes', index=False)
            
            if not self.df_ligacoes_nao_atendidas.empty:
                self.df_ligacoes_nao_atendidas.to_excel(writer, sheet_name='Ligacoes_Nao_Atendidas', index=False)
                
                if self.stats_recuperacao:
                    df_stats = pd.DataFrame([self.stats_recuperacao])
                    df_stats.to_excel(writer, sheet_name='Resumo_Recuperacao', index=False)

        print("Excel gerado.")

    def executar(self):
        try:
            self.conectar()
            self.buscar_dados()
            self.gerar_excel()
            print("Processo concluído com sucesso.")
        except Exception as e:
            print(f"Erro durante a execução: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.desconectar()

if __name__ == "__main__":
    app = RelatorioAtendimento()
    app.executar()
