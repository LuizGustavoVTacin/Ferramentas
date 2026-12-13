"""Busca de arquivos por tipo e nome dentro de uma pasta."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import Contexto, ErroFerramenta


@dataclass(frozen=True)
class Achado:
    caminho: Path
    tamanho: int
    modificado: float


def interpretar_extensoes(texto: str) -> set[str]:
    """Converte 'heic, .HEIF *.jpg' em {'.heic', '.heif', '.jpg'}. Vazio = todos."""
    extensoes = set()
    for parte in re.split(r"[,;\s]+", texto.strip()):
        parte = parte.lower().lstrip("*").lstrip(".")
        if parte:
            extensoes.add("." + parte)
    return extensoes


def buscar(
    pasta: Path,
    extensoes: set[str],
    subpastas: bool,
    nome_contem: str,
    ctx: Contexto,
) -> list[Achado]:
    """Lista os arquivos da pasta que têm uma das extensões e o trecho no nome.

    Pastas sem permissão de leitura são ignoradas.
    """
    if not pasta.is_dir():
        raise ErroFerramenta(f"Pasta não encontrada: {pasta}")
    trecho = nome_contem.strip().lower()
    achados: list[Achado] = []
    pendentes = [str(pasta)]
    visitadas = 0
    while pendentes:
        ctx.verificar()
        atual = pendentes.pop()
        visitadas += 1
        if visitadas % 50 == 0:
            ctx.progresso(0, 0, f"Buscando… {len(achados)} encontrado(s), {visitadas} pastas lidas")
        try:
            with os.scandir(atual) as entradas:
                for entrada in entradas:
                    try:
                        if entrada.is_dir(follow_symlinks=False):
                            if subpastas:
                                pendentes.append(entrada.path)
                            continue
                        if not entrada.is_file():
                            continue
                        nome = entrada.name.lower()
                        if extensoes and os.path.splitext(nome)[1] not in extensoes:
                            continue
                        if trecho and trecho not in nome:
                            continue
                        info = entrada.stat()
                        achados.append(Achado(Path(entrada.path), info.st_size, info.st_mtime))
                    except OSError:
                        continue
        except OSError:
            continue
    achados.sort(key=lambda a: str(a.caminho).lower())
    return achados
