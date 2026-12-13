"""Download de vídeos com yt-dlp."""

from __future__ import annotations

from pathlib import Path

from . import Cancelado, Contexto, ErroFerramenta
from .midia import ffmpeg

MODOS = [
    "Vídeo: melhor qualidade",
    "Vídeo: até 1080p",
    "Vídeo: até 720p",
    "Vídeo: até 480p",
    "Somente áudio (MP3)",
]
_ALTURAS = {1: 1080, 2: 720, 3: 480}


class _Silencioso:
    def debug(self, mensagem): ...
    def info(self, mensagem): ...
    def warning(self, mensagem): ...
    def error(self, mensagem): ...


def baixar(urls: list[str], pasta: Path, modo: int, ctx: Contexto) -> list[Path]:
    import yt_dlp
    from yt_dlp.utils import DownloadCancelled, DownloadError

    posicao = {"atual": 0}

    def gancho(dados: dict) -> None:
        if ctx.cancelado:
            raise DownloadCancelled()
        prefixo = f"[{posicao['atual'] + 1}/{len(urls)}] " if len(urls) > 1 else ""
        if dados.get("status") == "downloading":
            total = dados.get("total_bytes") or dados.get("total_bytes_estimate") or 0
            ctx.progresso(dados.get("downloaded_bytes") or 0, total, f"{prefixo}Baixando…")
        elif dados.get("status") == "finished":
            ctx.progresso(0, 0, f"{prefixo}Finalizando…")

    opcoes: dict = {
        "outtmpl": str(pasta / "%(title).150B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "windowsfilenames": True,
        "logger": _Silencioso(),
        "progress_hooks": [gancho],
        "ffmpeg_location": ffmpeg(),
    }
    if modo == 4:
        opcoes["format"] = "bestaudio/best"
        opcoes["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    else:
        altura = _ALTURAS.get(modo)
        opcoes["format"] = "bv*+ba/b"
        opcoes["format_sort"] = [f"res:{altura}" if altura else "res", "ext:mp4:m4a"]
        opcoes["merge_output_format"] = "mp4"

    saidas: list[Path] = []
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            for indice, url in enumerate(urls):
                ctx.verificar()
                posicao["atual"] = indice
                ctx.progresso(0, 0, f"Consultando {url}…")
                info = ydl.extract_info(url, download=True)
                for item in (info or {}).get("requested_downloads") or []:
                    if item.get("filepath"):
                        saidas.append(Path(item["filepath"]))
    except DownloadCancelled:
        raise Cancelado() from None
    except DownloadError as erro:
        mensagem = str(erro).replace("ERROR: ", "")
        raise ErroFerramenta(f"Não foi possível baixar:\n{mensagem}") from erro
    return saidas
