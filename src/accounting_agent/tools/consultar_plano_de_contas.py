"""Ferramenta 1: busca contas no plano de contas (SQLite)."""
from langchain_core.tools import tool

from accounting_agent.db import conectar


@tool
def consultar_plano_de_contas(termo: str = "") -> str:
    """Busca contas do plano de contas pelo nome (ex.: 'aluguel', 'banco').
    Com termo vazio, devolve o plano de contas inteiro.
    Devolve uma linha por conta no formato 'codigo | nome | grupo'."""
    with conectar() as con:
        linhas = con.execute(
            "SELECT codigo, nome, grupo FROM contas WHERE nome LIKE ? ORDER BY codigo",
            (f"%{termo.strip()}%",),
        ).fetchall()
    if not linhas:
        return f"Nenhuma conta encontrada para '{termo}'. Tente outro termo ou um termo vazio para ver todas."
    return "\n".join(f"{l['codigo']} | {l['nome']} | {l['grupo']}" for l in linhas)
