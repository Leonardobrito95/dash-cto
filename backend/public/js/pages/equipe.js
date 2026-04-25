// Página Equipe

let selectedEquipeSetor = null;
// Variáveis para gráficos
let equipeEvolucaoChart = null;
let setoresComparativoChart = null;
let tmaChart = null;
let rankingChart = null; // Graph Ranking Avaliação
let picoHoraEquipeChart = null; // Graph Pico Hora Equipe

// Armazena range local para o gráfico de volume
let evolucaoVolumeRange = '3M';

// Estado do Filtro de Agentes
let excludedAgents = new Set();
let activeAgents = []; // Lista carregada do backend

async function renderEquipe(dateRange) {
    const content = document.getElementById('content');

    try {
        showLoading();

        // Usar filtro global de setor
        const setor = window.currentSetor || 'todos';

        // Converter Set para Array para API
        const excludedArray = Array.from(excludedAgents);

        // 0. Carregar Lista de Agentes (apenas se vazia ou se mudou o setor drasticamente? melhor recarregar sempre que abrir a pagina ou se mudar setor)
        // Mas para evitar flickers, podemos carregar em paralelo

        const volumeDateRange = getVolumeDateRange(evolucaoVolumeRange);

        // Fetch Data (Core Charts) - Agentes carregados separadamente para performance
        const [
            performanceData,
            evolucaoData,
            setoresData,
            tmaKpisData,
            tmaEvolucaoData,
            rankingData,
            picoHoraData
        ] = await Promise.all([
            getEquipePerformance(dateRange.start, dateRange.end, setor !== 'todos' ? setor : null, excludedArray),
            getEquipeEvolucaoMensal(volumeDateRange.start, volumeDateRange.end, excludedArray),
            getSetoresComparativo(dateRange.start, dateRange.end),
            getTmaKPIs(dateRange.start, dateRange.end, setor, excludedArray),
            getTmaEvolucao(dateRange.start, dateRange.end, excludedArray),
            getRankingAvaliacao(dateRange.start, dateRange.end, setor, excludedArray),
            getPicoHoraEquipe(dateRange.start, dateRange.end, setor, excludedArray)
        ]);

        // Carregar agentes em background (sem await para não travar render)
        loadAgentsInBackground(dateRange.start, dateRange.end, setor !== 'todos' ? setor : null);

        const performance = performanceData.data || [];
        const evolucao = evolucaoData || { months: [], datasets: [] };
        const setoresCompara = setoresData.data || [];
        const tmaKpis = tmaKpisData.data || {};
        const tmaEvolucao = tmaEvolucaoData.data || [];
        const ranking = rankingData.data || [];
        const picoHora = picoHoraData.data || [];

        // Get unique setores for filter
        const setores = [...new Set(performance.map(p => p.setor))].filter(s => s && s !== 'Todos');

        // Render HTML
        content.innerHTML = `
            <style>
                .chart-header-controls {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 10px;
                }
                .volume-filter-select {
                    background-color: #1e3a5f; 
                    color: white; 
                    border: 1px solid #3b82f6; 
                    padding: 5px 10px; 
                    border-radius: 6px;
                    cursor: pointer;
                }
            </style>

            <div style="margin-bottom: 2rem;">
                <!-- Container Flex: Filtros (Esq) + TMA Card Compacto (Dir) -->
                <!-- Container Flex: Filtros (Esq) + TMA Card Compacto (Dir) -->
                <div style="display: flex; justify-content: space-between; align-items: start; flex-wrap: wrap; margin-bottom: 1.5rem; gap: 1rem;">
                    
                    <!-- Lado Esquerdo: Filtros -->
                    <div style="display: flex; flex-direction: column; gap: 10px;">
                        <!-- Filtros de Setor -->
                        <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
                            <button class="btn ${!selectedEquipeSetor ? 'btn-primary' : 'btn-secondary'}" 
                                    style="font-size: 9px; padding: 4px 10px; height: 24px;"
                                    onclick="filterEquipeSetor(null)">
                                Todos
                            </button>
                            ${setores.map(setor => `
                                <button class="btn ${selectedEquipeSetor === setor ? 'btn-primary' : 'btn-secondary'}" 
                                        style="font-size: 9px; padding: 4px 10px; height: 24px;"
                                        onclick="filterEquipeSetor('${setor}')">
                                    ${setor}
                                </button>
                            `).join('')}
                        </div>

                        <!-- Filtro de Agentes (Multi-Select Dropdown) -->
                        <div style="position: relative; display: inline-block;">
                            <button id="agentFilterBtn" class="btn btn-secondary" style="display: flex; align-items: center; gap: 4px; font-size: 9px; padding: 4px 8px;" onclick="toggleAgentDropdown()">
                                <i class="fas fa-users"></i> Filtrar Agentes <span style="font-size: 0.7em;">▼</span>
                            </button>
                            <div id="agentDropdown" style="
                                display: none; 
                                position: absolute; 
                                top: 100%; 
                                left: 0; 
                                background: #1e293b; 
                                border: 1px solid #3b82f6; 
                                border-radius: 6px; 
                                padding: 10px; 
                                z-index: 1000; 
                                min-width: 250px; 
                                max-height: 300px; 
                                overflow-y: auto;
                                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.5);
                            ">
                                <div style="margin-bottom: 8px; border-bottom: 1px solid #334155; padding-bottom: 5px;">
                                    <label style="display: flex; align-items: center; gap: 8px; color: #fff; cursor: pointer; font-weight: bold;">
                                        <input type="checkbox" id="selectAllAgents" checked onchange="toggleAllAgents(this)">
                                        Selecionar Todos
                                    </label>
                                </div>
                                <div id="agentListContainer">
                                    <!-- Populated by JS -->
                                    <div style="color: #94a3b8; padding: 5px;">Carregando...</div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Lado Direito: Card Ultra-Compacto TMA Médio -->
                    <div class="card-ultra" style="border: 1px solid #3b82f6; display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-clock" style="font-size: 14px; color: #3b82f6;"></i>
                        <div style="display: flex; flex-direction: column;">
                            <span style="font-size: 8px; color: #94a3b8; text-transform: uppercase; font-weight: 600;">TMA Médio</span>
                            <span style="font-size: 14px; font-weight: bold; color: #ffffff; line-height: 1.2;">
                                ${tmaKpis.tma_medio ? tmaFormatOnlyTime(tmaKpis.tma_medio) : '00:00'}
                            </span>
                        </div>
                    </div>
                </div>

                <!-- Novos Gráficos: Ranking Avaliação, Pico Hora e Comparativo Setores -->
                <div class="charts-ultra-compact" style="margin-bottom: 10px; grid-template-columns: repeat(3, 1fr);">
                    <!-- Ranking Avaliação -->
                    <div class="chart-card-ultra">
                        <div class="chart-header-ultra">
                            <i class="fas fa-star chart-icon-ultra" style="color: #fbbf24;"></i>
                            <h3 class="chart-title-ultra">Ranking Top 10</h3>
                        </div>
                        <div class="chart-container-ultra">
                            <canvas id="rankingChart"></canvas>
                        </div>
                    </div>
                     <!-- Pico de Atendimento -->
                    <div class="chart-card-ultra">
                        <div class="chart-header-ultra">
                            <i class="fas fa-chart-line chart-icon-ultra" style="color: #3b82f6;"></i>
                            <h3 class="chart-title-ultra">Pico Atendimentos</h3>
                        </div>
                        <div class="chart-container-ultra">
                            <canvas id="picoHoraEquipeChart"></canvas>
                        </div>
                    </div>
                    <!-- Comparativo Setores -->
                    <div class="chart-card-ultra">
                        <div class="chart-header-ultra">
                            <i class="fas fa-chart-bar chart-icon-ultra" style="color: #3b82f6;"></i>
                            <h3 class="chart-title-ultra">Comparativo Setores</h3>
                        </div>
                        <div class="chart-container-ultra">
                            <canvas id="setoresComparativoChart"></canvas>
                        </div>
                    </div>
                </div>

                <!-- Grids Gráficos -->
                 <div class="charts-grid" style="display: grid; grid-template-columns: 1fr; gap: 20px; margin-bottom: 24px;">
                    <!-- Gráfico TMA Evolução -->
                    <div class="chart-card-ultra">
                        <div class="chart-header-ultra">
                            <i class="fas fa-clock chart-icon-ultra" style="color: #10b981;"></i>
                            <h3 class="chart-title-ultra">Evolução TMA</h3>
                        </div>
                        <div class="chart-container-ultra">
                            <canvas id="tmaChart"></canvas>
                        </div>
                    </div>
                </div>

                <div class="charts-grid" style="display: grid; grid-template-columns: 1fr; gap: 20px; margin-bottom: 24px;">
                    <!-- Gráfico 1: Evolução Mensal -->
                    <div class="chart-card-ultra" style="grid-column: span 2;">
                        <div class="chart-header-ultra" style="justify-content: space-between;">
                            <div style="display: flex; align-items: center; gap: 6px;">
                                <i class="fas fa-chart-line chart-icon-ultra" style="color: #10b981;"></i>
                                <h3 class="chart-title-ultra">Evolução Volume Agente</h3>
                            </div>
                            <select id="volumeFilter" class="volume-filter-select" style="font-size: 9px; padding: 2px 6px;" onchange="updateVolumeChart(this.value)">
                                <option value="3M" ${evolucaoVolumeRange === '3M' ? 'selected' : ''}>Últimos 3M</option>
                                <option value="6M" ${evolucaoVolumeRange === '6M' ? 'selected' : ''}>Últimos 6M</option>
                                <option value="1Y" ${evolucaoVolumeRange === '1Y' ? 'selected' : ''}>Último Ano</option>
                            </select>
                        </div>
                        <div class="chart-container-ultra" style="height: 220px;"> <canvas id="equipeEvolucaoChart"></canvas>
                        </div>
                    </div>
                </div>

                <!-- Tabela Detalhada -->
                <div class="scroll-ultra">
                    <table class="table-ultra-compact">
                        <thead>
                            <tr>
                                <th>Agente</th>
                                <th>Setor</th>
                                <th>Chats</th>
                                <th>Lig.</th>
                                <th>Total</th>
                                <th>Média/Mês</th>
                                <th>TMA</th>
                                <th>Aval.</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${performance.length > 0 ? performance.map(agent => {
            const isMedia = agent.nome && agent.nome.includes('MÉDIA COLETIVA');
            const rowStyle = isMedia ? 'background-color: #1e3a5f; font-weight: bold; border-top: 2px solid #3b82f6;' : '';

            // Calculo simples de média mensal
            const daysDiff = (new Date(dateRange.end) - new Date(dateRange.start)) / (1000 * 60 * 60 * 24);
            const months = Math.max(1, daysDiff / 30);
            const mediaMensal = (agent.atendimentos / months).toFixed(1);

            return `
                                <tr style="${rowStyle}">
                                    <td><strong>${agent.nome}</strong></td>
                                    <td>${agent.setor}</td>
                                    <td style="color: #4ade80;">${agent.chats || 0}</td>
                                    <td style="color: #60a5fa;">${agent.ligacoes || 0}</td>
                                    <td style="font-weight: bold;">${agent.atendimentos}</td>
                                    <td style="color: #cbd5e1;">${mediaMensal} / mês</td>
                                    <td>${agent.tma || '-'}</td>
                                    <td>${agent.avaliacao ? agent.avaliacao.toFixed(1) + ' ⭐' : '-'}</td>
                                </tr>
                            `;
        }).join('') : '<tr><td colspan="8" style="text-align: center; color: var(--gray-400); padding: 2rem;">Nenhum dado disponível</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        `;

        // Renderizar Gráficos
        // Renderizar Gráficos
        renderEquipeEvolucaoChart(evolucao);
        renderSetoresComparativoChart(setoresCompara);
        renderTmaChart(tmaEvolucao);
        renderRankingChart(ranking);
        renderPicoHoraEquipeChart(picoHora);

        hideLoading();
    } catch (error) {
        console.error('Erro ao carregar página Equipe:', error);
        content.innerHTML = `<div class="error">
            <h3>Erro ao carregar dados</h3>
            <p>${error.message}</p>
        </div>`;
        hideLoading();
    }
}

