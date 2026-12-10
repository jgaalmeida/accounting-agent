"""Cria o LLM escolhido no .env (LLM_PROVIDER=anthropic ou openai)."""
import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

MODELOS_PADRAO = {
    "anthropic": "claude-opus-5-5",
    "openai": "gpt-6-luna",
}


def criar_llm(provider: str | None = None, modelo: str | None = None):
    load_dotenv()
    provider = (provider or os.getenv("LLM_PROVIDER", "anthropic")).strip().lower()
    if provider not in MODELOS_PADRAO:
        raise ValueError(f"LLM_PROVIDER inválido: '{provider}'. Use 'anthropic' ou 'openai'.")
    modelo = modelo or os.getenv("LLM_MODEL") or MODELOS_PADRAO[provider]

    if provider == "anthropic":
        # O Opus 5.5 sempre "pensa" antes de responder: deixe espaço em max_tokens.
        return init_chat_model(modelo, model_provider="anthropic", max_tokens=16000)
    return init_chat_model(modelo, model_provider="openai")


def descrever_llm(llm) -> str:
    nome = getattr(llm, "model", None) or getattr(llm, "model_name", None) or type(llm).__name__
    return str(nome)
