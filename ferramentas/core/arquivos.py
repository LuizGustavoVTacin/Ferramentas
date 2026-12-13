"""Compactação e extração de arquivos."""

from __future__ import annotations

import shutil
import tarfile
import zipfile
from pathlib import Path

from . import Cancelado, Contexto, ErroFerramenta, caminho_livre

SUFIXOS_TAR = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz")
EXTENSOES_EXTRAIR = {".zip", ".7z", ".tar", ".gz", ".tgz", ".bz2", ".tbz2", ".xz", ".txz"}


def _listar(itens: list[Path]) -> list[tuple[Path, str]]:
    """Devolve (arquivo, nome dentro do pacote) para arquivos e pastas."""
    entradas: list[tuple[Path, str]] = []
    for item in itens:
        if item.is_dir():
            for caminho in sorted(item.rglob("*")):
                if caminho.is_file():
                    entradas.append((caminho, caminho.relative_to(item.parent).as_posix()))
        elif item.is_file():
            entradas.append((item, item.name))
    return entradas


def compactar(
    itens: list[Path], pasta: Path, nome: str, formato: str, senha: str, ctx: Contexto
) -> list[Path]:
    """Cria um .zip ou .7z com os arquivos e pastas informados."""
    entradas = _listar(itens)
    if not entradas:
        raise ErroFerramenta("Não há arquivos para compactar.")
    if senha and formato != "7z":
        raise ErroFerramenta("Senha só é suportada no formato 7z.")

    saida = caminho_livre(pasta / f"{nome}.{formato}")
    total = len(entradas)
    try:
        if formato == "zip":
            with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as pacote:
                for indice, (caminho, interno) in enumerate(entradas):
                    ctx.verificar()
                    ctx.progresso(indice, total, f"Compactando {caminho.name}…")
                    pacote.write(caminho, interno)
        else:
            import py7zr

            with py7zr.SevenZipFile(saida, "w", password=senha or None) as pacote:
                for indice, (caminho, interno) in enumerate(entradas):
                    ctx.verificar()
                    ctx.progresso(indice, total, f"Compactando {caminho.name}…")
                    pacote.write(caminho, interno)
    except BaseException:
        saida.unlink(missing_ok=True)
        raise
    return [saida]


def _nome_base(arquivo: Path) -> str:
    nome = arquivo.name
    for sufixo in SUFIXOS_TAR:
        if nome.lower().endswith(sufixo):
            return nome[: -len(sufixo)]
    return arquivo.stem


def extrair(arquivo: Path, pasta: Path, senha: str, ctx: Contexto) -> Path:
    """Extrai o pacote para uma subpasta com o nome dele."""
    nome = arquivo.name.lower()
    destino = caminho_livre(pasta / _nome_base(arquivo))
    ctx.progresso(0, 0, f"Extraindo {arquivo.name}…")
    try:
        if nome.endswith(".zip"):
            with zipfile.ZipFile(arquivo) as pacote:
                pacote.extractall(destino, pwd=senha.encode() if senha else None)
        elif nome.endswith(".7z"):
            import py7zr

            with py7zr.SevenZipFile(arquivo, "r", password=senha or None) as pacote:
                pacote.extractall(destino)
        elif nome.endswith(SUFIXOS_TAR):
            with tarfile.open(arquivo) as pacote:
                pacote.extractall(destino, filter="data")
        else:
            raise ErroFerramenta(
                f"Formato não suportado: '{arquivo.name}'. Use ZIP, 7z ou TAR."
            )
    except (ErroFerramenta, Cancelado):
        raise
    except Exception as erro:
        # destino foi criado por esta chamada: remove o que ficou pela metade
        shutil.rmtree(destino, ignore_errors=True)
        motivo = str(erro) or type(erro).__name__
        if "password" in motivo.lower():
            motivo = "senha ausente ou incorreta."
        elif senha:
            motivo = "senha incorreta ou arquivo corrompido."
        raise ErroFerramenta(f"Não foi possível extrair '{arquivo.name}': {motivo}") from erro
    return destino
