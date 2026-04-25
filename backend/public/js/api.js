
// API Module - Handles all HTTP requests to the backend

// window.BASE_URL é injetado pelo index.html (auto-detecção de subpath).
// Standalone (porta 8005): BASE_URL = '' → API_BASE = '/api'
// Via Hub (/callcenter/):  BASE_URL = '/callcenter' → API_BASE = '/callcenter/api'
const API_BASE = (window.BASE_URL || '') + '/api';

// ── Tratamento de erros da API ────────────────────────────────────────────────

/**
 * Exibe um alerta Bootstrap no topo da página.
 * @param {string} message  Texto do alerta
 * @param {'danger'|'warning'|'info'} type  Tipo Bootstrap
 * @param {number} autoHide  Milissegundos para fechar automaticamente (0 = não fecha)
 */
function showApiAlert(message, type = 'danger', autoHide = 6000) {
    // Reutiliza container existente ou cria um
    let container = document.getElementById('api-alert-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'api-alert-container';
        container.style.cssText = 'position:fixed;top:70px;right:16px;z-index:9999;min-width:320px;max-width:480px;';
        document.body.appendChild(container);
    }

    const id = `alert-${Date.now()}`;
    const icons = { danger: 'fa-circle-exclamation', warning: 'fa-triangle-exclamation', info: 'fa-circle-info' };
    const icon  = icons[type] || icons.danger;

    const alertEl = document.createElement('div');
    alertEl.id = id;
    alertEl.className = `alert alert-${type} alert-dismissible fade show shadow-sm mb-2`;
    alertEl.setAttribute('role', 'alert');
    alertEl.innerHTML = `
        <i class="fas ${icon} me-2"></i>${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Fechar"></button>
    `;
    container.appendChild(alertEl);

    if (autoHide > 0) {
        setTimeout(() => {
            alertEl.classList.remove('show');
            setTimeout(() => alertEl.remove(), 300);
        }, autoHide);
    }
}

window.showApiAlert = showApiAlert;

/**
 * Interpreta o status HTTP e retorna mensagem amigável em português.
 */
function friendlyError(status, detail) {
    if (status === 400) return `Parâmetros inválidos: ${detail || 'verifique as datas e filtros.'}`;
    if (status === 422) return `Validação falhou: ${detail || 'formato de data incorreto.'}`;
    if (status === 429) return 'Muitas requisições. Aguarde alguns segundos e tente novamente.';
    if (status >= 500) return 'Erro interno no servidor. Tente novamente ou contate o suporte.';
    return `Erro inesperado (${status}). Tente novamente.`;
}

// ── fetchAPI central ──────────────────────────────────────────────────────────

/**
 * Wrapper de fetch com:
 *  - Tratamento de 429 com retry automático após Retry-After (máx 1 retry)
 *  - Mensagens de erro amigáveis em português
 *  - Propagação limpa de HTTPException do FastAPI
 */
