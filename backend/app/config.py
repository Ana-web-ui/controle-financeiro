import os
import secrets

from dotenv import load_dotenv

load_dotenv()

# Assina os tokens de login. Defina no arquivo backend/.env (veja .env.example).
# Sem ela, uma chave nova é criada a cada início, e quem estava logado precisa entrar de novo.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
ALGORITHM = "HS256"
