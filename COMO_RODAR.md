# Sistema D6 - Gestão de Bolsas e Reajuste Automatizado

## 📁 Localização do Projeto
```
/home/vboxuser/.openclaw/workspace/d6-gestao-bolsas/
```

## 🚀 Como Executar

### Opção 1: Script automático
```bash
cd /home/vboxuser/.openclaw/workspace/d6-gestao-bolsas
./start.sh
```

### Opção 2: Manual
```bash
cd /home/vboxuser/.openclaw/workspace/d6-gestao-bolsas/backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### Acessar:
- **Interface Web:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

## 📊 Dados Iniciais Carregados
- **421 bolsistas** (324 ativos)
- **30 projetos** (25 ativos)
- **903 alocações**
- **36 planos de carreira**
- **4 regras normativas**

Dados importados automaticamente de:
```
/home/vboxuser/.openclaw/workspace/d6-gestao-bolsas/dados_iniciais.json
```

## 🗄️ Banco de Dados
- **Tipo:** SQLite
- **Arquivo:** `/home/vboxuser/.openclaw/workspace/d6-gestao-bolsas/backend/gestao_bolsas.db`
- **Reset:** Delete o arquivo .db e reinicie o servidor para recarregar dados

## 🔧 Estrutura do Projeto

```
d6-gestao-bolsas/
├── backend/
│   ├── main.py          # API FastAPI
│   ├── models.py        # Modelos SQLAlchemy
│   ├── schemas.py       # Schemas Pydantic
│   ├── database.py      # Configuração SQLite
│   ├── calculator.py    # Motor de cálculo
│   └── gestao_bolsas.db # Banco de dados
├── frontend/
│   ├── index.html       # Interface web
│   └── app.js           # JavaScript
├── dados_iniciais.json  # Dados extraídos
├── requirements.txt     # Dependências Python
├── start.sh            # Script de inicialização
└── README.md           # Documentação
```

## 🎯 Funcionalidades

### 1. Dashboard
- Estatísticas gerais
- Bolsistas e projetos ativos
- Orçamento total e valor alocado
- Próximos reajustes

### 2. Bolsistas
- Cadastro completo
- Cálculo automático de valor da bolsa
- Filtro por status/modalidade

### 3. Plano de Carreira
- Custo hora base por carreira/função/nível
- Valor máximo para 160h calculado automaticamente

### 4. Regras Normativas
- Percentual de reajuste por modalidade
- Data de vigência
- Reajuste proporcional

### 5. Projetos
- Orçamento e saldo disponível
- Status de acompanhamento
- Fonte de recurso

### 6. Alocações
- Vínculo bolsista-projeto
- **Validação automática de teto (160h)**
- **Validação automática de orçamento**

### 7. Simulador de Reajuste
- Simulação antes de aplicar
- Filtros por modalidade e carreira
- Impacto mensal e anual

### 8. Painel de Pagamentos
- Cálculo individual por bolsista
- Valor atual vs reajustado
- Confirmação com log de auditoria

## 🛠️ Dependências Instaladas
```
fastapi==0.133.1
uvicorn==0.41.0
sqlalchemy==2.0.47
pydantic==2.12.5
python-multipart==0.0.22
```

## 🌐 Acesso Externo

### Port Forwarding no VirtualBox:
1. Configurações → Rede → Avançado → Port Forwarding
2. Adicionar regra:
   - Host Port: 8000
   - Guest Port: 8000
3. Acessar: `http://[IP-DO-HOST]:8000`

## 📝 Logs
```bash
tail -f /tmp/d6-server.log
```

## 🛑 Parar o Servidor
```bash
pkill -f uvicorn
```

## 🔄 Atualizar Dados

Os dados são carregados automaticamente na primeira execução. Para recarregar:

1. Pare o servidor
2. Delete o banco: `rm backend/gestao_bolsas.db`
3. Reinicie o servidor

## 📞 Suporte

**Criado em:** 27/02/2026
**Projeto:** Hackathon Edge - Desafio 06
**Tecnologias:** Python 3.12, FastAPI, SQLite, HTML/JS
