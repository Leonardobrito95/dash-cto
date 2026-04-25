
import os
import sys
import pandas as pd
from datetime import datetime

# Adicionar path do projeto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import get_db

def formatar_tempo(segundos):
    if not segundos:
        return ""
    m, s = divmod(int(segundos), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"

def calculate_tmr(doc):
    mensagens_info = doc.get('mensagens_info', [])
    if not mensagens_info:
        return 0
    
    mensagens = mensagens_info[0].get('mensagens', []) if isinstance(mensagens_info, list) else mensagens_info.get('mensagens', [])
    
    tempos_resposta = []
    ultima_mensagem_cliente = None
    
    for msg in mensagens:
        origem = msg.get('origem')
        data_msg = msg.get('data')
        
        if origem == 'cliente':
            ultima_mensagem_cliente = data_msg
        elif origem == 'atendente' and ultima_mensagem_cliente:
            diff = (data_msg - ultima_mensagem_cliente).total_seconds()
            if diff > 0 and diff < 3600:
                tempos_resposta.append(diff)
            ultima_mensagem_cliente = None
            
    if tempos_resposta:
        return sum(tempos_resposta) / len(tempos_resposta)
    return 0

def calculate_hourly_stats(doc, hourly_counts):
    created_at = doc.get('createdAt')
    canal = doc.get('canal', '')
    if created_at and canal == 'pabx':
        hour = created_at.hour
        hourly_counts[hour] = hourly_counts.get(hour, 0) + 1

def add_native_charts(workbook, worksheet, df_len, sheet_name, hourly_data=None, monthly_evolution_data=None):
    # Same charting logic...
    # (Mantido como estava, apenas importando se necessário módulos de gráfico se existissem, mas aqui usa workbook.add_chart padrão)
    
    # 1. Hourly Peak Chart (For Monthly Sheets)
    if hourly_data:
        start_row = 2
        data_col = 15 # Column P
        
        worksheet.write(start_row, data_col, "Hora", workbook.add_format({'bold': True}))
        worksheet.write(start_row, data_col+1, "Ligações", workbook.add_format({'bold': True}))
        
        row = start_row + 1
        
        for h in range(24):
            hour_label = f"{h:02d}h"
            count = hourly_data.get(h, 0)
            worksheet.write(row, data_col, hour_label)
            worksheet.write(row, data_col+1, count)
            row += 1
            
        chart = workbook.add_chart({'type': 'column'})
        chart.add_series({
            'name': 'Ligações por Hora',
            'categories': [sheet_name, start_row+1, data_col, row-1, data_col],
            'values':     [sheet_name, start_row+1, data_col+1, row-1, data_col+1],
            'fill':       {'color': '#1E3A5F'},
            'gap':        20,
        })
        
        chart.set_title({'name': 'Pico de Ligação por Hora'})
        chart.set_x_axis({'name': 'Hora'})
        chart.set_y_axis({'name': 'Qtd. Ligações', 'major_gridlines': {'visible': True}})
        chart.set_legend({'position': 'none'})
        chart.set_size({'width': 700, 'height': 300})
        
        worksheet.insert_chart(f'B{df_len + 5}', chart)

    # 2. Consolidated Charts
    if monthly_evolution_data:
        base_row = df_len + 5
        worksheet.write(base_row, 1, "Evolução Mensal", workbook.add_format({'bold': True, 'font_size': 14}))
        
        headers = ["Mês", "TMA (min)", "Qtd Chat", "Qtd WhatsApp", "Avaliação Média"]
        for i, h in enumerate(headers):
            worksheet.write(base_row + 2, 1 + i, h, workbook.add_format({'bold': True, 'bg_color': '#1E3A5F', 'font_color': 'white', 'border': 1}))
            
        row = base_row + 3
        chart_refs = {
            'cat_start': (row, 1),
            'tma_col': 2,
            'chat_col': 3,
            'whats_col': 4,
            'eval_col': 5,
            'count': len(monthly_evolution_data)
        }
        
        for data in monthly_evolution_data:
            worksheet.write(row, 1, data['name'], workbook.add_format({'border': 1}))
            worksheet.write(row, 2, data['tma'], workbook.add_format({'border': 1, 'num_format': '0.00'}))
            worksheet.write(row, 3, data['chat'], workbook.add_format({'border': 1}))
            worksheet.write(row, 4, data['whatsapp'], workbook.add_format({'border': 1}))
            worksheet.write(row, 5, data['eval'], workbook.add_format({'border': 1, 'num_format': '0.00'}))
            row += 1
            
        chart_refs['cat_end'] = (row - 1, 1)

        # Charts...
        chart_tma = workbook.add_chart({'type': 'line'})
        chart_tma.add_series({
            'name': 'TMA (min)',
            'categories': [sheet_name, chart_refs['cat_start'][0], 1, chart_refs['cat_end'][0], 1],
            'values':     [sheet_name, chart_refs['cat_start'][0], 2, chart_refs['cat_end'][0], 2],
            'line':       {'color': '#E74C3C', 'width': 2.25},
            'marker':     {'type': 'circle', 'size': 7},
            'data_labels': {'value': True, 'num_format': '0.00'}
        })
        chart_tma.set_title({'name': 'Evolução do TMA'})
        worksheet.insert_chart(f'B{row + 2}', chart_tma)
        
        chart_vol = workbook.add_chart({'type': 'column'})
        chart_vol.add_series({
            'name': 'Chat',
            'categories': [sheet_name, chart_refs['cat_start'][0], 1, chart_refs['cat_end'][0], 1],
            'values':     [sheet_name, chart_refs['cat_start'][0], 3, chart_refs['cat_end'][0], 3],
            'fill':       {'color': '#3498DB'}
        })
        chart_vol.add_series({
            'name': 'WhatsApp',
            'categories': [sheet_name, chart_refs['cat_start'][0], 1, chart_refs['cat_end'][0], 1],
            'values':     [sheet_name, chart_refs['cat_start'][0], 4, chart_refs['cat_end'][0], 4],
            'fill':       {'color': '#2ECC71'}
        })
        chart_vol.set_title({'name': 'Atendimentos de Chat e WhatsApp'})
        worksheet.insert_chart(f'L{row + 2}', chart_vol)
        
        chart_eval = workbook.add_chart({'type': 'line'})
        chart_eval.add_series({
            'name': 'Avaliação Média',
            'categories': [sheet_name, chart_refs['cat_start'][0], 1, chart_refs['cat_end'][0], 1],
            'values':     [sheet_name, chart_refs['cat_start'][0], 5, chart_refs['cat_end'][0], 5],
            'line':       {'color': '#F1C40F', 'width': 2.25},
            'marker':     {'type': 'diamond', 'size': 7},
            'data_labels': {'value': True, 'num_format': '0.00'}
        })
        chart_eval.set_title({'name': 'Avaliação Média Mensal'})
        worksheet.insert_chart(f'B{row + 20}', chart_eval)


def processar_periodo(db, start_date, end_date, target_sectors, nome_aba):
    print(f"\n📅 Processando {nome_aba} ({start_date.date()} a {end_date.date()})...")
    
    pipeline = [
        {"$match": {"createdAt": {"$gte": start_date, "$lte": end_date}}},
        {"$lookup": {"from": "usuarios", "localField": "id_atendente", "foreignField": "_id", "as": "usuario"}},
        {"$unwind": {"path": "$usuario", "preserveNullAndEmptyArrays": True}},
        {"$match": {"usuario.nome": {"$exists": True, "$ne": None}}},
        {"$lookup": {"from": "departamentos", "localField": "setor", "foreignField": "_id", "as": "departamento"}},
        {"$unwind": {"path": "$departamento", "preserveNullAndEmptyArrays": True}},
        {"$match": {"departamento.nome": {"$in": target_sectors}}},
        {"$lookup": {"from": "atendimentos_mensagens", "localField": "_id", "foreignField": "id_rota", "as": "mensagens_info"}}
    ]
    
    cursor = db.atendimentos.aggregate(pipeline, allowDiskUse=True)
    
    agentes_stats = {}
    hourly_counts = {}
    total_processed = 0
    
    period_tma_accum = 0
    period_tma_count = 0
    period_whatsapp = 0
    period_chat = 0
    period_eval_accum = 0
    period_eval_count = 0

    for doc in cursor:
        total_processed += 1
        if total_processed % 2000 == 0:
            print(f"   [{nome_aba}] Processados: {total_processed}...")
            
        nome_agente = doc.get('usuario', {}).get('nome', 'Desconhecido')
        nome_setor = doc.get('departamento', {}).get('nome', 'Indefinido')
        
        if nome_agente not in agentes_stats:
            agentes_stats[nome_agente] = {
                "Setor": nome_setor,
                "Chats": 0, "Lig.": 0, "Total": 0,
                "tma_total": 0, "tme_total": 0, "tmr_total": 0,
                "avaliacao_total": 0, "qtd_avaliacoes": 0
            }
        
        stats = agentes_stats[nome_agente]
        stats["Total"] += 1
        
        canal = doc.get('canal', '')
        calculate_hourly_stats(doc, hourly_counts)

        if canal == 'pabx':
            stats["Lig."] += 1
        else:
            stats["Chats"] += 1
            if canal == 'whatsapp': period_whatsapp += 1
            else: period_chat += 1
            
        inicio = doc.get('createdAt')
        fim = doc.get('fim') or datetime.now()
        if inicio and fim:
            tma_val = (fim - inicio).total_seconds()
            stats["tma_total"] += tma_val
            period_tma_accum += tma_val
            period_tma_count += 1
        
        operacoes = doc.get('operacoes', [])
        abertura_time = None
        primeira_interacao_time = None
        for op in operacoes:
            tipo = op.get('tipo', '')
            if tipo == 'abertura' and not abertura_time: abertura_time = op.get('date')
            if tipo == 'primeiraInteracaoAtendente' and not primeira_interacao_time: primeira_interacao_time = op.get('date')
        
        if abertura_time and primeira_interacao_time:
            tempo_espera_sec = (primeira_interacao_time - abertura_time).total_seconds()
            stats["tme_total"] += max(0, tempo_espera_sec)
        
        if canal != 'pabx':
            stats["tmr_total"] += calculate_tmr(doc)
            
        evaluations = doc.get('evaluations', [])
        if evaluations and isinstance(evaluations, list):
            for evaluation in evaluations:
                if isinstance(evaluation, dict):
                    rating = evaluation.get('likert', {}).get('rating')
                    if rating is not None:
                        stats["avaliacao_total"] += rating
                        stats["qtd_avaliacoes"] += 1
                        period_eval_accum += rating
                        period_eval_count += 1
    
    data_list = []
    for nome, stats in agentes_stats.items():
        qtd = stats["Total"]
        tma = stats["tma_total"] / qtd if qtd > 0 else 0
        tme = stats["tme_total"] / qtd if qtd > 0 else 0
        tmr = stats["tmr_total"] / qtd if qtd > 0 else 0
        aval = stats["avaliacao_total"] / stats["qtd_avaliacoes"] if stats["qtd_avaliacoes"] > 0 else 0
        
        data_list.append({
            "Agente": nome, "Setor": stats["Setor"],
            "Chats": stats["Chats"], "Lig.": stats["Lig."], "Total": qtd,
            "TMA": formatar_tempo(tma), "TME": formatar_tempo(tme), "TMR": formatar_tempo(tmr),
            "Avaliação": round(aval, 1) if aval > 0 else "N/A"
        })
        
    df = pd.DataFrame(data_list)
    if not df.empty:
        df = df.sort_values(by="Total", ascending=False)
        
    avg_tma = (period_tma_accum / period_tma_count / 60) if period_tma_count > 0 else 0
    avg_eval = (period_eval_accum / period_eval_count) if period_eval_count > 0 else 0
    
    period_summary = {
        'name': nome_aba, 'tma': avg_tma, 'whatsapp': period_whatsapp, 'chat': period_chat, 'eval': avg_eval
    }
    
    return df, hourly_counts, period_summary

def gerar_relatorio():
    print("🚀 Iniciando geração do relatório Mensal (SAC e Suporte)...")
    db = get_db()
    
    target_sectors = ["03 - ⚙️ Suporte", "02 - 🎧 SAC"]
    
    meses_info = [
        ("Janeiro_2025", datetime(2025, 1, 1), datetime(2025, 1, 31, 23, 59, 59)),
        ("Fevereiro_2025", datetime(2025, 2, 1), datetime(2025, 2, 28, 23, 59, 59)),
        ("Março_2025", datetime(2025, 3, 1), datetime(2025, 3, 31, 23, 59, 59)),
        ("Abril_2025", datetime(2025, 4, 1), datetime(2025, 4, 30, 23, 59, 59)),
        ("Maio_2025", datetime(2025, 5, 1), datetime(2025, 5, 31, 23, 59, 59)),
        ("Junho_2025", datetime(2025, 6, 1), datetime(2025, 6, 30, 23, 59, 59)),
        ("Julho_2025", datetime(2025, 7, 1), datetime(2025, 7, 31, 23, 59, 59)),
        ("Agosto_2025", datetime(2025, 8, 1), datetime(2025, 8, 31, 23, 59, 59)),
        ("Setembro_2025", datetime(2025, 9, 1), datetime(2025, 9, 30, 23, 59, 59)),
        ("Outubro_2025", datetime(2025, 10, 1), datetime(2025, 10, 31, 23, 59, 59)),
        ("Novembro_2025", datetime(2025, 11, 1), datetime(2025, 11, 30, 23, 59, 59)),
        ("Dezembro_2025", datetime(2025, 12, 1), datetime(2025, 12, 31, 23, 59, 59)),
        ("Consolidado", datetime(2025, 1, 1), datetime(2025, 12, 31, 23, 59, 59))
    ]
    
    output_file = "relatorio_sac_suporte_mensal.xlsx"
    print(f"\n💾 Preparando arquivo {output_file}...")
    
    monthly_stats_collection = []
    
    with pd.ExcelWriter(output_file, engine='xlsxwriter') as writer:
        workbook = writer.book
        
        header_format = workbook.add_format({
            'bold': True, 'text_wrap': True, 'valign': 'top',
            'fg_color': '#1E3A5F', 'font_color': '#FFFFFF', 'border': 1, 'align': 'center'
        })
        
        for nome_aba, start, end in meses_info:
            df, hourly_stats, period_summary = processar_periodo(db, start, end, target_sectors, nome_aba)
            
            if nome_aba != "Consolidado":
                monthly_stats_collection.append(period_summary)
            
            if df.empty:
                print(f"⚠️  Nenhum dado encontrado para {nome_aba}")
                continue
                
            df.to_excel(writer, index=False, sheet_name=nome_aba, startrow=1)
            worksheet = writer.sheets[nome_aba]
            
            for col_num, value in enumerate(df.columns.values):
                worksheet.write(1, col_num, value, header_format)
                
            worksheet.set_column('A:A', 30)
            worksheet.set_column('B:B', 20)
            worksheet.set_column('C:I', 15)
            
            evolution_data = monthly_stats_collection if nome_aba == "Consolidado" else None
            add_native_charts(workbook, worksheet, len(df), nome_aba, hourly_data=hourly_stats, monthly_evolution_data=evolution_data)

    print("\n✅ Relatório gerado com sucesso!")

if __name__ == "__main__":
    gerar_relatorio()
