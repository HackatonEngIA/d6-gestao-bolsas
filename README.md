# Sistema de Gestão de Bolsas - Módulo D6

Sistema de automação de reajuste de bolsas desenvolvido para o Hackathon Edge.

## 🚀 Início Rápido

```bash
# Dar permissão de execução
chmod +x start.sh

# Iniciar o sistema
./start.sh
```

Acesse: **http://localhost:8000**

## 📦 Estrutura

```
d6-gestao-bolsas/
├── backend/
│   ├── main.py          # API FastAPI
│   ├── models.py        # Modelos SQLAlchemy
│   ├── schemas.py       # Schemas Pydantic
│   ├── database.py      # Configuração do banco
│   └── calculator.py    # Motor de cálculo de reajustes
├── frontend/
│   ├── index.html       # Interface web
│   └── app.js           # JavaScript da aplicação
├── dados_iniciais.json  # Dados extraídos da planilha
├── requirements.txt     # Dependências Python
└── start.sh            # Script de inicialização
```

## 🎯 Funcionalidades

### Dashboard
- Visão geral dos bolsistas e projetos ativos
- Orçamento total e valor alocado
- Próximos reajustes programados

### Gestão de Bolsistas
- Cadastro completo com modalidade, carreira, função e nível
- Cálculo automático do valor da bolsa
- Controle de status (Ativo/Encerrado)

### Plano de Carreira
- Definição de custo hora base por carreira/função/nível
- Cálculo automático do valor máximo para 160h

### Regras Normativas
- Configuração de reajuste por modalidade
- Percentual de reajuste anual
- Data de vigência e reajuste proporcional

### Projetos
- Cadastro com fonte de recurso e centro de custo
- Controle de orçamento e saldo disponível
- Status de acompanhamento

### Alocações
- Vínculo de bolsistas a projetos
- Carga horária específica por alocação
- **Validação automática de teto (160h)**
- **Validação automática de orçamento do projeto**

### Simulador de Reajuste
- Simulação de impacto financeiro antes de aplicar
- Filtros por modalidade e carreira
- Visualização do impacto mensal e anual

### Painel de Pagamentos
- Cálculo individual por bolsista
- Valor atual vs valor reajustado
- Confirmação de pagamentos com log de auditoria

## ⚙️ Motor de Cálculo

### Cálculo da Bolsa
```
Valor Bolsa = Custo Hora Base × Carga Horária Mensal
```

### Reajuste Proporcional
Quando a vigência do reajuste entra no meio do mês:
```
Valor Proporcional = (Dias_Antes / Dias_Mês × Valor_Atual) + (Dias_Depois / Dias_Mês × Valor_Reajustado)
```

### Validações Automáticas
- **Carga horária máxima:** 160h/mês por bolsista
- **Orçamento do projeto:** Bloqueia alocações que excedam o orçamento

## 📊 Dados Iniciais

Os dados foram extraídos da planilha oficial:
- **421 bolsistas**
- **30 projetos**
- **903 alocações**
- **36 planos de carreira**
- **4 regras normativas**

## 🔌 API Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | /api/dashboard | Estatísticas do dashboard |
| GET/POST | /api/bolsistas | Listar/criar bolsistas |
| GET/POST | /api/plano-carreira | Listar/criar planos de carreira |
| GET/POST | /api/regras-normativas | Listar/criar regras |
| GET/POST | /api/projetos | Listar/criar projetos |
| GET/POST | /api/alocacoes | Listar/criar alocações |
| POST | /api/simulador | Simular reajuste |
| GET | /api/pagamentos/bolsista/{id} | Calcular pagamento |
| POST | /api/pagamentos/confirmar | Confirmar pagamento |

Documentação completa: http://localhost:8000/docs

## 🛡️ Auditoria

Todas as alterações são registradas na tabela `log_auditoria`:
- Tabela e registro afetado
- Dados anteriores e novos
- Justificativa da alteração
- Data/hora e usuário

## 💻 Requisitos

- Python 3.8+
- Navegador moderno

## 📝 Licença

Projeto desenvolvido para o Hackathon Edge - Desafio 06
