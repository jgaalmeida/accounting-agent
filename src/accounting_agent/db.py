"""Acesso ao banco SQLite do plano de contas."""
import os
import sqlite3
from pathlib import Path

# src/accounting_agent/db.py -> parents[2] é a raiz do projeto
RAIZ = Path(__file__).resolve().parents[2]
DB_PADRAO = RAIZ / "data" / "plano_contas.db"


def caminho_db() -> Path:
    """Permite trocar o banco por variável de ambiente (útil em testes)."""
    return Path(os.getenv("ACCOUNTING_DB", DB_PADRAO))


def conectar() -> sqlite3.Connection:
    db = caminho_db()
    if not db.exists():
        raise FileNotFoundError(
            f"Banco não encontrado em {db}. Rode o notebook 01_plano_de_contas primeiro."
        )
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    return con
