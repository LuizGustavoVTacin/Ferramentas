"""Conversão e tratamento de imagens."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from . import Contexto, ErroFerramenta, caminho_livre

try:  # suporte a HEIC/HEIF (fotos de iPhone)
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:  # pragma: no cover
    pass

# nome exibido -> (formato do Pillow, extensão)
FORMATOS = {
    "JPG": ("JPEG", ".jpg"),
    "PNG": ("PNG", ".png"),
    "WEBP": ("WEBP", ".webp"),
    "BMP": ("BMP", ".bmp"),
    "TIFF": ("TIFF", ".tiff"),
    "GIF": ("GIF", ".gif"),
    "ICO": ("ICO", ".ico"),
}

EXTENSOES = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".ico",
    ".heic", ".heif",
}


def _abrir(arquivo: Path) -> Image.Image:
    try:
        imagem = Image.open(arquivo)
        imagem.load()
    except (UnidentifiedImageError, OSError) as erro:
        raise ErroFerramenta(f"Não foi possível abrir '{arquivo.name}': {erro}") from erro
    return ImageOps.exif_transpose(imagem)


def _normalizar(imagem: Image.Image) -> Image.Image:
    """Garante um modo de cor aceito por todos os formatos de saída."""
    if imagem.mode in ("RGB", "RGBA", "L"):
        return imagem
    tem_alfa = "A" in imagem.mode or "transparency" in imagem.info
    return imagem.convert("RGBA" if tem_alfa else "RGB")


def _achatar(imagem: Image.Image) -> Image.Image:
    """Remove a transparência, colocando a imagem sobre fundo branco."""
    imagem = _normalizar(imagem)
    if imagem.mode != "RGBA":
        return imagem
    fundo = Image.new("RGB", imagem.size, "white")
    fundo.paste(imagem, mask=imagem.getchannel("A"))
    return fundo


def converter(
    arquivo: Path,
    pasta: Path,
    formato: str,
    qualidade: int = 85,
    largura_max: int = 0,
    remover_metadados: bool = False,
) -> Path:
    nome_pil, extensao = FORMATOS[formato]
    imagem = _abrir(arquivo)
    exif = imagem.getexif()

    if largura_max and imagem.width > largura_max:
        altura = max(1, round(imagem.height * largura_max / imagem.width))
        imagem = imagem.resize((largura_max, altura), Image.Resampling.LANCZOS)

    imagem = _achatar(imagem) if nome_pil in ("JPEG", "BMP") else _normalizar(imagem)

    opcoes: dict = {}
    if nome_pil in ("JPEG", "WEBP"):
        opcoes["quality"] = qualidade
    if nome_pil in ("JPEG", "PNG"):
        opcoes["optimize"] = True
    if not remover_metadados and nome_pil in ("JPEG", "PNG", "WEBP") and len(exif):
        opcoes["exif"] = exif

    saida = caminho_livre(pasta / f"{arquivo.stem}{extensao}")
    try:
        imagem.save(saida, nome_pil, **opcoes)
    except (OSError, ValueError) as erro:
        saida.unlink(missing_ok=True)
        raise ErroFerramenta(f"Não foi possível salvar '{saida.name}': {erro}") from erro
    return saida


def para_pdf(arquivos: list[Path], pasta: Path, ctx: Contexto) -> list[Path]:
    """Gera um único PDF com uma imagem por página."""
    paginas = []
    for indice, arquivo in enumerate(arquivos):
        ctx.verificar()
        ctx.progresso(indice, len(arquivos), f"Lendo {arquivo.name}…")
        paginas.append(_achatar(_abrir(arquivo)))
    ctx.progresso(0, 0, "Gravando…")
    saida = caminho_livre(pasta / f"{arquivos[0].stem} - imagens.pdf")
    paginas[0].save(saida, "PDF", save_all=True, append_images=paginas[1:])
    return [saida]