// FORMATO: HH:MM
function tmaFormatOnlyTime(seconds) {
    if (!seconds && seconds !== 0) return '00:00';
    // Se vier string tipo "00:05:20", tentar parsear ou retornar substring
    if (typeof seconds === 'string') {
        const parts = seconds.split(':');
        if (parts.length >= 2) return `${parts[0]}:${parts[1]}`;
        return seconds;
    }
    // Se numero
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}`;
}

// Helper para formatar segundos em HH:MM:SS para o gráfico
function formatSecondsToTime(seconds) {
    if (!seconds || seconds === 0) return '00:00:00';

    const dias = Math.floor(seconds / 86400);
    const resto = seconds % 86400;
    const horas = Math.floor(resto / 3600);
    const resto2 = resto % 3600;
    const minutos = Math.floor(resto2 / 60);
    const secs = Math.floor(resto2 % 60);

    // Requisito: Apenas o card precisa ser HH:MM. O grafico provavelmente mantem full time para precisão?
    // "Formate o card tma médio para HH:MM"
    // Mantendo essa função full para Tooltips e Labels do grafico se necessário
    return `${horas.toString().padStart(2, '0')}:${minutos.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

function getVolumeDateRange(rangeCode) {
    const end = new Date();
    const start = new Date();

    switch (rangeCode) {
        case '6M':
            start.setMonth(start.getMonth() - 6);
            break;
        case '1Y':
            start.setFullYear(start.getFullYear() - 1);
            break;
        case '3M':
        default:
            start.setMonth(start.getMonth() - 3);
            break;
    }
    return {
        start: start.toISOString().split('T')[0],
        end: end.toISOString().split('T')[0]
    };
}

async function updateVolumeChart(range) {
    evolucaoVolumeRange = range;
    const rangeDates = getVolumeDateRange(range);

    // Mostra loading local se possivel ou global
    // Para simplificar, vamos recarregar apenas o grafico, mas precisamos dos dados
    try {
        const evolucaoData = await getEquipeEvolucaoMensal(rangeDates.start, rangeDates.end);

        if (evolucaoData) {
            renderEquipeEvolucaoChart(evolucaoData);
        }
    } catch (e) {
        console.error("Erro ao atualizar grafico volume", e);
    }
}


function renderTmaChart(data) {
    const ctx = document.getElementById('tmaChart');
    if (!ctx) return;

    if (tmaChart) {
        tmaChart.destroy();
    }

    // Registrar plugin datalabels se necessário
    if (typeof ChartDataLabels !== 'undefined') {
        Chart.register(ChartDataLabels);
    }

    tmaChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.date),
            datasets: [
                {
                    label: 'TMA',
                    data: data.map(d => d.tma),
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    borderWidth: 3,
                    tension: 0.4,
                    fill: true,
                    pointRadius: 4,
                    pointBackgroundColor: '#3b82f6',
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { color: '#ffffff', usePointStyle: true }
                },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            const label = context.dataset.label || '';
                            const value = context.parsed.y;
                            return `${label}: ${formatSecondsToTime(value)}`;
                        }
                    }
                },
                // REQUISITO: "insira rotulo de dados no grafico evolução tma/tme"
                datalabels: {
                    display: true,
                    color: '#fff',
                    align: 'top',
                    anchor: 'end',
                    font: { weight: 'bold', size: 10 },
                    formatter: (value) => formatSecondsToTime(value)
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255, 255, 255, 0.1)' },
                    ticks: {
                        color: '#ffffff',
                        callback: function (value) { return formatSecondsToTime(value); }
                    }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#ffffff' }
                }
            }
        }
    });
}

