"""Exceções de domínio.

A interface mostra a mensagem destas exceções diretamente ao vendedor,
então elas devem ser escritas em português claro, sem jargão técnico.
"""


class ErroSistema(Exception):
    """Base de todos os erros esperados do sistema."""


class ValidacaoError(ErroSistema):
    """Um dado informado é inválido (campo vazio, valor negativo, data errada)."""


class NaoEncontradoError(ErroSistema):
    """O registro pedido não existe."""


class RegraNegocioError(ErroSistema):
    """A operação viola uma regra de negócio (RN01 a RN12)."""


class EstoqueInsuficienteError(RegraNegocioError):
    """Não há estoque suficiente para concluir a operação (RN01, RN02)."""
