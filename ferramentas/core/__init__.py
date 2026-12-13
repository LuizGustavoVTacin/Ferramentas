"""Lógica das ferramentas, sem dependência da interface gráfica."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable


class ErroFerramenta(Exception):
    """Erro esperado, com mensagem pronta para ser mostrada ao usuário."""


class Cancelado(Exception):
    """A tarefa foi cancelada pelo usuário."""


class Contexto:
    """Canal entre uma tarefa em execução e quem a iniciou."""

    def __init__(
        self,
        ao_progredir: Callable[[float, float, str], None] | None = None,
        esta_cancelado: Callable[[], bool] | None = None,
    ) -> None:
        self._ao_progredir = ao_progredir
        self._esta_cancelado = esta_cancelado

    def progresso(self, atual: float, total: float, mensagem: str = "") -> None:
        """Informa o andamento. total <= 0 significa duração desconhecida."""
        if self._ao_progredir:
            self._ao_progredir(atual, total, mensagem)

    @property
    def cancelado(self) -> bool:
        return bool(self._esta_cancelado and self._esta_cancelado())

    def verificar(self) -> None:
        if self.cancelado:
            raise Cancelado()


def caminho_livre(caminho: Path) -> Path:
    """Devolve o caminho, ou uma variação 'nome (2).ext' se ele já existir."""
    if not caminho.exists():
        return caminho
    numero = 2
    while True:
        candidato = caminho.with_name(f"{caminho.stem} ({numero}){caminho.suffix}")
        if not candidato.exists():
            return candidato
        numero += 1


def em_lote(
    arquivos: Iterable[Path],
    ctx: Contexto,
    funcao: Callable[[Path], Path | list[Path]],
) -> list[Path]:
    """Aplica a função a cada arquivo, informando o progresso."""
    arquivos = list(arquivos)
    resultados: list[Path] = []
    for indice, arquivo in enumerate(arquivos):
        ctx.verificar()
        ctx.progresso(indice, len(arquivos), f"Processando {arquivo.name}…")
        saida = funcao(arquivo)
        if isinstance(saida, list):
            resultados.extend(saida)
        else:
            resultados.append(saida)
    ctx.progresso(len(arquivos), len(arquivos), "")
    return resultados