function renderEquipeEvolucaoChart(data) {
    const ctx = document.getElementById('equipeEvolucaoChart');
    if (!ctx) return; // Proteção caso mude de aba rapido

    if (equipeEvolucaoChart) equipeEvolucaoChart.destroy();

    if (equipeEvolucaoChart) equipeEvolucaoChart.destroy();

    // Registrar plugin datalabels se necessário
    if (typeof ChartDataLabels !== 'undefined') {
        Chart.register(ChartDataLabels);
    }

    // Use datasets directly from backend (Volume Entregue vs Capacidade)
    // Backend assigns colors and styles.

    // Fallback Styling if backend didn't provide specific properties
    const enrichedDatasets = data.datasets.map(ds => ({
        borderWidth: 2,
        tension: 0.3,
        pointRadius: 4,
        pointHoverRadius: 6,
        ...ds // Override defaults with backend config
    }));

    equipeEvolucaoChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.months,
            datasets: enrichedDatasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#e2e8f0', usePointStyle: true, padding: 15, boxWidth: 8, font: { size: 11 } },
                    maxHeight: 60
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                },
                datalabels: {
                    display: 'auto',
                    color: '#ffffff',
                    font: { weight: 'bold', size: 10 },
                    align: 'top',
                    anchor: 'end',
                    backgroundColor: 'rgba(0,0,0,0.5)',
                    borderRadius: 4,
                    padding: 4
                }
            },
            scales: {
                y: {
                    grid: { color: '#334155' },
                    ticks: { color: '#94a3b8' },
                    beginAtZero: true
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8' }
                }
            }
        }
    });
}

