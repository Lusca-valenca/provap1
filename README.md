## Instalação rápida
# Navegue para a pasta do projeto
cd "Prova p1 Fabricio Bd"

# Crie e ative o ambiente virtual
python -m venv venv

# Windows
venv\Scripts\Activate

# Instale as dependências
pip install -r requirements.txt

## Configurar as variaveis do projeto
# MongoDB Atlas (obrigatório)
MONGO_URL=mongodb+srv://usuario:senha@cluster.mongodb.net/
MONGO_DB=chatdb

# Redis (opcional - funciona sem)
REDIS_URL=redis://localhost:6379
REDIS_PASSWORD=

# App
DEBUG=true
HOST=0.0.0.0
PORT=8000

## Executar a aplicação
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000


