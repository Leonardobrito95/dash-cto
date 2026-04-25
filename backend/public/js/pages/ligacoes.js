// Página Ligações

let selectedSetor = null;
let pieChart = null;
let barChart = null;

async function renderLigacoes(dateRange) {
    const content = document.getElementById('content');

    try {
        showLoading();

        if (!window.getLigacoesKPIs || !window.getListasChamadas) {
            throw new Error('Funções de API não carregadas');
        }

        const setor = window.currentSetor || 'todos';
        const setorAtivoReceptivo = selectedSetor || setor;

        const [
            kpisData, setorData, ativoData, listasData, motivosData,
            picoHoraData, fcrData, totalConsolidadoData, recorrentesData, heatmapData
        ] = await Promise.all([
            getLigacoesKPIs(dateRange.start, dateRange.end, setor),
            getLigacoesPorSetor(dateRange.start, dateRange.end, setor),
            getAtivoReceptivo(dateRange.start, dateRange.end, setorAtivoReceptivo),
            getListasChamadas(dateRange.start, dateRange.end, setor),
            getMotivosContagem(dateRange.start, dateRange.end, setor),
            getPicoHora(dateRange.start, dateRange.end, setor),
            getFCR(dateRange.start, dateRange.end, setor),
            getTotalConsolidado(dateRange.start, dateRange.end, setor),
            getLigacoesRecorrentes(dateRange.start, dateRange.end, setor, 3),
            getHeatmapNA(dateRange.start, dateRange.end, setor)
        ]);

        const kpis = kpisData.data;
        const setores = setorData.data;
        const ativoReceptivo = ativoData.data;
        const { nao_atendidas, recuperadas } = listasData;
        const motivos = motivosData.data;
        const picoHora = picoHoraData.data;
        const fcr = fcrData.data;
        const totalConsolidado = totalConsolidadoData.data;
        const recorrentes = recorrentesData.data || [];
        const heatmap = heatmapData || { labels: [], datasets: [] };

        function formatTimeElapsed(date) {
            const now = new Date();
            const past = new Date(date);
            const diffMs = now - past;
            const diffMins = Math.floor(diffMs / 60000);
            const diffHours = Math.floor(diffMins / 60);
            const diffDays = Math.floor(diffHours / 24);
            if (diffMins < 60) return `há ${diffMins} min`;
            if (diffHours < 24) return `há ${diffHours}h`;
            if (diffDays === 1) return 'há 1 dia';
            return `há ${diffDays} dias`;
        }

        function getChannelIcon(canal) {
            return canal === 'whatsapp'
                ? '<i class="fab fa-whatsapp icon-whatsapp"></i>'
                : '<i class="fas fa-phone icon-phone"></i>';
        }

        // ── FCR helpers ──────────────────────────────────────
        const fcrPct = fcr?.fcr_percent || 0;
        const fcrColor = fcrPct >= 80 ? '#a78bfa' : fcrPct >= 70 ? '#34d399' : fcrPct >= 60 ? '#fbbf24' : '#f87171';
        const fcrLabel = fcrPct >= 80 ? 'Classe Mundial' : fcrPct >= 70 ? 'Excelente' : fcrPct >= 60 ? 'Bom' : 'Abaixo da Meta';
        const fcrAccent = fcrPct >= 70 ? 'accent-green' : 'accent-red';
        const fcrIconColor = fcrPct >= 70 ? 'green' : 'red';
        const fcrIcon = fcrPct >= 70 ? 'fa-check-circle' : 'fa-exclamation-triangle';

        // ── KPIs ──────────────────────────────────────────────
        const kpiHtml = renderKPIsUltra([
            { title: 'Total', value: kpis.total || 0, color: 'primary', icon: 'fa-phone' },
            { title: 'Atendidas', value: kpis.atendidas || 0, color: 'success', icon: 'fa-check-circle' },
            { title: 'Não Atend.', value: kpis.nao_atendidas || 0, color: 'danger', icon: 'fa-times-circle' },
            { title: 'Recuperadas', value: kpis.recuperadas || 0, color: 'info', icon: 'fa-redo' },
            { title: 'Taxa', value: `${kpis.taxa || 0}%`, color: 'warning', icon: 'fa-chart-line' }
        ]);

        content.innerHTML = `
            ${kpiHtml}

            <!-- ── Gráficos principais ─────────────────────── -->
            <div class="row g-3 mb-3">

                <!-- Distribuição por Setor -->
                <div class="col-lg-4 col-md-6">
                    <div class="cc-card accent-blue h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon blue"><i class="fas fa-chart-pie"></i></div>
                                <div>
                                    <div class="card-title">Distribuição por Setor</div>
                                    <div class="card-subtitle">Volume de ligações por departamento</div>
                                </div>
                            </div>
                        </div>
                        <div class="card-body" style="position:relative;height:220px;">
                            <canvas id="setorChart"></canvas>
                        </div>
                    </div>
                </div>

                <!-- Ativo vs Receptivo -->
                <div class="col-lg-4 col-md-6">
                    <div class="cc-card accent-cyan h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon cyan"><i class="fas fa-exchange-alt"></i></div>
                                <div>
                                    <div class="card-title">
                                        Ativo vs Receptivo
                                        ${selectedSetor ? `<span style="font-size:0.65rem;color:#64748b;margin-left:6px;">(${selectedSetor})</span>` : ''}
                                    </div>
                                    <div class="card-subtitle">Origem das ligações no período</div>
                                </div>
                            </div>
                            ${selectedSetor ? `<button class="btn btn-sm btn-outline-secondary" onclick="clearSetorFilter()" style="font-size:0.7rem;padding:2px 8px;">Limpar</button>` : ''}
                        </div>
                        <div class="card-body" style="position:relative;height:220px;">
                            <canvas id="ativoChart"></canvas>
                        </div>
                    </div>
                </div>

                <!-- Recorrentes (condicional) -->
                ${recorrentes.length > 0 ? `
                <div class="col-lg-4 col-md-6">
                    <div class="cc-card accent-amber h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon amber"><i class="fas fa-redo"></i></div>
                                <div>
                                    <div class="card-title">Recorrentes <span class="cc-badge warning ms-1">${recorrentes.length}</span></div>
                                    <div class="card-subtitle">Números com múltiplas tentativas sem resposta</div>
                                </div>
                            </div>
                        </div>
                        <div class="card-body p-0">
                            <div class="cc-scroll">
                                <table class="cc-table">
                                    <thead><tr>
                                        <th>Número</th>
                                        <th class="text-center">Tent.</th>
                                        <th class="text-center">Status</th>
                                    </tr></thead>
                                    <tbody>
                                        ${recorrentes.slice(0, 10).map(item => `
                                            <tr>
                                                <td>${item.numero}</td>
                                                <td class="text-center"><span class="cc-badge danger">${item.tentativas}x</span></td>
                                                <td class="text-center" style="color:${item.recuperado ? '#34d399' : '#f87171'};">
                                                    <i class="fas ${item.recuperado ? 'fa-check-circle' : 'fa-times-circle'}"></i>
                                                </td>
                                            </tr>`).join('')}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>` : ''}
            </div>

            <!-- ── Não Atendidas + Recuperadas ──────────────── -->
            <div class="row g-3 mb-3">
                <div class="col-lg-6">
                    <div class="cc-card accent-red h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon red"><i class="fas fa-phone-slash"></i></div>
                                <div>
                                    <div class="card-title">Não Atendidas <span class="cc-badge danger ms-2">${nao_atendidas.length}</span></div>
                                    <div class="card-subtitle">Ligações sem resposta no período</div>
                                </div>
                            </div>
                            <button onclick="exportarNaoAtendidas()" class="btn btn-sm btn-outline-danger" style="font-size:0.7rem;padding:2px 10px;">
                                <i class="fas fa-download"></i> CSV
                            </button>
                        </div>
                        <div class="card-body p-0">
                            <div class="cc-scroll">
                                <table class="cc-table">
                                    <thead><tr>
                                        <th>Data/Hora</th><th>Número</th><th>Elapsed</th>
                                    </tr></thead>
                                    <tbody>
                                        ${nao_atendidas.length ? nao_atendidas.map(item => {
            const isRecovered = item.recuperado;
            const isCritical = item.critica;
            const tentativas = item.tentativas || 1;
            const colStyle = isRecovered ? 'style="color:#34d399"' : isCritical ? 'style="color:#fbbf24"' : '';
            const recIcon = isRecovered ? '<i class="fas fa-check-circle" style="color:#34d399"></i> ' : '';
            const critIcon = isCritical ? '<i class="fas fa-exclamation-triangle" style="color:#fbbf24"></i> ' : '';
            const leftBorder = isCritical ? 'border-left:3px solid #ef4444;' : '';
            const chanIcon = getChannelIcon(item.canal || 'pabx');
            const elapsed = formatTimeElapsed(item.data);
            const tentBadge = tentativas > 1 ? `<span class="cc-badge danger ms-1">${tentativas}x</span>` : '';
            let title = '';
            if (isRecovered) title = `Recuperado em ${formatDateTime(item.data_recuperacao)}`;
            else if (isCritical) title = `CRÍTICO: ${tentativas} tentativas`;
            // item.cid = id_user (chave estável para lookup); item.numero = telefone para exibição
            const lookupKey = item.cid || item.numero;
            return `<tr style="cursor:pointer;${leftBorder}" title="${title}"
                                                onclick="showCallDetailsModal('${lookupKey}','${dateRange.start}','${dateRange.end}','${item.numero}')">
                                                <td ${colStyle}>${formatDateTime(item.data)}</td>
                                                <td>${chanIcon} ${critIcon}${recIcon}<span ${colStyle}>${item.numero}</span>${tentBadge}</td>
                                                <td style="color:#64748b;">${elapsed}</td>
                                            </tr>`;
        }).join('') : '<tr><td colspan="3" class="text-center" style="color:#475569;padding:20px;">Nenhuma ligação encontrada</td></tr>'}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-lg-6">
                    <div class="cc-card accent-green h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon green"><i class="fas fa-phone-volume"></i></div>
                                <div>
                                    <div class="card-title">Recuperadas <span class="cc-badge success ms-2">${recuperadas.length}</span></div>
                                    <div class="card-subtitle">Clientes que retornaram após não atendimento</div>
                                </div>
                            </div>
                        </div>
                        <div class="card-body p-0">
                            <div class="cc-scroll">
                                <table class="cc-table">
                                    <thead><tr>
                                        <th>Data NA</th><th>Número</th><th>Recuperado em</th>
                                    </tr></thead>
                                    <tbody>
                                        ${recuperadas.length ? recuperadas.map(item => `
                                            <tr>
                                                <td>${formatDateTime(item.data)}</td>
                                                <td>${item.numero}</td>
                                                <td style="color:#34d399;">${formatDateTime(item.data_recuperacao)}</td>
                                            </tr>`).join('') : '<tr><td colspan="3" class="text-center" style="color:#475569;padding:20px;">Nenhuma recuperada</td></tr>'}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- ── Motivos + Estatísticas ─────────────────── -->
            <div class="row g-3 mb-3">
                <!-- Motivos -->
                <div class="col-lg-5">
                    <div class="cc-card accent-blue h-100">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon blue"><i class="fas fa-clipboard-list"></i></div>
                                <div>
                                    <div class="card-title">Motivos de Contato <span class="cc-badge primary ms-2">${motivos.reduce((s, m) => s + m.quantidade, 0)}</span></div>
                                    <div class="card-subtitle">Razões registradas nos atendimentos finalizados</div>
                                </div>
                            </div>
                        </div>
                        <div class="card-body p-0">
                            <div class="cc-scroll">
                                <table class="cc-table">
                                    <thead><tr>
                                        <th>Motivo</th><th class="text-end">Qtd</th><th class="text-end">%</th>
                                    </tr></thead>
                                    <tbody>
                                        ${motivos.length ? renderMotivosRows(motivos) : '<tr><td colspan="3" class="text-center" style="color:#475569;padding:20px;">Nenhum motivo encontrado</td></tr>'}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Estatísticas (Total + FCR + Nível + Pico) -->
                <div class="col-lg-7">
                    <div class="row g-3">
                        <div class="col-4">
                            <div class="cc-card accent-blue">
                                <div class="card-header">
                                    <div class="card-header-left">
                                        <div class="card-header-icon blue" style="width:22px;height:22px;font-size:0.75rem;"><i class="fas fa-chart-bar"></i></div>
                                        <div class="card-title" style="font-size:0.75rem;">Total</div>
                                    </div>
                                </div>
                                <div class="card-body" style="padding:0.6rem 1rem;">
                                    <div style="font-size:1.6rem;font-weight:700;color:#60a5fa;">${totalConsolidado?.total || 0}</div>
                                    <div class="card-subtitle">WA: ${totalConsolidado?.whatsapp || 0} | PBX: ${totalConsolidado?.pabx || 0}</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="cc-card accent-green">
                                <div class="card-header">
                                    <div class="card-header-left">
                                        <div class="card-header-icon green" style="width:22px;height:22px;font-size:0.75rem;"><i class="fas fa-check-circle"></i></div>
                                        <div class="card-title" style="font-size:0.75rem;">FCR <i class="fas fa-info-circle" style="font-size:0.6rem;color:#64748b;cursor:help;" title="First Contact Resolution"></i></div>
                                    </div>
                                </div>
                                <div class="card-body" style="padding:0.6rem 1rem;">
                                    <div style="font-size:1.6rem;font-weight:700;color:#34d399;">${fcrPct}%</div>
                                    <div class="card-subtitle">${fcr?.resolvidos_primeiro_contato || 0} de ${fcr?.total_finalizados || 0}</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="cc-card ${fcrAccent}">
                                <div class="card-header">
                                    <div class="card-header-left">
                                        <div class="card-header-icon ${fcrIconColor}" style="width:22px;height:22px;font-size:0.75rem;"><i class="fas ${fcrIcon}"></i></div>
                                        <div class="card-title" style="font-size:0.75rem;">Nível FCR</div>
                                    </div>
                                </div>
                                <div class="card-body" style="padding:0.6rem 1rem;">
                                    <div style="font-size:0.9rem;font-weight:700;color:${fcrColor};">${fcrLabel}</div>
                                    <div class="card-subtitle">Meta ≥70% · Ideal ≥80%</div>
                                </div>
                            </div>
                        </div>
                        <div class="col-12">
                            <div class="cc-card accent-blue">
                                <div class="card-header">
                                    <div class="card-header-left">
                                        <div class="card-header-icon blue"><i class="fas fa-clock"></i></div>
                                        <div>
                                            <div class="card-title">Pico por Hora</div>
                                            <div class="card-subtitle">Distribuição horária das ligações</div>
                                        </div>
                                    </div>
                                </div>
                                <div class="card-body">
                                    <div id="picoHoraInfo" style="margin-bottom:6px;padding:4px 8px;background:rgba(59,130,246,0.1);border-radius:4px;border-left:2px solid #3b82f6;">
                                        <p style="color:#60a5fa;font-size:0.75rem;margin:0;">Calculando...</p>
                                    </div>
                                    <div style="position:relative;height:140px;">
                                        <canvas id="picoHoraChart"></canvas>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- ── Heatmap ──────────────────────────────────── -->
            ${heatmap.datasets && heatmap.datasets.length > 0 ? `
            <div class="row g-3 mb-3">
                <div class="col-12">
                    <div class="cc-card accent-red">
                        <div class="card-header">
                            <div class="card-header-left">
                                <div class="card-header-icon red"><i class="fas fa-fire"></i></div>
                                <div>
                                    <div class="card-title">Heatmap de Não Atendidas</div>
                                    <div class="card-subtitle">Concentração de perdas por hora e dia da semana</div>
                                </div>
                            </div>
                        </div>
                        <div class="card-body">
                            <div style="position:relative;height:340px;">
                                <canvas id="heatmapChart"></canvas>
                            </div>
                        </div>
                    </div>
                </div>
            </div>` : ''}
        `;

        // Render charts
        renderSetorChart(setores);
        renderAtivoChart(ativoReceptivo);
        renderPicoHoraChart(picoHora);
        if (heatmap.datasets && heatmap.datasets.length > 0) {
            renderHeatmapChart(heatmap);
        }

        hideLoading();
    } catch (error) {
        console.error('Erro ao carregar Ligações:', error);
        content.innerHTML = `<div class="cc-card p-4 text-center" style="margin:2rem 0;">
            <div style="color:#f87171;font-size:1.5rem;margin-bottom:1rem;"><i class="fas fa-exclamation-circle"></i></div>
            <h5 style="color:#f87171;">Erro ao carregar dados</h5>
            <p style="color:#94a3b8;margin-bottom:0.5rem;"><strong>Mensagem:</strong> ${error.message}</p>
            <button onclick="renderLigacoes(window.currentDateRange)" class="btn btn-primary btn-sm mt-3">
                <i class="fas fa-redo"></i> Tentar Novamente
            </button>
        </div>`;
        hideLoading();
    }
}