function renderSetoresComparativoChart(data) {
    const ctx = document.getElementById('setoresComparativoChart');
    if (!ctx) return;

    if (setoresComparativoChart) setoresComparativoChart.destroy();

    // Registrar plugin datalabels se necessário
    if (typeof ChartDataLabels !== 'undefined') {
        Chart.register(ChartDataLabels);
    }

    setoresComparativoChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.setor),
            datasets: [{
                label: 'Volume de Atendimentos',
                data: data.map(d => d.volume),
                backgroundColor: '#3b82f6',
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y', // Barra horizontal
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                datalabels: {
                    display: true,
                    color: '#ffffff',
                    font: { weight: 'bold', size: 11 },
                    anchor: 'end',
                    align: 'end',
                    offset: 4
                }
            },
            scales: {
                x: { grid: { color: '#334155' }, ticks: { color: '#94a3b8' } },
                y: { grid: { display: false }, ticks: { color: '#e2e8f0' } }
            }
        }
    });
}

function loadAgentsInBackground(start, end, setor) {
    // Desabilitar botão enquanto carrega
    const btn = document.getElementById('agentFilterBtn');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '👥 Carregando Agentes...';
    }

    getActiveAgents(start, end, setor)
        .then(data => {
            if (data && data.agents) {
                activeAgents = data.agents;
                renderAgentFilter();
            }
        })
        .catch(err => console.error("Erro carregando agentes background:", err))
        .finally(() => {
            if (btn) {
                btn.disabled = false;
                btn.innerHTML = '👥 Filtrar Agentes <span style="font-size: 0.8em;">▼</span>';
            }
        });
}

