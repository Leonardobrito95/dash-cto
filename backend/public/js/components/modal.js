// Modal de Detalhes de Chamada
// numero     = id_user (chave de lookup no backend)
// displayNumero = telefone legível para o header (opcional; fallback = numero)
async function showCallDetailsModal(numero, start, end, displayNumero) {
    displayNumero = displayNumero || numero;
    // Remover modal anterior se existir
    const existing = document.getElementById('callDetailsModal');
    if (existing) existing.remove();

    // Mostrar loading
    const loadingHTML = `
        <div id="callDetailsModal" style="
            position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.75); display: flex; align-items: center;
            justify-content: center; z-index: 9999;
        " onclick="closeCallDetailsModal(event)">
            <div style="background:#1e293b;border-radius:12px;padding:32px;color:#94a3b8;font-size:1rem;">
                <i class="fas fa-spinner fa-spin"></i> Carregando...
            </div>
        </div>`;
    document.body.insertAdjacentHTML('beforeend', loadingHTML);

    try {
        const setor = window.currentSetor || 'todos';
        const data = await getHistoricoNumero(numero, start, end, setor);

        // O endpoint retorna: { numero, total_historico, historico: [{protocolo, canal, status, data, fim, duracao, agente, setor}] }
        const historico = data.historico || [];
        const total = data.total_historico || historico.length;

        const statusLabel = (s) => {
            if (s === 'F') return { txt: 'Finalizado', color: '#34d399', icon: 'fa-check-circle' };
            if (s === 'EA') return { txt: 'Em Andamento', color: '#3b82f6', icon: 'fa-clock' };
            return { txt: s || 'Desconhecido', color: '#94a3b8', icon: 'fa-question-circle' };
        };

        const fmtDuracao = (s) => {
            if (!s || s <= 0) return '-';
            const m = Math.floor(s / 60), sec = Math.floor(s % 60);
            return m > 0 ? `${m}min ${sec}s` : `${sec}s`;
        };

        const rowsHTML = historico.length ? historico.map(h => {
            const st = statusLabel(h.status);
            const canal = h.canal === 'whatsapp'
                ? '<i class="fab fa-whatsapp" style="color:#25d366"></i> WhatsApp'
                : '<i class="fas fa-phone" style="color:#3b82f6"></i> PABX';
            return `
                <tr style="border-bottom:1px solid #1e293b;">
                    <td style="padding:10px 12px;color:#e2e8f0;font-size:0.8rem;">${h.protocolo || '-'}</td>
                    <td style="padding:10px 12px;">${canal}</td>
                    <td style="padding:10px 12px;">
                        <span style="color:${st.color};font-size:0.82rem;">
                            <i class="fas ${st.icon}"></i> ${st.txt}
                        </span>
                    </td>
                    <td style="padding:10px 12px;color:#94a3b8;font-size:0.8rem;">${formatDateTime(h.data)}</td>
                    <td style="padding:10px 12px;color:#94a3b8;font-size:0.8rem;">${fmtDuracao(h.duracao)}</td>
                    <td style="padding:10px 12px;color:#cbd5e1;font-size:0.8rem;">${h.agente || '<span style="color:#475569">Não atendido</span>'}</td>
                    <td style="padding:10px 12px;color:#64748b;font-size:0.78rem;">${h.setor || '-'}</td>
                </tr>`;
        }).join('') : `
            <tr><td colspan="7" style="padding:24px;text-align:center;color:#475569;">
                Nenhum registro encontrado no período.
            </td></tr>`;

        const modalContent = `
            <div id="callDetailsModal" style="
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: rgba(0,0,0,0.75); display: flex; align-items: center;
                justify-content: center; z-index: 9999;
            " onclick="closeCallDetailsModal(event)">
                <div style="
                    background: #0f172a; border-radius: 14px; padding: 0;
                    max-width: 950px; width: 95%; max-height: 85vh;
                    overflow: hidden; box-shadow: 0 24px 64px rgba(0,0,0,0.6);
                    display: flex; flex-direction: column;
                    border: 1px solid #1e293b;
                " onclick="event.stopPropagation()">

                    <!-- Header -->
                    <div style="
                        background: linear-gradient(135deg, #1e293b, #0f172a);
                        padding: 20px 24px; border-bottom: 1px solid #1e293b;
                        display: flex; align-items: center; justify-content: space-between;
                        flex-shrink: 0;
                    ">
                        <div style="display:flex;align-items:center;gap:12px;">
                            <div style="
                                width:40px;height:40px;border-radius:10px;
                                background:rgba(59,130,246,0.15);
                                display:flex;align-items:center;justify-content:center;
                            ">
                                <i class="fas fa-phone" style="color:#3b82f6;font-size:1.1rem;"></i>
                            </div>
                            <div>
                                <div style="color:#f1f5f9;font-size:1.1rem;font-weight:700;">
                                    Histórico do Número
                                </div>
                                <div style="color:#64748b;font-size:0.8rem;margin-top:2px;">
                                    <i class="fas fa-phone"></i> ${displayNumero}
                                    &nbsp;·&nbsp;
                                    <span style="color:#3b82f6;">${total} registro${total !== 1 ? 's' : ''}</span> no período
                                </div>
                            </div>
                        </div>
                        <button onclick="closeCallDetailsModal()" style="
                            background: rgba(239,68,68,0.15); color: #ef4444;
                            border: 1px solid rgba(239,68,68,0.3); padding: 8px 16px;
                            border-radius: 8px; cursor: pointer; font-size: 0.85rem;
                            transition: background 0.2s;
                        " onmouseover="this.style.background='rgba(239,68,68,0.3)'"
                           onmouseout="this.style.background='rgba(239,68,68,0.15)'">
                            <i class="fas fa-times"></i> Fechar
                        </button>
                    </div>

                    <!-- Tabela -->
                    <div style="overflow-y: auto; flex: 1;">
                        <table style="width:100%;border-collapse:collapse;">
                            <thead>
                                <tr style="background:#1e293b;position:sticky;top:0;z-index:1;">
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Protocolo</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Canal</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Status</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Data/Hora</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Duração</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Agente</th>
                                    <th style="padding:10px 12px;text-align:left;color:#64748b;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;">Setor</th>
                                </tr>
                            </thead>
                            <tbody style="background:#0f172a;">
                                ${rowsHTML}
                            </tbody>
                        </table>
                    </div>

                    <!-- Footer -->
                    <div style="
                        padding: 12px 24px; border-top: 1px solid #1e293b;
                        color: #475569; font-size: 0.78rem; flex-shrink: 0;
                        background: #0f172a;
                    ">
                        <i class="fas fa-info-circle"></i>
                        Clique fora do painel para fechar
                    </div>
                </div>
            </div>`;

        // Substituir loading pelo modal real
        const current = document.getElementById('callDetailsModal');
        if (current) current.remove();
        document.body.insertAdjacentHTML('beforeend', modalContent);

    } catch (error) {
        console.error('Erro ao carregar detalhes:', error);
        const current = document.getElementById('callDetailsModal');
        if (current) current.remove();
        // Mostrar erro inline
        const errHTML = `
            <div id="callDetailsModal" style="
                position:fixed;top:0;left:0;width:100%;height:100%;
                background:rgba(0,0,0,0.75);display:flex;align-items:center;
                justify-content:center;z-index:9999;
            " onclick="closeCallDetailsModal(event)">
                <div style="background:#1e293b;border-radius:12px;padding:32px;max-width:400px;text-align:center;">
                    <i class="fas fa-exclamation-triangle" style="color:#ef4444;font-size:2rem;"></i>
                    <p style="color:#f1f5f9;margin:16px 0 8px;">Erro ao carregar detalhes</p>
                    <p style="color:#64748b;font-size:0.85rem;">${error.message}</p>
                    <button onclick="closeCallDetailsModal()" style="
                        margin-top:16px;background:#ef4444;color:white;border:none;
                        padding:8px 20px;border-radius:8px;cursor:pointer;
                    ">Fechar</button>
                </div>
            </div>`;
        document.body.insertAdjacentHTML('beforeend', errHTML);
    }
}

function closeCallDetailsModal(event) {
    if (!event || event.target.id === 'callDetailsModal') {
        const modal = document.getElementById('callDetailsModal');
        if (modal) modal.remove();
    }
}
