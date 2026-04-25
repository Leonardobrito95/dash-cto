// Função para exportar Não Atendidas para Excel
async function exportarNaoAtendidas() {
    try {
        const dateRange = window.currentDateRange || {
            start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString(),
            end: new Date().toISOString()
        };
        const setor = window.currentSetor || 'todos';

        // Construir URL com parâmetros
        const params = new URLSearchParams({
            start: dateRange.start,
            end: dateRange.end
        });

        if (setor && setor !== 'todos') {
            params.append('setor', setor);
        }

        const url = `/api/exportar/nao-atendidas?${params.toString()}`;

        // Criar link temporário e clicar para download
        const link = document.createElement('a');
        link.href = url;
        link.download = `nao_atendidas_${dateRange.start.split('T')[0]}_${dateRange.end.split('T')[0]}.xlsx`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        showNotification('Exportação iniciada! O arquivo será baixado em breve.', 'success');
    } catch (error) {
        console.error('Erro ao exportar:', error);
        showNotification('Erro ao exportar arquivo Excel', 'error');
    }
}
