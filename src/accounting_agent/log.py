"""Log na tela e em arquivo (logs/execucao_<data>.log): é a evidência de execução."""
import logging
from datetime import datetime

from accounting_agent.db import RAIZ


def configurar_log(nome_execucao: str = "execucao") -> tuple[logging.Logger, str]:
    pasta = RAIZ / "logs"
    pasta.mkdir(exist_ok=True)
    arquivo = pasta / f"{nome_execucao}_{datetime.now():%Y%m%d_%H%M%S}.log"

    logger = logging.getLogger("accounting_agent")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for h in list(logger.handlers):  # evita log duplicado ao rodar a célula de novo
        logger.removeHandler(h)
        h.close()

    formato = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%H:%M:%S")
    for handler in (logging.StreamHandler(), logging.FileHandler(arquivo, encoding="utf-8")):
        handler.setFormatter(formato)
        logger.addHandler(handler)
    return logger, str(arquivo)
