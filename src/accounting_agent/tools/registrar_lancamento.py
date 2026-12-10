"""Ferramenta 2: valida e registra um lançamento em partidas dobradas."""
import json

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from accounting_agent.db import conectar
from accounting_agent.validacao import validar_lancamento


class Partida(BaseModel):
    conta: str = Field(description="Código da conta no plano de contas, ex.: '4.1.2'")
    valor: float = Field(description="Valor em reais, maior que zero")


class ErroLancamento(Exception):
    """O lançamento não passou na validação determinística."""


@tool
def registrar_lancamento(
    debitos: list[Partida],
    creditos: list[Partida],
    historico: str,
    justificativa: str,
) -> str:
    """Registra um lançamento contábil em partidas dobradas.
    Use apenas códigos devolvidos por consultar_plano_de_contas.
    O total dos débitos deve ser igual ao total dos créditos."""
    deb = [p.model_dump() if isinstance(p, BaseModel) else dict(p) for p in debitos]
    cre = [p.model_dump() if isinstance(p, BaseModel) else dict(p) for p in creditos]

    erros = validar_lancamento(deb, cre)
    if erros:
        raise ErroLancamento("; ".join(erros))

    with conectar() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS lancamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP,
            debitos TEXT NOT NULL, creditos TEXT NOT NULL,
            historico TEXT NOT NULL, justificativa TEXT NOT NULL)""")
        cur = con.execute(
            "INSERT INTO lancamentos (debitos, creditos, historico, justificativa) VALUES (?, ?, ?, ?)",
            (json.dumps(deb), json.dumps(cre), historico, justificativa),
        )
    return f"Lançamento {cur.lastrowid} registrado e validado (débitos = créditos, contas existentes)."
