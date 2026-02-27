// API Base URL
const API_URL = 'http://localhost:8000/api';

// State
let bolsistas = [];
let projetos = [];
let alocacoes = [];
let planoCarreira = [];
let regras = [];
let selectedBolsista = null;

// Utils
function formatCurrency(value) {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value || 0);
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString('pt-BR');
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast ' + type + ' show';
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// Navigation
function showPage(pageId, evt) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    
    document.getElementById('page-' + pageId).classList.add('active');
    if (evt && evt.target) {
        evt.target.closest('.nav-item').classList.add('active');
    }
    
    // Load data for page
    switch(pageId) {
        case 'dashboard': loadDashboard(); break;
        case 'bolsistas': loadBolsistas(); break;
        case 'carreira': loadCarreira(); break;
        case 'regras': loadRegras(); break;
        case 'projetos': loadProjetos(); break;
        case 'alocacoes': loadAlocacoes(); break;
        case 'simulador': loadSimulatorData(); break;
        case 'pagamentos': loadPagamentos(); break;
    }
}

// Modal
function openModal(type) {
    document.getElementById('modal-' + type).classList.add('active');
    
    if (type === 'alocacao') {
        populateAlocacaoSelects();
    }
}

function closeModal(type) {
    document.getElementById('modal-' + type).classList.remove('active');
}

// Dashboard
async function loadDashboard() {
    try {
        const res = await fetch(API_URL + '/dashboard');
        const data = await res.json();
        
        document.getElementById('stat-bolsistas').textContent = data.total_bolsistas_ativos;
        document.getElementById('stat-projetos').textContent = data.total_projetos_ativos;
        document.getElementById('stat-orcamento').textContent = formatCurrency(data.orcamento_total);
        document.getElementById('stat-alocado').textContent = formatCurrency(data.valor_total_alocado);
        
        const tbody = document.getElementById('proximos-reajustes');
        if (data.proximos_reajustes.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:#999;">Nenhum reajuste próximo</td></tr>';
        } else {
            tbody.innerHTML = data.proximos_reajustes.map(r => `
                <tr>
                    <td>${r.modalidade}</td>
                    <td>${r.percentual}%</td>
                    <td>${r.vigencia ? formatDate(r.vigencia) : '-'}</td>
                </tr>
            `).join('');
        }
    } catch (e) {
        console.error('Erro ao carregar dashboard:', e);
    }
}

// Bolsistas
async function loadBolsistas() {
    try {
        const res = await fetch(API_URL + '/bolsistas?status=Ativo');
        bolsistas = await res.json();
        renderBolsistas(bolsistas);
    } catch (e) {
        console.error('Erro ao carregar bolsistas:', e);
    }
}

function renderBolsistas(data) {
    const tbody = document.getElementById('bolsistas-table');
    tbody.innerHTML = data.slice(0, 50).map(b => `
        <tr>
            <td>${b.id}</td>
            <td>${b.nome}</td>
            <td>${b.modalidade || '-'}</td>
            <td>${b.carreira || '-'}</td>
            <td>${b.carga_horaria_mensal}h</td>
            <td>${formatCurrency(b.valor_hora)}</td>
            <td>${formatCurrency(b.valor_bolsa_mensal)}</td>
            <td><span class="status-badge status-${b.status.toLowerCase()}">${b.status}</span></td>
            <td>
                <button class="action-btn" onclick="editBolsista('${b.id}')" title="Editar"><i class="fas fa-edit"></i></button>
                <button class="action-btn" onclick="deleteBolsista('${b.id}')" title="Excluir"><i class="fas fa-trash"></i></button>
            </td>
        </tr>
    `).join('');
}