function formatDateTime(isoString) {
    if (!isoString) return '-';
    try {
        return new Date(isoString).toLocaleString('pt-BR');
    } catch (e) {
        return isoString;
    }
}

function renderMotivosRows(motivos) {
    const total = motivos.reduce((sum, m) => sum + m.quantidade, 0);
    return motivos.map(item => {
        const pct = total > 0 ? ((item.quantidade / total) * 100).toFixed(1) : 0;
        return `<tr>
            <td>${item.motivo}</td>
            <td class="text-end" style="font-weight:600;">${item.quantidade}</td>
            <td class="text-end" style="color:#34d399;">${pct}%</td>
        </tr>`;
    }).join('');
}

function renderSetorChart(data) {
    const ctx = document.getElementById('setorChart');
    if (pieChart) pieChart.destroy();
    if (typeof ChartDataLabels !== 'undefined') Chart.register(ChartDataLabels);

    pieChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(d => d.name),
            datasets: [{
                data: data.map(d => d.value),
                backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            layout: { padding: { left: 20 } },
            plugins: {
                legend: {
                    position: 'left',
                    labels: { color: '#f1f5f9', boxWidth: 12, padding: 15, font: { size: 11 } }
                },
                tooltip: {
                    backgroundColor: '#1e293b', titleColor: '#f8fafc',
                    bodyColor: '#f8fafc', borderColor: '#374151', borderWidth: 1
                },
                datalabels: {
                    color: '#fff',
                    font: { weight: 'bold', size: 11 },
                    formatter: (value, ctx) => {
                        const sum = ctx.chart.data.datasets[0].data.reduce((a, b) => a + b, 0);
                        return ((value * 100) / sum).toFixed(1) + '%';
                    },
                    anchor: 'end', align: 'start', offset: 5
                }
            },
            onClick: (event, elements) => {
                if (elements.length > 0) {
                    const setor = data[elements[0].index].name;
                    selectedSetor = selectedSetor === setor ? null : setor;
                    renderLigacoes(window.currentDateRange);
                }
            }
        }
    });
}

