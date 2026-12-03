import streamlit as st
from database.connection import fetch_one


def get_current_user():
    return getattr(st, "user", None)


def registrar_acesso_usuario(email: str, nome: str) -> dict:
    query = """
        INSERT INTO usuarios (email, nome, ultimo_acesso)
        VALUES (%s, %s, NOW())
        ON CONFLICT (email)
        DO UPDATE SET
            nome = EXCLUDED.nome,
            ultimo_acesso = NOW()
        RETURNING id, email, nome, perfil, ultimo_acesso;
    """
    return fetch_one(query, (email, nome), commit=True)