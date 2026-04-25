// Main App Logic

// Global state
window.currentDateRange = {
    start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
    end: new Date().toISOString().split('T')[0]
};

window.currentSetor = 'centro_solucao';
let currentPage = 'ligacoes';

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initializeDateInputs();
    initializeSetorFilter();
    initializeTabs();
    initializeRouting();
    checkLogo();
});

// Check if logo exists and show it
function checkLogo() {
    const logo = document.getElementById('headerLogo');
    if (logo) {
        const img = new Image();
        img.onload = function () {
            logo.style.display = 'block';
        };
        img.onerror = function () {
            logo.style.display = 'none';
        };
        img.src = '/logo.png';
    }
}

// ── Alerta de validação de datas ──────────────────────────────────────────────
// Reutiliza showApiAlert (definida em api.js, carregada antes)

function showDateAlert(message, type = 'warning') {
    if (typeof window.showApiAlert === 'function') {
        window.showApiAlert(message, type, 6000);
    } else {
        // Fallback se api.js ainda não carregou
        alert(message);
    }
}

// ── Controle de loading com botões desabilitados ──────────────────────────────

function initializeDateInputs() {
    const startInput = document.getElementById('startDate');
    const endInput   = document.getElementById('endDate');

    startInput.value = window.currentDateRange.start;
    endInput.value   = window.currentDateRange.end;

    // Limite máximo de dias (deve coincidir com o backend: 120 dias)
    const MAX_DAYS = 120;

    const validateAndLoad = () => {
        const s       = new Date(startInput.value);
        const e       = new Date(endInput.value);
        const diffMs  = e - s;
        const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24));

        if (isNaN(s) || isNaN(e)) {
            showDateAlert('Data inválida. Use o formato correto.', 'warning');
            return;
        }

        if (s > e) {
            showDateAlert('A data inicial não pode ser posterior à data final.', 'warning');
            startInput.value = window.currentDateRange.start;
            endInput.value   = window.currentDateRange.end;
            return;
        }

        if (diffDays > MAX_DAYS) {
            showDateAlert(
                `O intervalo máximo é de ${MAX_DAYS} dias (4 meses). ` +
                `Período selecionado: ${diffDays} dias. Os campos foram revertidos.`,
                'warning'
            );
            startInput.value = window.currentDateRange.start;
            endInput.value   = window.currentDateRange.end;
            return;
        }

        window.currentDateRange.start = startInput.value;
        window.currentDateRange.end   = endInput.value;
        loadCurrentPage();
    };

    // Event Listeners
    startInput.addEventListener('change', validateAndLoad);
    endInput.addEventListener('change', validateAndLoad);

    // Exportar Excel
    const btnExport = document.getElementById('btnExportar');
    if (btnExport) {
        btnExport.addEventListener('click', () => {
            const { start, end } = window.currentDateRange;
            if (window.exportarExcel) {
                window.exportarExcel(start, end);
            } else {
                console.error("Função exportarExcel não encontrada");
            }
        });
    }
}

function initializeSetorFilter() {
    const setorFilter = document.getElementById('setorFilter');
    if (setorFilter) {
        setorFilter.value = window.currentSetor;
        setorFilter.addEventListener('change', (e) => {
            window.currentSetor = e.target.value;
            loadCurrentPage();
        });
    }
}

function initializeTabs() {
    // Bootstrap navbar usa [data-page] nas .nav-link
    const tabs = document.querySelectorAll('[data-page]');

    tabs.forEach(tab => {
        tab.addEventListener('click', (e) => {
            e.preventDefault();
            const page = tab.dataset.page;
            if (page) {
                navigateTo(page);
            }
        });
    });
}

function initializeRouting() {
    // Get initial page from URL hash or default to 'ligacoes'
    const hash = window.location.hash.substring(1);
    if (hash) {
        currentPage = hash;
    }
    loadCurrentPage();

    // Listen for hash changes
    window.addEventListener('hashchange', () => {
        const newPage = window.location.hash.substring(1) || 'ligacoes';
        if (newPage !== currentPage) {
            currentPage = newPage;
            loadCurrentPage();
        }
    });
}

