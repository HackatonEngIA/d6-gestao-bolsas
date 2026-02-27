from datetime import date, datetime
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from models import Bolsista, PlanoCarreira, RegraNormativa, Alocacao, Projeto, LogAuditoria
import json

class CalculadoraBolsas:
    """Motor de cálculo para bolsas e reajustes"""
    
    CARGA_HORARIA_MAXIMA = 160  # Máximo de horas por mês
    
    def __init__(self, db: Session):
        self.db = db
    
    def buscar_valor_hora(self, carreira: str, funcao: str, nivel: int) -> Optional[float]:
        """Busca o custo hora base no plano de carreira"""
        plano = self.db.query(PlanoCarreira).filter(
            PlanoCarreira.carreira == carreira,
            PlanoCarreira.funcao == funcao,
            PlanoCarreira.nivel == nivel
        ).first()
        return plano.custo_hora_base if plano else None
    
    def calcular_valor_bolsa(self, bolsista: Bolsista) -> float:
        """Calcula o valor mensal da bolsa do bolsista"""
        valor_hora = self.buscar_valor_hora(
            bolsista.carreira, 
            bolsista.funcao, 
            bolsista.nivel
        )
        if valor_hora is None:
            return 0
        return valor_hora * bolsista.carga_horaria_mensal
    
    def calcular_valor_alocacao(self, alocacao: Alocacao) -> float:
        """Calcula o valor de uma alocação específica"""
        bolsista = alocacao.bolsista
        valor_hora = self.buscar_valor_hora(
            bolsista.carreira,
            bolsista.funcao,
            bolsista.nivel
        )
        if valor_hora is None:
            return 0
        return valor_hora * alocacao.carga_horaria_mensal
    
    def buscar_regra_reajuste(self, modalidade: str) -> Optional[RegraNormativa]:
        """Busca a regra de reajuste para uma modalidade"""
        return self.db.query(RegraNormativa).filter(
            RegraNormativa.modalidade == modalidade
        ).first()
    
    def calcular_reajuste_proporcional(
        self, 
        valor_base: float, 
        percentual: float,
        data_vigencia: date,
        data_referencia: date = None
    ) -> float:
        """
        Calcula reajuste proporcional quando a vigência é no meio do mês
        """
        if data_referencia is None:
            data_referencia = date.today()
        
        # Se a vigência é no primeiro dia do mês, reajuste integral
        if data_vigencia.day == 1:
            return valor_base * (1 + percentual / 100)
        
        # Calcular dias proporcionais
        dias_no_mes = (data_vigencia.replace(month=data_vigencia.month % 12 + 1, day=1) 
                       if data_vigencia.month < 12 
                       else data_vigencia.replace(year=data_vigencia.year + 1, month=1, day=1))
        from datetime import timedelta
        dias_no_mes = (dias_no_mes - timedelta(days=1)).day
        
        dias_antes_vigencia = data_vigencia.day - 1
        dias_depois_vigencia = dias_no_mes - dias_antes_vigencia
        
        # Valor proporcional: dias antes com valor antigo + dias depois com valor reajustado
        valor_dias_antes = (valor_base / dias_no_mes) * dias_antes_vigencia
        valor_reajustado = valor_base * (1 + percentual / 100)
        valor_dias_depois = (valor_reajustado / dias_no_mes) * dias_depois_vigencia
        
        return valor_dias_antes + valor_dias_depois
    
    def calcular_reajuste_bolsista(
        self, 
        bolsista: Bolsista,
        percentual_custom: float = None,
        aplicar_proporcional: bool = True,
        data_referencia: date = None
    ) -> Dict:
        """
        Calcula o reajuste para um bolsista específico
        Retorna dict com valor_atual, valor_reajustado, percentual, justificativa
        """
        valor_atual = self.calcular_valor_bolsa(bolsista)
        
        if percentual_custom is not None:
            percentual = percentual_custom
            justificativa = f"Reajuste manual de {percentual}%"
        else:
            regra = self.buscar_regra_reajuste(bolsista.modalidade)
            if not regra:
                return {
                    'valor_atual': valor_atual,
                    'valor_reajustado': valor_atual,
                    'percentual': 0,
                    'justificativa': 'Sem regra de reajuste cadastrada'
                }
            
            percentual = regra.percentual_reajuste_anual
            justificativa = f"Regra normativa para {bolsista.modalidade}: {percentual}%"
            
            if regra.reajuste_proporcional and regra.vigencia_reajuste:
                if data_referencia and data_referencia < regra.vigencia_reajuste:
                    return {
                        'valor_atual': valor_atual,
                        'valor_reajustado': valor_atual,
                        'percentual': 0,
                        'justificativa': f'Vencimento da regra em {regra.vigencia_reajuste}'
                    }
                
                valor_reajustado = self.calcular_reajuste_proporcional(
                    valor_atual,
                    percentual,
                    regra.vigencia_reajuste,
                    data_referencia
                )
                return {
                    'valor_atual': valor_atual,
                    'valor_reajustado': valor_reajustado,
                    'percentual': percentual,
                    'justificativa': justificativa + ' (proporcional)'
                }
        
        valor_reajustado = valor_atual * (1 + percentual / 100)
        return {
            'valor_atual': valor_atual,
            'valor_reajustado': valor_reajustado,
            'percentual': percentual,
            'justificativa': justificativa
        }
    
    def validar_carga_horaria(self, bolsista_id: str, nova_carga: float, excluir_alocacao_id: str = None) -> Dict:
        """
        Valida se a carga horária total não excede o máximo permitido
        """
        query = self.db.query(Alocacao).filter(Alocacao.bolsista_id == bolsista_id)
        if excluir_alocacao_id:
            query = query.filter(Alocacao.id != excluir_alocacao_id)
        
        carga_atual = sum(a.carga_horaria_mensal or 0 for a in query.all())
        carga_total = carga_atual + nova_carga
        
        if carga_total > self.CARGA_HORARIA_MAXIMA:
            return {
                'valido': False,
                'carga_atual': carga_atual,
                'carga_total': carga_total,
                'mensagem': f'Carga horária total ({carga_total}h) excede máximo de {self.CARGA_HORARIA_MAXIMA}h'
            }
        
        return {
            'valido': True,
            'carga_atual': carga_atual,
            'carga_total': carga_total,
            'mensagem': 'OK'
        }
    
    def validar_orcamento_projeto(self, projeto_id: str, valor_nova_alocacao: float, excluir_alocacao_id: str = None) -> Dict:
        """
        Valida se o projeto tem saldo suficiente para nova alocação
        """
        projeto = self.db.query(Projeto).filter(Projeto.id == projeto_id).first()
        if not projeto:
            return {'valido': False, 'mensagem': 'Projeto não encontrado'}
        
        # Calcular valor total alocado atualmente
        query = self.db.query(Alocacao).filter(Alocacao.projeto_id == projeto_id)
        if excluir_alocacao_id:
            query = query.filter(Alocacao.id != excluir_alocacao_id)
        
        valor_alocado = sum(self.calcular_valor_alocacao(a) for a in query.all())
        valor_total = valor_alocado + valor_nova_alocacao
        
        if valor_total > projeto.orcamento_total:
            return {
                'valido': False,
                'orcamento_total': projeto.orcamento_total,
                'valor_alocado': valor_alocado,
                'valor_total': valor_total,
                'mensagem': f'Valor total (R$ {valor_total:,.2f}) excede orçamento (R$ {projeto.orcamento_total:,.2f})'
            }
        
        return {
            'valido': True,
            'orcamento_total': projeto.orcamento_total,
            'valor_alocado': valor_alocado,
            'valor_total': valor_total,
            'saldo_restante': projeto.orcamento_total - valor_total,
            'mensagem': 'OK'
        }
    
    def simular_reajuste_global(
        self,
        percentual_global: float = None,
        percentuais_por_modalidade: Dict[str, float] = None,
        percentuais_por_carreira: Dict[str, float] = None,
        filtro_modalidade: List[str] = None,
        filtro_carreira: List[str] = None
    ) -> Dict:
        """
        Simula o impacto de um reajuste global ou segmentado
        """
        query = self.db.query(Bolsista).filter(Bolsista.status == 'Ativo')
        
        resultados = []
        total_atual = 0
        total_reajustado = 0
        
        for bolsista in query.all():
            # Aplicar filtros
            if filtro_modalidade and bolsista.modalidade not in filtro_modalidade:
                continue
            if filtro_carreira and bolsista.carreira not in filtro_carreira:
                continue
            
            # Determinar percentual a aplicar
            percentual = None
            if percentuais_por_modalidade and bolsista.modalidade in percentuais_por_modalidade:
                percentual = percentuais_por_modalidade[bolsista.modalidade]
            elif percentuais_por_carreira and bolsista.carreira in percentuais_por_carreira:
                percentual = percentuais_por_carreira[bolsista.carreira]
            elif percentual_global is not None:
                percentual = percentual_global
            else:
                # Usar regra normativa padrão
                resultado = self.calcular_reajuste_bolsista(bolsista)
            if percentual is not None:
                resultado = self.calcular_reajuste_bolsista(bolsista, percentual)
            
            resultados.append({
                'bolsista_id': bolsista.id,
                'bolsista_nome': bolsista.nome,
                'carreira': bolsista.carreira,
                'funcao': bolsista.funcao,
                'nivel': bolsista.nivel,
                'modalidade': bolsista.modalidade,
                'valor_atual': resultado['valor_atual'],
                'valor_reajustado': resultado['valor_reajustado'],
                'diferenca': resultado['valor_reajustado'] - resultado['valor_atual']
            })
            
            total_atual += resultado['valor_atual']
            total_reajustado += resultado['valor_reajustado']
        
        impacto_mensal = total_reajustado - total_atual
        impacto_anual = impacto_mensal * 12
        
        return {
            'total_atual': total_atual,
            'total_reajustado': total_reajustado,
            'impacto_mensal': impacto_mensal,
            'impacto_anual': impacto_anual,
            'detalhes': resultados
        }
    
    def registrar_log_auditoria(
        self,
        tabela: str,
        registro_id: str,
        acao: str,
        dados_anteriores: dict,
        dados_novos: dict,
        justificativa: str,
        usuario: str = 'sistema'
    ):
        """Registra uma alteração no log de auditoria"""
        log = LogAuditoria(
            tabela=tabela,
            registro_id=registro_id,
            acao=acao,
            dados_anteriores=json.dumps(dados_anteriores, default=str) if dados_anteriores else None,
            dados_novos=json.dumps(dados_novos, default=str) if dados_novos else None,
            justificativa=justificativa,
            usuario=usuario
        )
        self.db.add(log)
        self.db.commit()
    
    def sugerir_reajustes_por_plano_carreira(self, plano_id: int, novo_custo_hora: float) -> List[Dict]:
        """
        Sugere reajustes para todos os bolsistas de um plano de carreira
        quando o custo hora base é alterado
        """
        plano = self.db.query(PlanoCarreira).filter(PlanoCarreira.id == plano_id).first()
        if not plano:
            return []
        
        bolsistas = self.db.query(Bolsista).filter(
            Bolsista.carreira == plano.carreira,
            Bolsista.funcao == plano.funcao,
            Bolsista.nivel == plano.nivel,
            Bolsista.status == 'Ativo'
        ).all()
        
        sugestoes = []
        percentual_variacao = ((novo_custo_hora - plano.custo_hora_base) / plano.custo_hora_base) * 100
        
        for bolsista in bolsistas:
            valor_atual = self.calcular_valor_bolsa(bolsista)
            novo_valor = novo_custo_hora * bolsista.carga_horaria_mensal
            
            sugestoes.append({
                'bolsista_id': bolsista.id,
                'bolsista_nome': bolsista.nome,
                'valor_atual': valor_atual,
                'novo_valor': novo_valor,
                'diferenca': novo_valor - valor_atual,
                'percentual_variacao': percentual_variacao
            })
        
        return sugestoes
