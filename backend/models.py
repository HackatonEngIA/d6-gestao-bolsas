from sqlalchemy import Column, Integer, String, Float, Date, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Bolsista(Base):
    __tablename__ = 'bolsistas'
    
    id = Column(String(10), primary_key=True)
    nome = Column(String(200), nullable=False)
    cpf = Column(String(11), unique=True, nullable=False)
    modalidade = Column(String(50))  # Graduacao, Mestrado, Doutorado, Especialista
    carga_horaria_mensal = Column(Float, default=0)
    carreira = Column(String(100))
    funcao = Column(String(50))
    nivel = Column(Integer)
    data_inicio_vinculo = Column(Date)
    data_fim_vinculo = Column(Date, nullable=True)
    status = Column(String(20), default='Ativo')
    
    alocacoes = relationship("Alocacao", back_populates="bolsista")
    pagamentos = relationship("Pagamento", back_populates="bolsista")

class PlanoCarreira(Base):
    __tablename__ = 'plano_carreira'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    carreira = Column(String(100), nullable=False)
    funcao = Column(String(50), nullable=False)
    nivel = Column(Integer, nullable=False)
    custo_hora_base = Column(Float, nullable=False)
    valor_maximo_160h = Column(Float)
    
    __table_args__ = (
        # Unique constraint on carreira+funcao+nivel
    )

class RegraNormativa(Base):
    __tablename__ = 'regras_normativas'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    modalidade = Column(String(50), unique=True, nullable=False)
    percentual_reajuste_anual = Column(Float, default=0)
    vigencia_reajuste = Column(Date)
    reajuste_proporcional = Column(Boolean, default=True)

class Projeto(Base):
    __tablename__ = 'projetos'
    
    id = Column(String(10), primary_key=True)
    nome = Column(String(200), nullable=False)
    fonte_recurso = Column(String(100))
    centro_custo = Column(String(20))
    data_inicio = Column(Date)
    data_fim = Column(Date)
    orcamento_total = Column(Float, default=0)
    saldo_disponivel = Column(Float, default=0)
    status = Column(String(20), default='Ativo')
    
    alocacoes = relationship("Alocacao", back_populates="projeto")

class Alocacao(Base):
    __tablename__ = 'alocacoes'
    
    id = Column(String(10), primary_key=True)
    bolsista_id = Column(String(10), ForeignKey('bolsistas.id'), nullable=False)
    projeto_id = Column(String(10), ForeignKey('projetos.id'), nullable=False)
    carga_horaria_mensal = Column(Float, default=0)
    data_inicio = Column(Date)
    data_fim = Column(Date, nullable=True)
    
    bolsista = relationship("Bolsista", back_populates="alocacoes")
    projeto = relationship("Projeto", back_populates="alocacoes")

class Pagamento(Base):
    __tablename__ = 'pagamentos'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bolsista_id = Column(String(10), ForeignKey('bolsistas.id'), nullable=False)
    projeto_id = Column(String(10), ForeignKey('projetos.id'))
    mes_referencia = Column(String(7))  # YYYY-MM
    valor_base = Column(Float)
    valor_reajustado = Column(Float)
    percentual_aplicado = Column(Float)
    regra_aplicada = Column(String(100))
    status = Column(String(20), default='Pendente')
    data_calculo = Column(DateTime, default=datetime.utcnow)
    justificativa = Column(Text)
    
    bolsista = relationship("Bolsista", back_populates="pagamentos")

class LogAuditoria(Base):
    __tablename__ = 'log_auditoria'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tabela = Column(String(50))
    registro_id = Column(String(50))
    acao = Column(String(20))  # INSERT, UPDATE, DELETE
    dados_anteriores = Column(Text)
    dados_novos = Column(Text)
    justificativa = Column(Text)
    usuario = Column(String(100))
    data_hora = Column(DateTime, default=datetime.utcnow)

class SimulacaoReajuste(Base):
    __tablename__ = 'simulacoes'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    percentual_global = Column(Float)
    filtros = Column(Text)  # JSON com filtros aplicados
    total_atual = Column(Float)
    total_reajustado = Column(Float)
    impacto_mensal = Column(Float)
    impacto_anual = Column(Float)
    data_simulacao = Column(DateTime, default=datetime.utcnow)
    detalhes = Column(Text)  # JSON com detalhes por bolsista