function renderAtivoChart(data) {
    const ctx = document.getElementById('ativoChart');
    if (barChart) barChart.destroy();

    const bgColors = data.map(d => d.name === 'Ativo' ? '#10b981' : '#3b82f6');

    barChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.name),
            datasets: [{
                label: 'Quantidade',
                data: data.map(d => d.value),
                backgroundColor: bgColors,
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                datalabels: { color: '#fff', font: { weight: 'bold' }, anchor: 'end', align: 'top', offset: -4 }
            },
            scales: {
                y: { beginAtZero: true, grid: { color: '#374151' }, ticks: { color: '#9ca3af' } },
                x: { grid: { display: false }, ticks: { color: '#9ca3af' } }
            }
        }
    });
}

function clearSetorFilter() {
    selectedSetor = null;
    renderLigacoes(window.currentDateRange || {
        start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString(),
        end: new Date().toISOString()
    });
}

function renderHeatmapChart(heatmap) {
    const ctx = document.getElementById('heatmapChart');
    if (!ctx) return;
    try {
        const colors = [
            'rgba(239,68,68,0.8)', 'rgba(59,130,246,0.8)', 'rgba(16,185,129,0.8)',
            'rgba(245,158,11,0.8)', 'rgba(168,85,247,0.8)', 'rgba(236,72,153,0.8)',
            'rgba(20,184,166,0.8)'
        ];
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: heatmap.labels,
                datasets: heatmap.datasets.map((ds, idx) => ({
                    label: ds.label,
                    data: ds.data,
                    backgroundColor: colors[idx % colors.length],
                    borderColor: colors[idx % colors.length].replace('0.8', '1'),
                    borderWidth: 1
                }))
            },
            options: {
                responsive: true, maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true, position: 'top',
                        labels: { color: '#94a3b8', font: { size: 11 }, padding: 10, boxWidth: 12 }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(15,23,42,0.95)', titleColor: '#f1f5f9',
                        bodyColor: '#cbd5e1', borderColor: '#334155', borderWidth: 1, padding: 12,
                        callbacks: {
                            title: (items) => `${items[0].label}`,
                            label: (context) => `${context.dataset.label}: ${context.parsed.y} chamadas`
                        }
                    }
                },
                scales: {
                    x: { stacked: true, grid: { display: false }, ticks: { color: '#9ca3af', font: { size: 10 }, maxRotation: 45, minRotation: 45 } },
                    y: { stacked: true, beginAtZero: true, grid: { color: '#374151' }, ticks: { color: '#9ca3af', font: { size: 11 } } }
                }
            }
        });
    } catch (error) {
        console.error('Erro ao criar heatmap:', error);
    }
}

