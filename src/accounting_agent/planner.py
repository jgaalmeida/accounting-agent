"""Etapa de planejamento: o LLM gera um plano antes de qualquer ação."""
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

log = logging.getLogger("accounting_agent")

PROMPT_PLANNER = """Você é o planejador do AccountingAgent, um assistente contábil.
Recebe uma operação contábil em texto livre e escreve o plano para lançá-la
em partidas dobradas. Ainda não execute nada: só planeje.

Ferramentas que o executor terá:
- consultar_plano_de_contas(termo): busca contas pelo nome no plano de contas.
- registrar_lancamento(debitos, creditos, historico, justificativa): valida e grava.

Regras:
- Não invente códigos de conta: o plano deve prever a consulta ao plano de contas.
- Etapas curtas, em ordem, cada uma com um objetivo verificável.
- Inclua o que fazer se uma etapa falhar."""


class Etapa(BaseModel):
    numero: int
    descricao: str = Field(description="O que fazer nesta etapa")
    ferramenta: str | None = Field(description="Ferramenta usada, ou null se for só raciocínio")


class Plano(BaseModel):
    resumo_operacao: str = Field(description="A operação em uma frase: natureza, valor e meio de pagamento")
    etapas: list[Etapa]
    se_falhar: str = Field(description="Como reagir se uma etapa falhar")


def gerar_plano(llm, operacao: str) -> Plano:
    # method="json_schema" usa structured outputs nativo (funciona no Claude e na OpenAI)
    planejador = llm.with_structured_output(Plano, method="json_schema")
    plano = planejador.invoke([SystemMessage(PROMPT_PLANNER), HumanMessage(operacao)])
    log.info("PLANO GERADO: %s", plano.resumo_operacao)
    for e in plano.etapas:
        log.info("  %d. %s%s", e.numero, e.descricao, f"  [tool: {e.ferramenta}]" if e.ferramenta else "")
    log.info("  Se falhar: %s", plano.se_falhar)
    return plano


def plano_em_texto(plano: Plano) -> str:
    linhas = [f"{e.numero}. {e.descricao}" for e in plano.etapas]
    return "\n".join(linhas) + f"\nSe falhar: {plano.se_falhar}"
