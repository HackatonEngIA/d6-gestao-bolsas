from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
import json
import os

from database import init_db, get_db
from models import Bolsista, PlanoCarreira, RegraNormativa, Projeto, Alocacao, Pagamento
from schemas import (
    BolsistaCreate, BolsistaUpdate, BolsistaResponse,
    PlanoCarreiraCreate, PlanoCarreiraUpdate, PlanoCarreiraResponse,
    RegraNormativaCreate, RegraNormativaUpdate, RegraNormativaResponse,
    ProjetoCreate, ProjetoUpdate, ProjetoResponse,
    AlocacaoCreate, AlocacaoUpdate, AlocacaoResponse,
    PagamentoResponse, SimulacaoRequest, SimulacaoResponse,
    DashboardStats
)
from calculator import CalculadoraBolsas

# Criar aplicação
app = FastAPI(
    title="Sistema de Gestão de Bolsas - D6",
    description="API para gestão de bolsistas, projetos e reajustes automatizados",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inicializar banco
@app.on_event("startup")
def startup():
    init_db()
    # Importar dados iniciais se o banco estiver vazio
    db = next(get_db())
    if db.query(Bolsista).count() == 0:
        importar_dados_iniciais(db)

def importar_dados_iniciais(db: Session):
    """Importa dados do JSON extraído da planilha"""
    json_path = os.path.join(os.path.dirname(__file__), '..', 'dados_iniciais.json')
    if not os.path.exists(json_path):
        return
    
    with open(json_path, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    
    # Importar Plano de Carreira
    for item in dados.get('Plano_de_Carreira', []):
        plano = PlanoCarreira(
            carreira=item.get('Carreira'),
            funcao=item.get('Função'),
            nivel=int(item.get('Nível', 1)),
            custo_hora_base=float(item.get('Custo_Hora_Base', 0)),
            valor_maximo_160h=float(item.get('Valor_Maximo_160h_Base', 0)) if item.get('Valor_Maximo_160h_Base') else None
        )
        db.add(plano)
    db.commit()
    
    # Importar Regras Normativas
    for item in dados.get('Regras_Normativas', []):
        vigencia = None
        if item.get('Vigencia_Reajuste'):
            try:
                vigencia = datetime.strptime(item['Vigencia_Reajuste'], '%d/%m/%Y').date()
            except:
                pass
        
        regra = RegraNormativa(
            modalidade=item.get('Modalidade'),
            percentual_reajuste_anual=float(item.get('Percentual_Reajuste_Ano', 0)) if item.get('Percentual_Reajuste_Ano') else 0,
            vigencia_reajuste=vigencia,
            reajuste_proporcional=item.get('Reajuste_Proporcional', 'Sim') == 'Sim'
        )
        db.add(regra)
    db.commit()
    
    # Importar Projetos
    for item in dados.get('Projetos', []):
        data_inicio = None
        data_fim = None
        try:
            if item.get('Data_Inicio_Projeto'):
                data_inicio = datetime.strptime(item['Data_Inicio_Projeto'], '%d/%m/%Y').date()
            if item.get('Data_Fim_Projeto'):
                data_fim = datetime.strptime(item['Data_Fim_Projeto'], '%d/%m/%Y').date()
        except:
            pass
        
        projeto = Projeto(
            id=item.get('ID_Projeto'),
            nome=item.get('Nome_Projeto'),
            fonte_recurso=item.get('Fonte_Recurso'),
            centro_custo=item.get('Centro_Custo'),
            data_inicio=data_inicio,
            data_fim=data_fim,
            orcamento_total=float(item.get('Orcamento_Total', 0)),
            saldo_disponivel=float(item.get('Saldo_Disponivel', 0)),
            status=item.get('Status', 'Ativo')
        )
        db.add(projeto)
    db.commit()
    
    # Importar Bolsistas
    for item in dados.get('Bolsistas', []):
        data_inicio = None
        data_fim = None
        try:
            if item.get('Data_Inicio_Vinculo'):
                data_inicio = datetime.strptime(item['Data_Inicio_Vinculo'], '%d/%m/%Y').date()
            if item.get('Data_Fim_Vinculo'):
                data_fim = datetime.strptime(item['Data_Fim_Vinculo'], '%d/%m/%Y').date()
        except:
            pass
        
        bolsista = Bolsista(
            id=item.get('ID_Bolsista'),
            nome=item.get('Nome'),
            cpf=item.get('CPF'),
            modalidade=item.get('Modalidade'),
            carga_horaria_mensal=float(item.get('Carga_Horaria_Mensal', 0)),
            carreira=item.get('Carreira'),
            funcao=item.get('Função'),
            nivel=int(item.get('Nível', 1)),
            data_inicio_vinculo=data_inicio,
            data_fim_vinculo=data_fim,
            status=item.get('Status', 'Ativo')
        )
        db.add(bolsista)
    db.commit()
    
    # Importar Alocações
    for item in dados.get('Alocacoes', []):
        data_inicio = None
        data_fim = None
        try:
            if item.get('Data_Inicio_Alocacao'):
                data_inicio = datetime.strptime(item['Data_Inicio_Alocacao'], '%d/%m/%Y').date()
            if item.get('Data_Fim_Alocacao'):
                data_fim = datetime.strptime(item['Data_Fim_Alocacao'], '%d/%m/%Y').date()
        except:
            pass
        
        alocacao = Alocacao(
            id=item.get('ID_Alocacao'),
            bolsista_id=item.get('ID_Bolsista'),
            projeto_id=item.get('ID_Projeto'),
            carga_horaria_mensal=float(item.get('Carga_Horaria_Mensal_Projeto', 0)),
            data_inicio=data_inicio,
            data_fim=data_fim
        )
        db.add(alocacao)
    db.commit()
    
    print(f"Importados: {len(dados.get('Bolsistas', []))} bolsistas, "
          f"{len(dados.get('Projetos', []))} projetos, "
          f"{len(dados.get('Alocacoes', []))} alocações")

# === DASHBOARD ===
@app.get("/api/dashboard", response_model=DashboardStats)
def get_dashboard(db: Session = Depends(get_db)):
    calc = CalculadoraBolsas(db)
    
    bolsistas_ativos = db.query(Bolsista).filter(Bolsista.status == 'Ativo').count()
    projetos_ativos = db.query(Projeto).filter(Projeto.status == 'Ativo').count()
    
    projetos = db.query(Projeto).all()
    orcamento_total = sum(p.orcamento_total or 0 for p in projetos)
    saldo_total = sum(p.saldo_disponivel or 0 for p in projetos)
    
    # Calcular valor total alocado
    alocacoes = db.query(Alocacao).join(Bolsista).filter(Bolsista.status == 'Ativo').all()
    valor_alocado = sum(calc.calcular_valor_alocacao(a) for a in alocacoes)
    
    # Próximos reajustes
    regras = db.query(RegraNormativa).filter(
        RegraNormativa.vigencia_reajuste >= date.today()
    ).order_by(RegraNormativa.vigencia_reajuste).limit(5).all()
    
    proximos = [{'modalidade': r.modalidade, 
                 'percentual': r.percentual_reajuste_anual,
                 'vigencia': r.vigencia_reajuste.isoformat() if r.vigencia_reajuste else None} 
                for r in regras]
    
    return DashboardStats(
        total_bolsistas_ativos=bolsistas_ativos,
        total_projetos_ativos=projetos_ativos,
        orcamento_total=orcamento_total,
        saldo_total=saldo_total,
        valor_total_alocado=valor_alocado,
        proximos_reajustes=proximos
    )

# === BOLSISTAS ===
@app.get("/api/bolsistas", response_model=List[BolsistaResponse])
def listar_bolsistas(
    status: Optional[str] = None,
    modalidade: Optional[str] = None,
    carreira: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Bolsista)
    if status:
        query = query.filter(Bolsista.status == status)
    if modalidade:
        query = query.filter(Bolsista.modalidade == modalidade)
    if carreira:
        query = query.filter(Bolsista.carreira == carreira)
    
    calc = CalculadoraBolsas(db)
    bolsistas = []
    for b in query.all():
        valor_hora = calc.buscar_valor_hora(b.carreira, b.funcao, b.nivel)
        bolsista = BolsistaResponse(
            id=b.id,
            nome=b.nome,
            cpf=b.cpf,
            modalidade=b.modalidade,
            carga_horaria_mensal=b.carga_horaria_mensal,
            carreira=b.carreira,
            funcao=b.funcao,
            nivel=b.nivel,
            data_inicio_vinculo=b.data_inicio_vinculo,
            data_fim_vinculo=b.data_fim_vinculo,
            status=b.status,
            valor_hora=valor_hora,
            valor_bolsa_mensal=calc.calcular_valor_bolsa(b)
        )
        bolsistas.append(bolsista)
    return bolsistas

@app.get("/api/bolsistas/{bolsista_id}", response_model=BolsistaResponse)
def obter_bolsista(bolsista_id: str, db: Session = Depends(get_db)):
    bolsista = db.query(Bolsista).filter(Bolsista.id == bolsista_id).first()
    if not bolsista:
        raise HTTPException(status_code=404, detail="Bolsista não encontrado")
    
    calc = CalculadoraBolsas(db)
    valor_hora = calc.buscar_valor_hora(bolsista.carreira, bolsista.funcao, bolsista.nivel)
    
    return BolsistaResponse(
        id=bolsista.id,
        nome=bolsista.nome,
        cpf=bolsista.cpf,
        modalidade=bolsista.modalidade,
        carga_horaria_mensal=bolsista.carga_horaria_mensal,
        carreira=bolsista.carreira,
        funcao=bolsista.funcao,
        nivel=bolsista.nivel,
        data_inicio_vinculo=bolsista.data_inicio_vinculo,
        data_fim_vinculo=bolsista.data_fim_vinculo,
        status=bolsista.status,
        valor_hora=valor_hora,
        valor_bolsa_mensal=calc.calcular_valor_bolsa(bolsista)
    )

@app.post("/api/bolsistas", response_model=BolsistaResponse)
def criar_bolsista(bolsista: BolsistaCreate, db: Session = Depends(get_db)):
    db_bolsista = Bolsista(**bolsista.dict())
    db.add(db_bolsista)
    db.commit()
    db.refresh(db_bolsista)
    
    calc = CalculadoraBolsas(db)
    calc.registrar_log_auditoria('bolsistas', bolsista.id, 'INSERT', None, bolsista.dict(), 'Cadastro inicial')
    
    return db_bolsista

@app.put("/api/bolsistas/{bolsista_id}", response_model=BolsistaResponse)
def atualizar_bolsista(bolsista_id: str, bolsista: BolsistaUpdate, db: Session = Depends(get_db)):
    db_bolsista = db.query(Bolsista).filter(Bolsista.id == bolsista_id).first()
    if not db_bolsista:
        raise HTTPException(status_code=404, detail="Bolsista não encontrado")
    
    dados_anteriores = {c.name: getattr(db_bolsista, c.name) for c in db_bolsista.__table__.columns}
    
    for key, value in bolsista.dict(exclude_unset=True).items():
        setattr(db_bolsista, key, value)
    
    db.commit()
    db.refresh(db_bolsista)
    
    calc = CalculadoraBolsas(db)
    calc.registrar_log_auditoria('bolsistas', bolsista_id, 'UPDATE', dados_anteriores, bolsista.dict(), 'Atualização de dados')
    
    return db_bolsista

@app.delete("/api/bolsistas/{bolsista_id}")
def excluir_bolsista(bolsista_id: str, db: Session = Depends(get_db)):
    bolsista = db.query(Bolsista).filter(Bolsista.id == bolsista_id).first()
    if not bolsista:
        raise HTTPException(status_code=404, detail="Bolsista não encontrado")
    
    dados_anteriores = {c.name: getattr(bolsista, c.name) for c in bolsista.__table__.columns}
    
    db.delete(bolsista)
    db.commit()
    
    calc = CalculadoraBolsas(db)
    calc.registrar_log_auditoria('bolsistas', bolsista_id, 'DELETE', dados_anteriores, None, 'Exclusão')
    
    return {"message": "Bolsista excluído com sucesso"}

# === PLANO DE CARREIRA ===
@app.get("/api/plano-carreira", response_model=List[PlanoCarreiraResponse])
def listar_plano_carreira(db: Session = Depends(get_db)):
    return db.query(PlanoCarreira).all()

@app.post("/api/plano-carreira", response_model=PlanoCarreiraResponse)
def criar_plano_carreira(plano: PlanoCarreiraCreate, db: Session = Depends(get_db)):
    db_plano = PlanoCarreira(
        **plano.dict(),
        valor_maximo_160h=plano.custo_hora_base * 160
    )
    db.add(db_plano)
    db.commit()
    db.refresh(db_plano)
    return db_plano

@app.put("/api/plano-carreira/{plano_id}", response_model=PlanoCarreiraResponse)
def atualizar_plano_carreira(plano_id: int, plano: PlanoCarreiraUpdate, db: Session = Depends(get_db)):
    db_plano = db.query(PlanoCarreira).filter(PlanoCarreira.id == plano_id).first()
    if not db_plano:
        raise HTTPException(status_code=404, detail="Plano de carreira não encontrado")
    
    if plano.custo_hora_base is not None:
        db_plano.custo_hora_base = plano.custo_hora_base
        db_plano.valor_maximo_160h = plano.custo_hora_base * 160
    
    db.commit()
    db.refresh(db_plano)
    return db_plano

@app.get("/api/plano-carreira/{plano_id}/sugestoes-reajuste")
def sugerir_reajustes(plano_id: int, novo_custo_hora: float, db: Session = Depends(get_db)):
    calc = CalculadoraBolsas(db)
    sugestoes = calc.sugerir_reajustes_por_plano_carreira(plano_id, novo_custo_hora)
    return sugestoes

# === REGRAS NORMATIVAS ===
@app.get("/api/regras-normativas", response_model=List[RegraNormativaResponse])
def listar_regras(db: Session = Depends(get_db)):
    return db.query(RegraNormativa).all()

@app.post("/api/regras-normativas", response_model=RegraNormativaResponse)
def criar_regra(regra: RegraNormativaCreate, db: Session = Depends(get_db)):
    db_regra = RegraNormativa(**regra.dict())
    db.add(db_regra)
    db.commit()
    db.refresh(db_regra)
    return db_regra

@app.put("/api/regras-normativas/{regra_id}", response_model=RegraNormativaResponse)
def atualizar_regra(regra_id: int, regra: RegraNormativaUpdate, db: Session = Depends(get_db)):
    db_regra = db.query(RegraNormativa).filter(RegraNormativa.id == regra_id).first()
    if not db_regra:
        raise HTTPException(status_code=404, detail="Regra não encontrada")
    
    for key, value in regra.dict(exclude_unset=True).items():
        setattr(db_regra, key, value)
    
    db.commit()
    db.refresh(db_regra)
    return db_regra

# === PROJETOS ===
@app.get("/api/projetos", response_model=List[ProjetoResponse])
def listar_projetos(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Projeto)
    if status:
        query = query.filter(Projeto.status == status)
    
    calc = CalculadoraBolsas(db)
    projetos = []
    for p in query.all():
        alocacoes = db.query(Alocacao).filter(Alocacao.projeto_id == p.id).all()
        total_alocado = sum(calc.calcular_valor_alocacao(a) for a in alocacoes)
        
        projeto = ProjetoResponse(
            id=p.id,
            nome=p.nome,
            fonte_recurso=p.fonte_recurso,
            centro_custo=p.centro_custo,
            data_inicio=p.data_inicio,
            data_fim=p.data_fim,
            orcamento_total=p.orcamento_total,
            saldo_disponivel=p.saldo_disponivel,
            status=p.status,
            total_alocado=total_alocado
        )
        projetos.append(projeto)
    return projetos

@app.get("/api/projetos/{projeto_id}", response_model=ProjetoResponse)
def obter_projeto(projeto_id: str, db: Session = Depends(get_db)):
    projeto = db.query(Projeto).filter(Projeto.id == projeto_id).first()
    if not projeto:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    
    calc = CalculadoraBolsas(db)
    alocacoes = db.query(Alocacao).filter(Alocacao.projeto_id == projeto_id).all()
    total_alocado = sum(calc.calcular_valor_alocacao(a) for a in alocacoes)
    
    return ProjetoResponse(
        id=projeto.id,
        nome=projeto.nome,
        fonte_recurso=projeto.fonte_recurso,
        centro_custo=projeto.centro_custo,
        data_inicio=projeto.data_inicio,
        data_fim=projeto.data_fim,
        orcamento_total=projeto.orcamento_total,
        saldo_disponivel=projeto.saldo_disponivel,
        status=projeto.status,
        total_alocado=total_alocado
    )

@app.post("/api/projetos", response_model=ProjetoResponse)
def criar_projeto(projeto: ProjetoCreate, db: Session = Depends(get_db)):
    db_projeto = Projeto(**projeto.dict())
    db.add(db_projeto)
    db.commit()
    db.refresh(db_projeto)
    return db_projeto

@app.put("/api/projetos/{projeto_id}", response_model=ProjetoResponse)
def atualizar_projeto(projeto_id: str, projeto: ProjetoUpdate, db: Session = Depends(get_db)):
    db_projeto = db.query(Projeto).filter(Projeto.id == projeto_id).first()
    if not db_projeto:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")
    
    for key, value in projeto.dict(exclude_unset=True).items():
        setattr(db_projeto, key, value)
    
    db.commit()
    db.refresh(db_projeto)
    return db_projeto

# === ALOCAÇÕES ===
@app.get("/api/alocacoes", response_model=List[AlocacaoResponse])
def listar_alocacoes(
    bolsista_id: Optional[str] = None,
    projeto_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Alocacao)
    if bolsista_id:
        query = query.filter(Alocacao.bolsista_id == bolsista_id)
    if projeto_id:
        query = query.filter(Alocacao.projeto_id == projeto_id)
    
    calc = CalculadoraBolsas(db)
    alocacoes = []
    for a in query.all():
        alocacao = AlocacaoResponse(
            id=a.id,
            bolsista_id=a.bolsista_id,
            projeto_id=a.projeto_id,
            carga_horaria_mensal=a.carga_horaria_mensal,
            data_inicio=a.data_inicio,
            data_fim=a.data_fim,
            bolsista_nome=a.bolsista.nome if a.bolsista else None,
            projeto_nome=a.projeto.nome if a.projeto else None,
            valor_alocacao=calc.calcular_valor_alocacao(a)
        )
        alocacoes.append(alocacao)
    return alocacoes

@app.post("/api/alocacoes", response_model=AlocacaoResponse)
def criar_alocacao(alocacao: AlocacaoCreate, db: Session = Depends(get_db)):
    calc = CalculadoraBolsas(db)
    
    # Validar carga horária
    validacao_carga = calc.validar_carga_horaria(alocacao.bolsista_id, alocacao.carga_horaria_mensal)
    if not validacao_carga['valido']:
        raise HTTPException(status_code=400, detail=validacao_carga['mensagem'])
    
    # Validar orçamento
    bolsista = db.query(Bolsista).filter(Bolsista.id == alocacao.bolsista_id).first()
    if bolsista:
        valor_hora = calc.buscar_valor_hora(bolsista.carreira, bolsista.funcao, bolsista.nivel) or 0
        valor_alocacao = valor_hora * alocacao.carga_horaria_mensal
        
        validacao_orcamento = calc.validar_orcamento_projeto(alocacao.projeto_id, valor_alocacao)
        if not validacao_orcamento['valido']:
            raise HTTPException(status_code=400, detail=validacao_orcamento['mensagem'])
    
    db_alocacao = Alocacao(**alocacao.dict())
    db.add(db_alocacao)
    db.commit()
    db.refresh(db_alocacao)
    
    return AlocacaoResponse(
        id=db_alocacao.id,
        bolsista_id=db_alocacao.bolsista_id,
        projeto_id=db_alocacao.projeto_id,
        carga_horaria_mensal=db_alocacao.carga_horaria_mensal,
        data_inicio=db_alocacao.data_inicio,
        data_fim=db_alocacao.data_fim,
        bolsista_nome=db_alocacao.bolsista.nome,
        projeto_nome=db_alocacao.projeto.nome,
        valor_alocacao=calc.calcular_valor_alocacao(db_alocacao)
    )

@app.put("/api/alocacoes/{alocacao_id}", response_model=AlocacaoResponse)
def atualizar_alocacao(alocacao_id: str, alocacao: AlocacaoUpdate, db: Session = Depends(get_db)):
    db_alocacao = db.query(Alocacao).filter(Alocacao.id == alocacao_id).first()
    if not db_alocacao:
        raise HTTPException(status_code=404, detail="Alocação não encontrada")
    
    for key, value in alocacao.dict(exclude_unset=True).items():
        setattr(db_alocacao, key, value)
    
    db.commit()
    db.refresh(db_alocacao)
    
    calc = CalculadoraBolsas(db)
    return AlocacaoResponse(
        id=db_alocacao.id,
        bolsista_id=db_alocacao.bolsista_id,
        projeto_id=db_alocacao.projeto_id,
        carga_horaria_mensal=db_alocacao.carga_horaria_mensal,
        data_inicio=db_alocacao.data_inicio,
        data_fim=db_alocacao.data_fim,
        bolsista_nome=db_alocacao.bolsista.nome,
        projeto_nome=db_alocacao.projeto.nome,
        valor_alocacao=calc.calcular_valor_alocacao(db_alocacao)
    )

@app.delete("/api/alocacoes/{alocacao_id}")
def excluir_alocacao(alocacao_id: str, db: Session = Depends(get_db)):
    alocacao = db.query(Alocacao).filter(Alocacao.id == alocacao_id).first()
    if not alocacao:
        raise HTTPException(status_code=404, detail="Alocação não encontrada")
    
    db.delete(alocacao)
    db.commit()
    return {"message": "Alocação excluída com sucesso"}

# === SIMULADOR ===
@app.post("/api/simulador", response_model=SimulacaoResponse)
def simular_reajuste(simulacao: SimulacaoRequest, db: Session = Depends(get_db)):
    calc = CalculadoraBolsas(db)
    resultado = calc.simular_reajuste_global(
        percentual_global=simulacao.percentual_global,
        percentuais_por_modalidade=simulacao.percentuais_por_modalidade,
        percentuais_por_carreira=simulacao.percentuais_por_carreira,
        filtro_modalidade=simulacao.filtro_modalidade,
        filtro_carreira=simulacao.filtro_carreira
    )
    return SimulacaoResponse(**resultado)

# === PAGAMENTOS ===
@app.get("/api/pagamentos/bolsista/{bolsista_id}")
def calcular_pagamento_bolsista(bolsista_id: str, db: Session = Depends(get_db)):
    bolsista = db.query(Bolsista).filter(Bolsista.id == bolsista_id).first()
    if not bolsista:
        raise HTTPException(status_code=404, detail="Bolsista não encontrado")
    
    calc = CalculadoraBolsas(db)
    resultado = calc.calcular_reajuste_bolsista(bolsista)
    
    # Buscar alocações
    alocacoes = db.query(Alocacao).filter(Alocacao.bolsista_id == bolsista_id).all()
    projetos = [{'id': a.projeto_id, 'nome': a.projeto.nome, 'carga': a.carga_horaria_mensal} for a in alocacoes]
    
    return {
        'bolsista_id': bolsista.id,
        'bolsista_nome': bolsista.nome,
        'carreira': bolsista.carreira,
        'funcao': bolsista.funcao,
        'nivel': bolsista.nivel,
        'modalidade': bolsista.modalidade,
        'carga_horaria_total': bolsista.carga_horaria_mensal,
        'projetos': projetos,
        'valor_atual': resultado['valor_atual'],
        'valor_reajustado': resultado['valor_reajustado'],
        'diferenca': resultado['valor_reajustado'] - resultado['valor_atual'],
        'percentual_aplicado': resultado['percentual'],
        'justificativa': resultado['justificativa'],
        'status': 'Pendente'
    }

@app.post("/api/pagamentos/confirmar")
def confirmar_pagamento(bolsista_id: str, mes_referencia: str, db: Session = Depends(get_db)):
    bolsista = db.query(Bolsista).filter(Bolsista.id == bolsista_id).first()
    if not bolsista:
        raise HTTPException(status_code=404, detail="Bolsista não encontrado")
    
    calc = CalculadoraBolsas(db)
    resultado = calc.calcular_reajuste_bolsista(bolsista)
    
    pagamento = Pagamento(
        bolsista_id=bolsista_id,
        mes_referencia=mes_referencia,
        valor_base=resultado['valor_atual'],
        valor_reajustado=resultado['valor_reajustado'],
        percentual_aplicado=resultado['percentual'],
        regra_aplicada=resultado['justificativa'],
        status='Confirmado',
        justificativa=f"Pagamento confirmado para {mes_referencia}"
    )
    db.add(pagamento)
    db.commit()
    
    calc.registrar_log_auditoria(
        'pagamentos', str(pagamento.id), 'INSERT',
        None, {'bolsista_id': bolsista_id, 'mes': mes_referencia, 'valor': resultado['valor_reajustado']},
        f"Confirmação de pagamento - {mes_referencia}"
    )
    
    return {"message": "Pagamento confirmado", "pagamento_id": pagamento.id}

# Servir arquivos estáticos do frontend
from fastapi.responses import FileResponse

frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend')

@app.get("/")
async def root():
    index_path = os.path.join(frontend_path, 'index.html')
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Sistema de Gestão de Bolsas D6", "docs": "/docs"}

if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
