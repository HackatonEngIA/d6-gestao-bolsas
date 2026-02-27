from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime

# Bolsista
class BolsistaBase(BaseModel):
    nome: str
    cpf: str
    modalidade: Optional[str] = None
    carga_horaria_mensal: Optional[float] = 0
    carreira: Optional[str] = None
    funcao: Optional[str] = None
    nivel: Optional[int] = None
    data_inicio_vinculo: Optional[date] = None
    data_fim_vinculo: Optional[date] = None
    status: Optional[str] = 'Ativo'

class BolsistaCreate(BolsistaBase):
    id: str

class BolsistaUpdate(BaseModel):
    nome: Optional[str] = None
    cpf: Optional[str] = None
    modalidade: Optional[str] = None
    carga_horaria_mensal: Optional[float] = None
    carreira: Optional[str] = None
    funcao: Optional[str] = None
    nivel: Optional[int] = None
    data_inicio_vinculo: Optional[date] = None
    data_fim_vinculo: Optional[date] = None
    status: Optional[str] = None

class BolsistaResponse(BolsistaBase):
    id: str
    valor_hora: Optional[float] = None
    valor_bolsa_mensal: Optional[float] = None
    
    class Config:
        from_attributes = True

# Plano de Carreira
class PlanoCarreiraBase(BaseModel):
    carreira: str
    funcao: str
    nivel: int
    custo_hora_base: float

class PlanoCarreiraCreate(PlanoCarreiraBase):
    pass

class PlanoCarreiraUpdate(BaseModel):
    custo_hora_base: Optional[float] = None

class PlanoCarreiraResponse(PlanoCarreiraBase):
    id: int
    valor_maximo_160h: Optional[float] = None
    
    class Config:
        from_attributes = True

# Regra Normativa
class RegraNormativaBase(BaseModel):
    modalidade: str
    percentual_reajuste_anual: Optional[float] = 0
    vigencia_reajuste: Optional[date] = None
    reajuste_proporcional: Optional[bool] = True

class RegraNormativaCreate(RegraNormativaBase):
    pass

class RegraNormativaUpdate(BaseModel):
    percentual_reajuste_anual: Optional[float] = None
    vigencia_reajuste: Optional[date] = None
    reajuste_proporcional: Optional[bool] = None

class RegraNormativaResponse(RegraNormativaBase):
    id: int
    
    class Config:
        from_attributes = True

# Projeto
class ProjetoBase(BaseModel):
    nome: str
    fonte_recurso: Optional[str] = None
    centro_custo: Optional[str] = None
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None
    orcamento_total: Optional[float] = 0
    saldo_disponivel: Optional[float] = 0
    status: Optional[str] = 'Ativo'

class ProjetoCreate(ProjetoBase):
    id: str

class ProjetoUpdate(BaseModel):
    nome: Optional[str] = None
    fonte_recurso: Optional[str] = None
    centro_custo: Optional[str] = None
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None
    orcamento_total: Optional[float] = None
    saldo_disponivel: Optional[float] = None
    status: Optional[str] = None

class ProjetoResponse(ProjetoBase):
    id: str
    total_alocado: Optional[float] = None
    
    class Config:
        from_attributes = True

# Alocação
class AlocacaoBase(BaseModel):
    bolsista_id: str
    projeto_id: str
    carga_horaria_mensal: float
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None

class AlocacaoCreate(AlocacaoBase):
    id: str

class AlocacaoUpdate(BaseModel):
    carga_horaria_mensal: Optional[float] = None
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None

class AlocacaoResponse(AlocacaoBase):
    id: str
    bolsista_nome: Optional[str] = None
    projeto_nome: Optional[str] = None
    valor_alocacao: Optional[float] = None
    
    class Config:
        from_attributes = True

# Pagamento
class PagamentoBase(BaseModel):
    bolsista_id: str
    projeto_id: Optional[str] = None
    mes_referencia: str
    valor_base: float
    valor_reajustado: Optional[float] = None
    percentual_aplicado: Optional[float] = None
    regra_aplicada: Optional[str] = None
    justificativa: Optional[str] = None

class PagamentoCreate(PagamentoBase):
    pass

class PagamentoResponse(PagamentoBase):
    id: int
    status: str
    data_calculo: datetime
    bolsista_nome: Optional[str] = None
    
    class Config:
        from_attributes = True

# Simulação
class SimulacaoRequest(BaseModel):
    percentual_global: Optional[float] = None
    percentuais_por_modalidade: Optional[dict] = None
    percentuais_por_carreira: Optional[dict] = None
    filtro_modalidade: Optional[List[str]] = None
    filtro_carreira: Optional[List[str]] = None

class SimulacaoItem(BaseModel):
    bolsista_id: str
    bolsista_nome: str
    carreira: str
    funcao: str
    nivel: int
    modalidade: str
    valor_atual: float
    valor_reajustado: float
    diferenca: float

class SimulacaoResponse(BaseModel):
    total_atual: float
    total_reajustado: float
    impacto_mensal: float
    impacto_anual: float
    detalhes: List[SimulacaoItem]
    
# Dashboard
class DashboardStats(BaseModel):
    total_bolsistas_ativos: int
    total_projetos_ativos: int
    orcamento_total: float
    saldo_total: float
    valor_total_alocado: float
    proximos_reajustes: List[dict]
