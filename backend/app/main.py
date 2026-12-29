from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import atualizar_banco, engine
from .models import Base
from .routes import chat, user_routes, dashboard, transactions


Base.metadata.create_all(bind=engine)
atualizar_banco()

app = FastAPI()

# 🔥 CORS PRIMEIRO
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔥 Depois as rotas
app.include_router(chat.router)
app.include_router(user_routes.router)
app.include_router(dashboard.router)
app.include_router(transactions.router)