let picoHoraChart = null;

function renderPicoHoraChart(picoHora) {
    const ctx = document.getElementById('picoHoraChart');
    if (!ctx) return;

    if (!picoHora || !Array.isArray(picoHora) || picoHora.length === 0) {
        picoHora = Array.from({ length: 24 }, (_, i) => ({ hora: i, quantidade: 0 }));
    }

    if (picoHoraChart) picoHoraChart.destroy();
    if (typeof ChartDataLabels !== 'undefined') Chart.register(ChartDataLabels);

    const horas = picoHora.map(item => `${item.hora}h`);
    const dados = picoHora.map(item => item.quantidade);
    const maxQtd = Math.max(...dados);
    const horaPico = picoHora[dados.indexOf(maxQtd)]?.hora || 0;

    const picoInfo = document.getElementById('picoHoraInfo');
    if (picoInfo) {
        picoInfo.innerHTML = `<p style="color:#3b82f6;font-size:0.75rem;margin:0;">
            🔥 <strong>Hora de Pico:</strong> ${horaPico}h com <strong>${maxQtd}</strong> atendimentos
        </p>`;
    }

    picoHoraChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: horas,
            datasets: [{
                label: 'Atendimentos',
                data: dados,
                borderColor: '#f97316',
                backgroundColor: (context) => {
                    const g = context.chart.ctx.createLinearGradient(0, 0, 0, 280);
                    g.addColorStop(0, 'rgba(249,115,22,0.3)');
                    g.addColorStop(1, 'rgba(249,115,22,0)');
                    return g;
                },
                borderWidth: 2, fill: true, tension: 0.4,
                pointRadius: 0, pointHoverRadius: 4,
                pointHoverBackgroundColor: '#f97316', pointHoverBorderColor: '#fff', pointHoverBorderWidth: 2
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                datalabels: {
                    display: true, color: '#ffffff', align: 'top', anchor: 'end',
                    font: { weight: 'bold', size: 11 },
                    formatter: v => v > 0 ? v : ''
                },
                tooltip: {
                    backgroundColor: '#1e293b', titleColor: '#f8fafc',
                    bodyColor: '#f8fafc', borderColor: '#334155', borderWidth: 1,
                    padding: 8, displayColors: false,
                    callbacks: {
                        title: (items) => `Hora: ${items[0].label}`,
                        label: (item) => `${item.parsed.y} atendimentos`
                    }
                },
                zoom: {
                    zoom: { wheel: { enabled: true, speed: 0.1 }, pinch: { enabled: true }, mode: 'x' },
                    pan: { enabled: true, mode: 'x' }
                }
            },
            scales: {
                y: { beginAtZero: true, grid: { color: '#374151' }, ticks: { color: '#9ca3af', font: { size: 11 }, maxTicksLimit: 5 } },
                x: { grid: { display: false }, ticks: { color: '#9ca3af', font: { size: 10 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 12 } }
            },
            interaction: { intersect: false, mode: 'index' }
        }
    });
}
