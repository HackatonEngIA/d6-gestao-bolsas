#!/bin/bash

echo "==========================================="
echo "  Sistema de Gestão de Bolsas - Módulo D6"
echo "==========================================="
echo ""

# Verificar Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 não encontrado"
    exit 1
fi

echo "✓ Python3 encontrado"

# Instalar dependências
echo ""
echo "Instalando dependências..."
pip3 install -r requirements.txt --quiet 2>/dev/null || python3 -m pip install -r requirements.txt --quiet 2>/dev/null || {
    echo "❌ Erro ao instalar dependências"
    echo "Tente manualmente: pip install fastapi uvicorn sqlalchemy pydantic"
    exit 1
}

echo "✓ Dependências instaladas"

# Iniciar servidor
echo ""
echo "Iniciando servidor..."
echo ""
echo "📊 Dashboard:    http://localhost:8000"
echo "📚 API Docs:     http://localhost:8000/docs"
echo ""
echo "Pressione Ctrl+C para parar"
echo "==========================================="

cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
