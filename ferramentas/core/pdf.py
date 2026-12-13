"""Operações com PDF."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader, PdfWriter

from . import Contexto, ErroFerramenta, caminho_livre


def interpretar_paginas(texto: str, total: int) -> list[int]:
    """Converte '1-3, 5, 8-' em índices de página (base zero)."""
    indices: list[int] = []
    for parte in texto.replace(";", ",").split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            if "-" in parte:
                inicio_txt, fim_txt = parte.split("-", 1)
                inicio = int(inicio_txt) if inicio_txt.strip() else 1
                fim = int(fim_txt) if fim_txt.strip() else total
            else:
                inicio = fim = int(parte)
        except ValueError:
            raise ErroFerramenta(f"Intervalo de páginas inválido: '{parte}'.") from None
        if not 1 <= inicio <= fim <= total:
            raise ErroFerramenta(
                f"Intervalo '{parte}' fora do documento (ele tem {total} página(s))."
            )
        indices.extend(range(inicio - 1, fim))
    if not indices:
        raise ErroFerramenta("Informe as páginas, por exemplo: 1-3, 5, 8-")
    return indices


def _abrir(arquivo: Path, senha: str = "") -> PdfReader:
    try:
        leitor = PdfReader(str(arquivo))
        if leitor.is_encrypted and not leitor.decrypt(senha):
            if senha:
                raise ErroFerramenta(f"Senha incorreta para '{arquivo.name}'.")
            raise ErroFerramenta(
                f"'{arquivo.name}' está protegido por senha. "
                "Use antes a operação 'Remover senha'."
            )
        return leitor
    except ErroFerramenta:
        raise
    except Exception as erro:
        raise ErroFerramenta(f"Não foi possível abrir '{arquivo.name}': {erro}") from erro


def _salvar(escritor: PdfWriter, saida: Path) -> Path:
    saida = caminho_livre(saida)
    with open(saida, "wb") as destino:
        escritor.write(destino)
    return saida


def juntar(arquivos: list[Path], pasta: Path, ctx: Contexto) -> list[Path]:
    if len(arquivos) < 2:
        raise ErroFerramenta("Adicione pelo menos dois PDFs para juntar.")
    escritor = PdfWriter()
    for indice, arquivo in enumerate(arquivos):
        ctx.verificar()
        ctx.progresso(indice, len(arquivos), f"Lendo {arquivo.name}…")
        escritor.append(_abrir(arquivo))
    ctx.progresso(0, 0, "Gravando…")
    return [_salvar(escritor, pasta / f"{arquivos[0].stem} - unido.pdf")]


def separar(arquivo: Path, pasta: Path, ctx: Contexto) -> list[Path]:
    """Grava cada página em um PDF próprio, dentro de uma subpasta."""
    leitor = _abrir(arquivo)
    destino = caminho_livre(pasta / f"{arquivo.stem} - páginas")
    destino.mkdir(parents=True)
    total = len(leitor.pages)
    digitos = len(str(total))
    saidas = []
    for indice, pagina in enumerate(leitor.pages):
        ctx.verificar()
        escritor = PdfWriter()
        escritor.add_page(pagina)
        nome = f"{arquivo.stem} - {str(indice + 1).zfill(digitos)}.pdf"
        saidas.append(_salvar(escritor, destino / nome))
    return saidas


def extrair(arquivo: Path, pasta: Path, paginas: str) -> Path:
    leitor = _abrir(arquivo)
    escritor = PdfWriter()
    for indice in interpretar_paginas(paginas, len(leitor.pages)):
        escritor.add_page(leitor.pages[indice])
    return _salvar(escritor, pasta / f"{arquivo.stem} - extraído.pdf")


def girar(arquivo: Path, pasta: Path, graus: int, paginas: str = "") -> Path:
    leitor = _abrir(arquivo)
    total = len(leitor.pages)
    alvo = set(interpretar_paginas(paginas, total)) if paginas.strip() else set(range(total))
    escritor = PdfWriter()
    for indice, pagina in enumerate(leitor.pages):
        nova = escritor.add_page(pagina)
        if indice in alvo:
            nova.rotate(graus)
    return _salvar(escritor, pasta / f"{arquivo.stem} - girado.pdf")


def comprimir(arquivo: Path, pasta: Path) -> Path:
    """Recompacta a estrutura interna do PDF (sem perda de qualidade)."""
    import pikepdf

    saida = caminho_livre(pasta / f"{arquivo.stem} - comprimido.pdf")
    try:
        with pikepdf.open(arquivo) as documento:
            documento.remove_unreferenced_resources()
            documento.save(
                saida,
                compress_streams=True,
                recompress_flate=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
            )
    except pikepdf.PasswordError:
        raise ErroFerramenta(
            f"'{arquivo.name}' está protegido por senha. Use antes 'Remover senha'."
        ) from None
    except pikepdf.PdfError as erro:
        saida.unlink(missing_ok=True)
        raise ErroFerramenta(f"Não foi possível comprimir '{arquivo.name}': {erro}") from erro
    return saida


def proteger(arquivo: Path, pasta: Path, senha: str) -> Path:
    if not senha:
        raise ErroFerramenta("Informe a senha.")
    escritor = PdfWriter()
    escritor.append(_abrir(arquivo))
    escritor.encrypt(senha, algorithm="AES-256")
    return _salvar(escritor, pasta / f"{arquivo.stem} - protegido.pdf")


def desproteger(arquivo: Path, pasta: Path, senha: str) -> Path:
    leitor = _abrir(arquivo, senha)
    escritor = PdfWriter()
    escritor.append(leitor)
    return _salvar(escritor, pasta / f"{arquivo.stem} - sem senha.pdf")