function filterTable(type) {
    const search = document.getElementById('search-' + type).value.toLowerCase();
    
    if (type === 'bolsistas') {
        const filtered = bolsistas.filter(b => 
            b.nome.toLowerCase().includes(search) || 
            b.id.toLowerCase().includes(search)
        );
        renderBolsistas(filtered);
    } else if (type === 'projetos') {
        const filtered = projetos.filter(p => 
            p.nome.toLowerCase().includes(search) || 
            p.id.toLowerCase().includes(search)
        );
        renderProjetos(filtered);
    }
}

async function saveBolsista() {
    const data = {
        id: document.getElementById('bolsista-id').value,
        nome: document.getElementById('bolsista-nome').value,
        cpf: document.getElementById('bolsista-cpf').value,
        modalidade: document.getElementById('bolsista-modalidade').value,
        carga_horaria_mensal: parseFloat(document.getElementById('bolsista-carga').value) || 0,
        carreira: document.getElementById('bolsista-carreira').value,
        funcao: document.getElementById('bolsista-funcao').value,
        nivel: parseInt(document.getElementById('bolsista-nivel').value) || 1,
        status: document.getElementById('bolsista-status').value,
        data_inicio_vinculo: document.getElementById('bolsista-inicio').value || null,
        data_fim_vinculo: document.getElementById('bolsista-fim').value || null
    };
    
    try {
        const res = await fetch(API_URL + '/bolsistas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            showToast('Bolsista cadastrado com sucesso!');
            closeModal('bolsista');
            loadBolsistas();
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao salvar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

function editBolsista(id) {
    const b = bolsistas.find(x => x.id === id);
    if (!b) return;
    
    document.getElementById('modal-bolsista-title').textContent = 'Editar Bolsista';
    document.getElementById('bolsista-id').value = b.id;
    document.getElementById('bolsista-id').disabled = true;
    document.getElementById('bolsista-nome').value = b.nome;
    document.getElementById('bolsista-cpf').value = b.cpf;
    document.getElementById('bolsista-modalidade').value = b.modalidade;
    document.getElementById('bolsista-carga').value = b.carga_horaria_mensal;
    document.getElementById('bolsista-carreira').value = b.carreira;
    document.getElementById('bolsista-funcao').value = b.funcao;
    document.getElementById('bolsista-nivel').value = b.nivel;
    document.getElementById('bolsista-status').value = b.status;
    
    openModal('bolsista');
}

async function deleteBolsista(id) {
    if (!confirm('Tem certeza que deseja excluir este bolsista?')) return;
    
    try {
        const res = await fetch(API_URL + '/bolsistas/' + id, { method: 'DELETE' });
        if (res.ok) {
            showToast('Bolsista excluído');
            loadBolsistas();
        }
    } catch (e) {
        showToast('Erro ao excluir', 'error');
    }
}

// Plano de Carreira
async function loadCarreira() {
    try {
        const res = await fetch(API_URL + '/plano-carreira');
        planoCarreira = await res.json();
        
        const tbody = document.getElementById('carreira-table');
        tbody.innerHTML = planoCarreira.map(p => `
            <tr>
                <td>${p.carreira}</td>
                <td>${p.funcao}</td>
                <td>${p.nivel}</td>
                <td>${formatCurrency(p.custo_hora_base)}</td>
                <td>${formatCurrency(p.valor_maximo_160h)}</td>
                <td>
                    <button class="action-btn" onclick="editCarreira(${p.id})" title="Editar"><i class="fas fa-edit"></i></button>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('Erro ao carregar plano de carreira:', e);
    }
}

async function saveCarreira() {
    const data = {
        carreira: document.getElementById('carreira-nome').value,
        funcao: document.getElementById('carreira-funcao').value,
        nivel: parseInt(document.getElementById('carreira-nivel').value),
        custo_hora_base: parseFloat(document.getElementById('carreira-custo').value)
    };
    
    try {
        const res = await fetch(API_URL + '/plano-carreira', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            showToast('Plano de carreira cadastrado!');
            closeModal('carreira');
            loadCarreira();
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao salvar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

// Regras Normativas
async function loadRegras() {
    try {
        const res = await fetch(API_URL + '/regras-normativas');
        regras = await res.json();
        
        const tbody = document.getElementById('regras-table');
        tbody.innerHTML = regras.map(r => `
            <tr>
                <td>${r.modalidade}</td>
                <td>${r.percentual_reajuste_anual}%</td>
                <td>${r.vigencia_reajuste ? formatDate(r.vigencia_reajuste) : '-'}</td>
                <td>${r.reajuste_proporcional ? 'Sim' : 'Não'}</td>
                <td>
                    <button class="action-btn" onclick="editRegra(${r.id})" title="Editar"><i class="fas fa-edit"></i></button>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('Erro ao carregar regras:', e);
    }
}

async function saveRegra() {
    const data = {
        modalidade: document.getElementById('regra-modalidade').value,
        percentual_reajuste_anual: parseFloat(document.getElementById('regra-percentual').value) || 0,
        vigencia_reajuste: document.getElementById('regra-vigencia').value || null,
        reajuste_proporcional: document.getElementById('regra-proporcional').checked
    };
    
    try {
        const res = await fetch(API_URL + '/regras-normativas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            showToast('Regra cadastrada!');
            closeModal('regra');
            loadRegras();
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao salvar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

// Projetos
async function loadProjetos() {
    try {
        const res = await fetch(API_URL + '/projetos');
        projetos = await res.json();
        renderProjetos(projetos);
    } catch (e) {
        console.error('Erro ao carregar projetos:', e);
    }
}

function renderProjetos(data) {
    const tbody = document.getElementById('projetos-table');
    tbody.innerHTML = data.map(p => `
        <tr>
            <td>${p.id}</td>
            <td>${p.nome}</td>
            <td>${p.fonte_recurso || '-'}</td>
            <td>${p.data_inicio ? formatDate(p.data_inicio) : '-'}</td>
            <td>${p.data_fim ? formatDate(p.data_fim) : '-'}</td>
            <td>${formatCurrency(p.orcamento_total)}</td>
            <td>${formatCurrency(p.saldo_disponivel)}</td>
            <td><span class="status-badge status-${p.status.toLowerCase()}">${p.status}</span></td>
            <td>
                <button class="action-btn" onclick="editProjeto('${p.id}')" title="Editar"><i class="fas fa-edit"></i></button>
                <button class="action-btn" onclick="deleteProjeto('${p.id}')" title="Excluir"><i class="fas fa-trash"></i></button>
            </td>
        </tr>
    `).join('');
}

async function saveProjeto() {
    const data = {
        id: document.getElementById('projeto-id').value,
        nome: document.getElementById('projeto-nome').value,
        fonte_recurso: document.getElementById('projeto-fonte').value,
        centro_custo: document.getElementById('projeto-centro').value,
        data_inicio: document.getElementById('projeto-inicio').value || null,
        data_fim: document.getElementById('projeto-fim').value || null,
        orcamento_total: parseFloat(document.getElementById('projeto-orcamento').value) || 0,
        saldo_disponivel: parseFloat(document.getElementById('projeto-saldo').value) || 0,
        status: document.getElementById('projeto-status').value
    };
    
    try {
        const res = await fetch(API_URL + '/projetos', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            showToast('Projeto cadastrado!');
            closeModal('projeto');
            loadProjetos();
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao salvar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

// Alocações
async function loadAlocacoes() {
    try {
        const res = await fetch(API_URL + '/alocacoes');
        alocacoes = await res.json();
        
        const tbody = document.getElementById('alocacoes-table');
        tbody.innerHTML = alocacoes.slice(0, 100).map(a => `
            <tr>
                <td>${a.id}</td>
                <td>${a.bolsista_nome || a.bolsista_id}</td>
                <td>${a.projeto_nome || a.projeto_id}</td>
                <td>${a.carga_horaria_mensal}h</td>
                <td>${formatCurrency(a.valor_alocacao)}</td>
                <td>${a.data_inicio ? formatDate(a.data_inicio) : '-'}</td>
                <td>
                    <button class="action-btn" onclick="deleteAlocacao('${a.id}')" title="Excluir"><i class="fas fa-trash"></i></button>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('Erro ao carregar alocações:', e);
    }
}

function populateAlocacaoSelects() {
    const bolsistaSelect = document.getElementById('alocacao-bolsista');
    const projetoSelect = document.getElementById('alocacao-projeto');
    
    bolsistaSelect.innerHTML = bolsistas.map(b => 
        `<option value="${b.id}">${b.id} - ${b.nome}</option>`
    ).join('');
    
    projetoSelect.innerHTML = projetos.map(p => 
        `<option value="${p.id}">${p.id} - ${p.nome}</option>`
    ).join('');
}

async function saveAlocacao() {
    const data = {
        id: document.getElementById('alocacao-id').value,
        bolsista_id: document.getElementById('alocacao-bolsista').value,
        projeto_id: document.getElementById('alocacao-projeto').value,
        carga_horaria_mensal: parseFloat(document.getElementById('alocacao-carga').value) || 0,
        data_inicio: document.getElementById('alocacao-inicio').value || null,
        data_fim: document.getElementById('alocacao-fim').value || null
    };
    
    try {
        const res = await fetch(API_URL + '/alocacoes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            showToast('Alocação cadastrada!');
            closeModal('alocacao');
            loadAlocacoes();
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao salvar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

async function deleteAlocacao(id) {
    if (!confirm('Tem certeza que deseja excluir esta alocação?')) return;
    
    try {
        const res = await fetch(API_URL + '/alocacoes/' + id, { method: 'DELETE' });
        if (res.ok) {
            showToast('Alocação excluída');
            loadAlocacoes();
        }
    } catch (e) {
        showToast('Erro ao excluir', 'error');
    }
}

// Simulador
async function loadSimulatorData() {
    // Carregar carreiras para o filtro
    try {
        const res = await fetch(API_URL + '/plano-carreira');
        const planos = await res.json();
        const carreiras = [...new Set(planos.map(p => p.carreira))];
        
        const select = document.getElementById('sim-carreira');
        select.innerHTML = carreiras.map(c => 
            `<option value="${c}">${c}</option>`
        ).join('');
    } catch (e) {
        console.error('Erro ao carregar dados do simulador:', e);
    }
}

async function runSimulation() {
    const percentual = parseFloat(document.getElementById('sim-percentual').value) || null;
    const modalidades = Array.from(document.getElementById('sim-modalidade').selectedOptions).map(o => o.value);
    const carreiras = Array.from(document.getElementById('sim-carreira').selectedOptions).map(o => o.value);
    
    const data = {
        percentual_global: percentual,
        filtro_modalidade: modalidades.length > 0 ? modalidades : null,
        filtro_carreira: carreiras.length > 0 ? carreiras : null
    };
    
    try {
        const res = await fetch(API_URL + '/simulador', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await res.json();
        
        // Mostrar resultados
        document.getElementById('sim-results').style.display = 'grid';
        document.getElementById('sim-table-container').style.display = 'block';
        
        document.getElementById('sim-total-atual').textContent = formatCurrency(result.total_atual);
        document.getElementById('sim-total-reajustado').textContent = formatCurrency(result.total_reajustado);
        
        const impactoMensal = result.impacto_mensal;
        const elMensal = document.getElementById('sim-impacto-mensal');
        elMensal.textContent = (impactoMensal >= 0 ? '+' : '') + formatCurrency(impactoMensal);
        elMensal.className = 'value ' + (impactoMensal >= 0 ? 'positive' : 'negative');
        
        const impactoAnual = result.impacto_anual;
        const elAnual = document.getElementById('sim-impacto-anual');
        elAnual.textContent = (impactoAnual >= 0 ? '+' : '') + formatCurrency(impactoAnual);
        elAnual.className = 'value ' + (impactoAnual >= 0 ? 'positive' : 'negative');
        
        // Tabela de detalhes
        const tbody = document.getElementById('sim-table');
        tbody.innerHTML = result.detalhes.slice(0, 50).map(d => `
            <tr>
                <td>${d.bolsista_id}</td>
                <td>${d.bolsista_nome}</td>
                <td>${d.carreira}</td>
                <td>${d.modalidade}</td>
                <td>${formatCurrency(d.valor_atual)}</td>
                <td>${formatCurrency(d.valor_reajustado)}</td>
                <td style="color: ${d.diferenca >= 0 ? '#10b981' : '#ef4444'}">${d.diferenca >= 0 ? '+' : ''}${formatCurrency(d.diferenca)}</td>
            </tr>
        `).join('');
        
    } catch (e) {
        showToast('Erro ao executar simulação', 'error');
    }
}

// Pagamentos
async function loadPagamentos() {
    try {
        const res = await fetch(API_URL + '/bolsistas?status=Ativo');
        bolsistas = await res.json();
        
        const container = document.getElementById('bolsista-select');
        container.innerHTML = bolsistas.slice(0, 30).map(b => `
            <div class="bolsista-option" onclick="selectBolsistaForPayment('${b.id}')">
                <strong>${b.id}</strong>
                <div style="font-size:11px;color:#666">${b.nome.split(' ')[0]}</div>
            </div>
        `).join('');
    } catch (e) {
        console.error('Erro ao carregar pagamentos:', e);
    }
}

async function selectBolsistaForPayment(id) {
    // Destacar seleção
    document.querySelectorAll('.bolsista-option').forEach(el => el.classList.remove('selected'));
    event.target.closest('.bolsista-option').classList.add('selected');
    
    selectedBolsista = id;
    
    try {
        const res = await fetch(API_URL + '/pagamentos/bolsista/' + id);
        const data = await res.json();
        
        document.getElementById('payment-details').style.display = 'block';
        
        document.getElementById('payment-info').innerHTML = `
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin-bottom:15px;">
                <div><strong>Cargo:</strong><br>${data.carreira || '-'}</div>
                <div><strong>Função:</strong><br>${data.funcao || '-'}</div>
                <div><strong>Horas:</strong><br>${data.carga_horaria_total}h/mês</div>
                <div><strong>Projetos:</strong><br>${data.projetos.length}</div>
            </div>
            <div style="font-size:12px;color:#666;">
                Modalidade: ${data.modalidade} | ${data.justificativa}
            </div>
        `;
        
        document.getElementById('pay-valor-atual').textContent = formatCurrency(data.valor_atual);
        document.getElementById('pay-valor-reajuste').textContent = formatCurrency(data.valor_reajustado);
        
        const diferenca = data.diferenca;
        const elDiferenca = document.getElementById('pay-diferenca');
        elDiferenca.textContent = (diferenca >= 0 ? '+' : '') + formatCurrency(diferenca);
        elDiferenca.className = 'value ' + (diferenca >= 0 ? 'positive' : 'negative');
        
    } catch (e) {
        showToast('Erro ao carregar dados do bolsista', 'error');
    }
}

async function confirmPayment() {
    if (!selectedBolsista) return;
    
    const mesReferencia = new Date().toISOString().slice(0, 7); // YYYY-MM
    
    try {
        const res = await fetch(API_URL + '/pagamentos/confirmar?bolsista_id=' + selectedBolsista + '&mes_referencia=' + mesReferencia, {
            method: 'POST'
        });
        
        if (res.ok) {
            showToast('Pagamento confirmado!');
        } else {
            const err = await res.json();
            showToast(err.detail || 'Erro ao confirmar', 'error');
        }
    } catch (e) {
        showToast('Erro de conexão', 'error');
    }
}

// Init
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