// --- Funções do Filtro de Agentes ---

function toggleAgentDropdown() {
    const dropdown = document.getElementById('agentDropdown');
    const isVisible = dropdown.style.display === 'block';
    dropdown.style.display = isVisible ? 'none' : 'block';

    // Fechar ao clicar fora (adicionar listener global seria melhor, mas simplificando)
    if (!isVisible) {
        document.addEventListener('click', closeAgentDropdownOnClickOutside);
    } else {
        document.removeEventListener('click', closeAgentDropdownOnClickOutside);
    }
}

function closeAgentDropdownOnClickOutside(event) {
    const dropdown = document.getElementById('agentDropdown');
    const btn = document.getElementById('agentFilterBtn');
    if (dropdown && btn && !dropdown.contains(event.target) && !btn.contains(event.target)) {
        dropdown.style.display = 'none';
        document.removeEventListener('click', closeAgentDropdownOnClickOutside);
    }
}

function renderAgentFilter() {
    const container = document.getElementById('agentListContainer');
    if (!container) return;

    if (activeAgents.length === 0) {
        container.innerHTML = '<div style="color: #94a3b8; padding: 5px;">Nenhum agente encontrado</div>';
        return;
    }

    container.innerHTML = activeAgents.map(agent => {
        const isChecked = !excludedAgents.has(agent);
        return `
            <div style="padding: 4px 0;">
                <label style="display: flex; align-items: center; gap: 8px; color: #cbd5e1; cursor: pointer; font-size: 0.9em;">
                    <input type="checkbox" 
                           ${isChecked ? 'checked' : ''} 
                           onchange="toggleAgentExclusion('${agent}')">
                    ${agent}
                </label>
            </div>
        `;
    }).join('');

    // Atualizar estado do "Select All"
    const selectAllCheckbox = document.getElementById('selectAllAgents');
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = excludedAgents.size === 0;
        selectAllCheckbox.indeterminate = excludedAgents.size > 0 && excludedAgents.size < activeAgents.length;
    }
}

