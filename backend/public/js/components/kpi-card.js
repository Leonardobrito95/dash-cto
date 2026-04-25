// KPI Card Component

function createKPICard(title, value, color, icon) {
    return `
        <div class="kpi-card ${color}">
            <div class="kpi-card-header">
                <span class="kpi-icon">${icon}</span>
                <span class="kpi-title">${title}</span>
            </div>
            <div class="kpi-value">${value}</div>
        </div>
    `;
}

function renderKPIGrid(kpis) {
    return `
        <div class="kpi-grid">
            ${kpis.map(kpi => createKPICard(kpi.title, kpi.value, kpi.color, kpi.icon)).join('')}
        </div>
    `;
}