async function fetchAPI(endpoint, options = {}, _retryCount = 0) {
    let response;
    try {
        response = await fetch(`${API_BASE}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        });
    } catch (networkError) {
        // Sem conexão ou servidor offline
        showApiAlert('Não foi possível conectar ao servidor. Verifique sua conexão.', 'danger');
        throw networkError;
    }

    if (response.ok) {
        return await response.json();
    }

    // Tentativa de extrair detalhe do FastAPI (campo "detail")
    let detail = '';
    try {
        const body = await response.clone().json();
        detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
    } catch (_) { /* body não é JSON */ }

    // Rate limit: aguarda Retry-After e tenta 1x
    if (response.status === 429 && _retryCount === 0) {
        const retryAfter = parseInt(response.headers.get('Retry-After') || '5', 10);
        showApiAlert(`Rate limit atingido. Tentando novamente em ${retryAfter}s…`, 'warning', retryAfter * 1000 + 1000);
        await new Promise(r => setTimeout(r, retryAfter * 1000));
        return fetchAPI(endpoint, options, 1);
    }

    const msg = friendlyError(response.status, detail);
    showApiAlert(msg, response.status >= 500 ? 'danger' : 'warning');

    const err = new Error(msg);
    err.status = response.status;
    throw err;
}

// Global API Helpers
window.fetchAPI = fetchAPI;

// ── URL builder ───────────────────────────────────────────────────────────────

function buildURL(endpoint, start, end, setor = null, excludedAgents = []) {
    let url = `${endpoint}?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    if (setor && setor !== 'todos') {
        url += `&setor=${encodeURIComponent(setor)}`;
    }
    if (excludedAgents && excludedAgents.length > 0) {
        excludedAgents.forEach(agent => {
            url += `&excluded_agents=${encodeURIComponent(agent)}`;
        });
    }
    return url;
}

// ── Endpoints ─────────────────────────────────────────────────────────────────

// Equipe
window.getEquipePerformance = (start, end, setor, excludedAgents = []) =>
    fetchAPI(buildURL('/equipe/performance', start, end, setor, excludedAgents));

window.getEquipeEvolucaoMensal = (start, end, excludedAgents = []) => {
    let url = `/equipe/evolucao-mensal?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    excludedAgents.forEach(a => { url += `&excluded_agents=${encodeURIComponent(a)}`; });
    return fetchAPI(url);
};

window.getSetoresComparativo = (start, end) =>
    fetchAPI(`/setores/comparativo?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`);

window.getActiveAgents       = (start, end, setor) => fetchAPI(buildURL('/equipe/agentes', start, end, setor));
window.getRankingAvaliacao   = (start, end, setor, excludedAgents = []) => fetchAPI(buildURL('/equipe/ranking-avaliacao', start, end, setor, excludedAgents));
window.getPicoHoraEquipe     = (start, end, setor, excludedAgents = []) => fetchAPI(buildURL('/equipe/pico-hora', start, end, setor, excludedAgents));

// Ligações
window.getListasChamadas     = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/nao-atendidas-recuperadas', start, end, setor));
window.getLigacoesKPIs       = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/kpis', start, end, setor));
window.getLigacoesPorSetor   = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/por-setor', start, end, setor));
window.getAtivoReceptivo     = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/ativo-receptivo', start, end, setor));
window.getLigacoesEvolucao   = (start, end)               => fetchAPI(`/ligacoes/evolucao?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`);
window.getMotivosContagem    = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/motivos-contagem', start, end, setor));
window.getPicoHora           = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/pico-hora', start, end, setor));
window.getFCR                = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/fcr', start, end, setor));
window.getTotalConsolidado   = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/total-consolidado', start, end, setor));
window.getHeatmapNA          = (start, end, setor = null) => fetchAPI(buildURL('/ligacoes/heatmap-na', start, end, setor));

window.getLigacoesRecorrentes = (start, end, setor = null, minTentativas = 3) => {
    let url = buildURL('/ligacoes/recorrentes', start, end, setor);
    url += `&min_tentativas=${minTentativas}`;
    return fetchAPI(url);
};

window.getHistoricoNumero = (numero, start, end, setor = null) => {
    let url = `/ligacoes/detalhes/${encodeURIComponent(numero)}?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    if (setor && setor !== 'todos') url += `&setor=${encodeURIComponent(setor)}`;
    return fetchAPI(url);
};

// TMA
window.getTmaKPIs = (start, end, setor = null, excludedAgents = []) =>
    fetchAPI(buildURL('/tma/kpis', start, end, setor, excludedAgents));

window.getTmaEvolucao = (start, end, excludedAgents = []) => {
    let url = `/tma/evolucao?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    excludedAgents.forEach(a => { url += `&excluded_agents=${encodeURIComponent(a)}`; });
    return fetchAPI(url);
};

// Exportar Excel
window.exportarExcel = function (start, end) {
    window.location.href = `${API_BASE}/exportar/excel?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
};