function navigateTo(page) {
    window.location.hash = page;
    currentPage = page;
    loadCurrentPage();

    // Atualizar aba ativa (Bootstrap nav-links)
    document.querySelectorAll('[data-page]').forEach(tab => {
        tab.classList.remove('active');
        if (tab.dataset.page === currentPage) {
            tab.classList.add('active');
        }
    });
}

function loadCurrentPage() {
    switch (currentPage) {
        case 'ligacoes':
            renderLigacoes(window.currentDateRange);
            break;

        case 'equipe':
            renderEquipe(window.currentDateRange);
            break;
    }
}

function handleExportExcel() {
    const { start, end } = window.currentDateRange;
    const setor = window.currentSetor || 'todos';

    let exportUrl = '';

    switch (currentPage) {
        case 'tma-tme':
            // Tab removed
            break;
        case 'ligacoes':
        case 'equipe':
        default:
            // Construir URL com parâmetros
            const params = new URLSearchParams({
                start: start,
                end: end
            });
            exportUrl = `/api/exportar/excel?${params.toString()}`;
            break;
    }

    if (exportUrl) {
        // Usar window.location.href para download direto ou abrir em nova aba
        window.open(exportUrl, '_self');
    }
}

document.getElementById('btnExportar').addEventListener('click', handleExportExcel);

// Seletores de controles que devem ser desabilitados durante o carregamento
const _LOADING_CONTROLS = '#startDate, #endDate, #setorFilter, #btnExportar, [data-page]';

window.showLoading = function () {
    const el      = document.getElementById('loading');
    const content = document.getElementById('content');
    if (el) el.classList.remove('hidden');
    if (content) content.style.opacity = '0.4';

    // Desabilitar controles para evitar disparos duplos durante fetch
    document.querySelectorAll(_LOADING_CONTROLS).forEach(ctrl => {
        ctrl.disabled = true;
        ctrl.setAttribute('aria-busy', 'true');
    });
}

window.hideLoading = function () {
    const el      = document.getElementById('loading');
    const content = document.getElementById('content');
    if (el) el.classList.add('hidden');
    if (content) content.style.opacity = '1';

    // Reabilitar controles
    document.querySelectorAll(_LOADING_CONTROLS).forEach(ctrl => {
        ctrl.disabled = false;
        ctrl.removeAttribute('aria-busy');
    });
}

// Render KPIs Compact - New horizontal layout
window.renderKPIsCompact = function (kpis) {
    return `
        <div class="kpis-row">
            ${kpis.map(kpi => `
                <div class="kpi-card-compact ${kpi.color}">
                    <i class="fas ${kpi.icon} kpi-icon-compact ${kpi.color}"></i>
                    <div class="kpi-content-compact">
                        <div class="kpi-label-compact">${kpi.title}</div>
                        <div class="kpi-value-compact">${kpi.value}</div>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// Render KPI Grid - Legacy (mantido para compatibilidade)
window.renderKPIGrid = function (kpis) {
    return `
        <div class="kpi-grid">
            ${kpis.map(kpi => `
                <div class="kpi-card ${kpi.color}">
                    <div class="kpi-card-header">
                        <span class="kpi-icon">${kpi.icon}</span>
                        <span class="kpi-title">${kpi.title}</span>
                    </div>
                    <div class="kpi-value">${kpi.value}</div>
                </div>
            `).join('')}
        </div>
    `;
}

// Render KPIs Bootstrap — novo layout integrado
window.renderKPIsUltra = function (kpis) {
    return `
        <div class="row g-2 mb-3">
            ${kpis.map(kpi => `
                <div class="col">
                    <div class="kpi-bs-card ${kpi.color}">
                        <div class="kpi-icon-wrap">
                            <i class="fas ${kpi.icon}"></i>
                        </div>
                        <div>
                            <div class="kpi-label">${kpi.title}</div>
                            <div class="kpi-value">${kpi.value}</div>
                        </div>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}
