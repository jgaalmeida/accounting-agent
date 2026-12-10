"""Validação determinística do lançamento: nada de LLM aqui."""
from accounting_agent.db import conectar


def contas_existentes(codigos: list[str]) -> set[str]:
    with conectar() as con:
        marcadores = ",".join("?" for _ in codigos)
        linhas = con.execute(
            f"SELECT codigo FROM contas WHERE codigo IN ({marcadores})", codigos
        ).fetchall()
    return {linha["codigo"] for linha in linhas}


def validar_lancamento(debitos: list[dict], creditos: list[dict]) -> list[str]:
    """Devolve a lista de erros. Lista vazia significa lançamento válido."""
    erros = []
    if not debitos or not creditos:
        erros.append("o lançamento precisa de pelo menos um débito e um crédito")
        return erros

    partidas = debitos + creditos
    for p in partidas:
        if p["valor"] <= 0:
            erros.append(f"valor inválido na conta {p['conta']}: {p['valor']}")

    codigos = sorted({p["conta"] for p in partidas})
    faltando = set(codigos) - contas_existentes(codigos)
    for codigo in sorted(faltando):
        erros.append(f"conta inexistente no plano de contas: {codigo}")

    # Compara em centavos para evitar erro de arredondamento de float
    total_d = sum(round(p["valor"] * 100) for p in debitos)
    total_c = sum(round(p["valor"] * 100) for p in creditos)
    if total_d != total_c:
        erros.append(f"débitos ({total_d / 100:.2f}) diferentes de créditos ({total_c / 100:.2f})")

    return erros
