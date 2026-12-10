"""AccountingAgent 0.4: planeja, executa com ferramentas num loop e valida."""
import json
import logging
from dataclasses import dataclass, field

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from accounting_agent.planner import Plano, gerar_plano, plano_em_texto
from accounting_agent.tools import TOOLS
from accounting_agent.validacao import validar_lancamento

log = logging.getLogger("accounting_agent")

MAX_ITERACOES = 8
MAX_ERROS_SEGUIDOS = 3

PROMPT_EXECUTOR = """Você é o AccountingAgent, assistente contábil.
Execute o plano abaixo usando as ferramentas, uma etapa de cada vez.

Regras:
1. Use somente códigos de conta devolvidos por consultar_plano_de_contas. Nunca invente códigos.
2. Registre exatamente um lançamento em partidas dobradas, com registrar_lancamento.
3. Se uma ferramenta devolver erro, leia a mensagem, ajuste (consulte de novo, corrija
   contas ou valores) e tente outra vez. Se não houver como resolver, explique o motivo.
4. Depois de registrar, responda em texto com: débito, crédito, valor, histórico e
   uma justificativa curta. Não chame mais ferramentas.

PLANO:
{plano}"""


@dataclass
class Resultado:
    status: str                      # concluido | limite_de_iteracoes | erros_repetidos | sem_lancamento
    mensagem: str
    plano: Plano | None = None
    lancamento: dict | None = None
    iteracoes: int = 0
    chamadas: list = field(default_factory=list)


def _executar_ferramenta(nome: str, args: dict, ja_registrado: bool):
    ferramentas = {t.name: t for t in TOOLS}
    if nome not in ferramentas:
        raise ValueError(f"ferramenta desconhecida: {nome}")
    if nome == "registrar_lancamento" and ja_registrado:
        raise ValueError("o lançamento já foi registrado; não registre de novo, apenas finalize")
    return ferramentas[nome].invoke(args)


def executar_agente(llm, operacao: str, max_iteracoes: int = MAX_ITERACOES,
                    max_erros: int = MAX_ERROS_SEGUIDOS) -> Resultado:
    log.info("OPERAÇÃO: %s", operacao)

    # 1. Planejar antes de agir
    try:
        plano = gerar_plano(llm, operacao)
    except Exception as e:
        log.error("Falha ao gerar o plano: %s", e)
        return Resultado("erro_planejamento", f"Não consegui gerar o plano: {e}")

    # 2. Executar o plano num loop com ferramentas
    llm_com_tools = llm.bind_tools(TOOLS)
    mensagens = [SystemMessage(PROMPT_EXECUTOR.format(plano=plano_em_texto(plano))), HumanMessage(operacao)]
    resultado = Resultado("sem_lancamento", "", plano=plano)
    erros_seguidos = 0

    for iteracao in range(1, max_iteracoes + 1):
        resultado.iteracoes = iteracao
        resposta = llm_com_tools.invoke(mensagens)
        mensagens.append(resposta)

        # Critério de encerramento: o LLM respondeu sem pedir ferramenta
        if not resposta.tool_calls:
            texto = resposta.text.strip()
            log.info("[iteração %d] RESPOSTA FINAL DO LLM: %s", iteracao, texto)
            if resultado.lancamento:
                resultado.status, resultado.mensagem = "concluido", texto
            else:
                resultado.mensagem = "O agente encerrou sem registrar lançamento. " + texto
            break

        for chamada in resposta.tool_calls:
            nome, args = chamada["name"], chamada["args"]
            log.info("[iteração %d] TOOL CALL %s(%s)", iteracao, nome, json.dumps(args, ensure_ascii=False))
            try:
                saida = _executar_ferramenta(nome, args, resultado.lancamento is not None)
                erros_seguidos = 0
                log.info("[iteração %d]   -> %s", iteracao, saida)
                if nome == "registrar_lancamento":
                    resultado.lancamento = args
            except Exception as e:
                erros_seguidos += 1
                saida = f"ERRO: {e}"
                log.warning("[iteração %d]   -> %s (erros seguidos: %d)", iteracao, saida, erros_seguidos)
            resultado.chamadas.append({"iteracao": iteracao, "ferramenta": nome, "args": args, "saida": str(saida)})
            mensagens.append(ToolMessage(str(saida), tool_call_id=chamada["id"]))

        if erros_seguidos >= max_erros:
            resultado.status = "erros_repetidos"
            resultado.mensagem = f"Encerrado após {erros_seguidos} erros seguidos. Último: {saida}"
            break
    else:
        resultado.status = "limite_de_iteracoes"
        resultado.mensagem = f"Encerrado: limite de {max_iteracoes} iterações atingido."

    # 3. Validação determinística final do que foi gravado (não do texto do LLM)
    if resultado.lancamento:
        erros = validar_lancamento(resultado.lancamento["debitos"], resultado.lancamento["creditos"])
        if erros:
            resultado.status, resultado.mensagem = "invalido", "; ".join(erros)

    nivel = logging.INFO if resultado.status == "concluido" else logging.WARNING
    log.log(nivel, "STATUS FINAL: %s após %d iteração(ões)", resultado.status, resultado.iteracoes)
    if resultado.lancamento:
        log.info("LANÇAMENTO VALIDADO: %s", json.dumps(resultado.lancamento, ensure_ascii=False))
    return resultado
