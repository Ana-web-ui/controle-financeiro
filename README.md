# Controle Financeiro

Aplicação full-stack para registrar gastos por mensagem. A pessoa escreve "mercado 50" no chat, e o sistema identifica o valor e a categoria, atualiza o saldo e mostra tudo em um painel com gráficos.

![Painel com saldo inicial, saldo atual e gráfico de despesas por categoria](docs/painel.png)

## O que já funciona

- Cadastro e login, com senha criptografada e sessão por token (JWT) renovada automaticamente
- Chat que pede o saldo inicial e as categorias e depois registra os gastos
- Painel com saldo e gráfico de pizza ou de barras por categoria

## Tecnologias

- **Front-end:** React, Vite, Tailwind CSS, React Router e Recharts
- **Back-end:** Python, FastAPI, SQLAlchemy e SQLite

## Como rodar

Você precisa de Python 3.10 ou mais novo e Node.js 20.19 ou mais novo.

### 1. API

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # no Linux ou Mac: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A API abre em http://127.0.0.1:8000, e a documentação das rotas fica em http://127.0.0.1:8000/docs. O banco `finance.db` é criado sozinho no primeiro uso.

Para o login continuar valendo depois de reiniciar a API, copie `.env.example` para `.env` e preencha a `SECRET_KEY`.

### 2. Interface

Em outro terminal:

```bash
cd frontend/controle-financeiro
npm install
npm run dev
```

Abra http://localhost:5173 e crie uma conta.

## Rotas da API

| Método | Rota | O que faz |
| --- | --- | --- |
| POST | `/auth/register` | Cria a conta |
| POST | `/auth/login` | Entra e devolve os tokens |
| POST | `/auth/refresh` | Renova o token de acesso |
| POST | `/auth/logout` | Encerra a sessão |
| GET | `/auth/me` | Mostra os dados da conta |
| POST | `/chat/` | Configura a conta e registra gastos |
| GET | `/dashboard/` | Devolve saldo e gastos por categoria |

## Próximos passos

- Registrar receitas, além de gastos
- Página de relatórios
- Publicar a API para usar o site online