function toggleAgentExclusion(agentName) {
    if (excludedAgents.has(agentName)) {
        excludedAgents.delete(agentName);
    } else {
        excludedAgents.add(agentName);
    }
    renderEquipe(window.currentDateRange);
    renderAgentFilter();
}

function toggleAllAgents(source) {
    if (source.checked) {
        excludedAgents.clear();
    } else {
        // Excluir todos
        activeAgents.forEach(agent => excludedAgents.add(agent));
    }
    renderEquipe(window.currentDateRange);
    renderAgentFilter();
}


// --- Funções de Renderização dos Novos Gráficos ---

function renderRankingChart(data) {
    const ctx = document.getElementById('rankingChart');
    if (!ctx) return;

    if (rankingChart) rankingChart.destroy();

    // Registrar plugin datalabels
    if (typeof ChartDataLabels !== 'undefined') {
        Chart.register(ChartDataLabels);
    }

    rankingChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.nome),
            datasets: [{
                label: 'Nota Média',
                data: data.map(d => d.nota),
                backgroundColor: data.map(d => d.nota >= 4.5 ? '#22c55e' : (d.nota >= 3 ? '#eab308' : '#ef4444')),
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            const d = data[context.dataIndex];
                            return `Nota: ${d.nota} (${d.qtd} avaliações)`;
                        }
                    }
                },
                datalabels: {
                    display: true,
                    color: '#fff',
                    align: 'end',
                    anchor: 'end',
                    font: { weight: 'bold' },
                    formatter: (value) => value.toFixed(2)
                }
            },
            scales: {
                x: {
                    max: 5,
                    grid: { color: '#334155' },
                    ticks: { color: '#94a3b8' }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: '#e2e8f0', font: { size: 11 } }
                }
            }
        }
    });
}

function renderPicoHoraEquipeChart(data) {
    const ctx = document.getElementById('picoHoraEquipeChart');
    if (!ctx) return;

    if (picoHoraEquipeChart) picoHoraEquipeChart.destroy();

    if (typeof ChartDataLabels !== 'undefined') {
        Chart.register(ChartDataLabels);
    }

    picoHoraEquipeChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => `${d.hora}h`),
            datasets: [{
                label: 'Atendimentos',
                data: data.map(d => d.quantidade),
                backgroundColor: '#8b5cf6',
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                datalabels: {
                    display: 'auto',
                    color: '#fff',
                    anchor: 'end',
                    align: 'top',
                    font: { size: 10 }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: '#334155' },
                    ticks: { color: '#94a3b8' }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { size: 10 } }
                }
            }
        }
    });
}

function filterEquipeSetor(setor) {
    selectedEquipeSetor = setor;
    // Recarrega tudo mantendo datas
    renderEquipe(window.currentDateRange);
}
