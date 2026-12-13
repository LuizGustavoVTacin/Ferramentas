"""Conversão de áudio e vídeo com FFmpeg."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

from . import Cancelado, Contexto, ErroFerramenta, caminho_livre

FORMATOS_VIDEO = ["mp4", "mkv", "webm", "gif"]
FORMATOS_AUDIO = ["mp3", "m4a", "wav", "flac", "ogg"]
QUALIDADES = ["Alta", "Média", "Baixa (arquivo menor)"]

EXTENSOES = {
    ".mp4", ".mkv", ".webm", ".mov", ".avi", ".wmv", ".flv", ".m4v", ".mpg", ".mpeg",
    ".3gp", ".ts", ".gif",
    ".mp3", ".m4a", ".wav", ".flac", ".ogg", ".opus", ".aac", ".wma",
}

_SEM_JANELA = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def ffmpeg() -> str:
    """Caminho do executável do FFmpeg que acompanha o aplicativo."""
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def segundos(texto: str) -> float | None:
    """Converte '90', '1:30' ou '0:01:30' em segundos. Vazio devolve None."""
    texto = texto.strip()
    if not texto:
        return None
    partes = texto.split(":")
    try:
        if len(partes) > 3:
            raise ValueError
        valores = [float(parte.replace(",", ".")) for parte in partes]
    except ValueError:
        raise ErroFerramenta(
            f"Tempo inválido: '{texto}'. Use segundos, mm:ss ou hh:mm:ss."
        ) from None
    total = 0.0
    for valor in valores:
        total = total * 60 + valor
    return total


def duracao(arquivo: Path) -> float | None:
    """Duração do arquivo em segundos, se o FFmpeg conseguir identificá-la."""
    resultado = subprocess.run(
        [ffmpeg(), "-hide_banner", "-i", str(arquivo)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=_SEM_JANELA,
    )
    achado = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", resultado.stderr)
    if not achado:
        return None
    horas, minutos, segs = achado.groups()
    return int(horas) * 3600 + int(minutos) * 60 + float(segs)


def _codecs(formato: str, qualidade: int) -> list[str]:
    crf = ["20", "26", "32"][qualidade]
    if formato in ("mp4", "mkv"):
        args = ["-c:v", "libx264", "-preset", "medium", "-crf", crf,
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k"]
        if formato == "mp4":
            args += ["-movflags", "+faststart"]
        return args
    if formato == "webm":
        crf_vp9 = ["30", "36", "42"][qualidade]
        return ["-c:v", "libvpx-vp9", "-crf", crf_vp9, "-b:v", "0", "-c:a", "libopus"]
    if formato == "gif":
        largura = ["640", "480", "320"][qualidade]
        return ["-vf", f"fps=12,scale={largura}:-1:flags=lanczos", "-an"]
    if formato == "mp3":
        return ["-vn", "-c:a", "libmp3lame", "-q:a", ["2", "4", "6"][qualidade]]
    if formato == "m4a":
        return ["-vn", "-c:a", "aac", "-b:a", ["192k", "128k", "96k"][qualidade]]
    if formato == "ogg":
        return ["-vn", "-c:a", "libvorbis", "-q:a", ["6", "4", "2"][qualidade]]
    if formato in ("wav", "flac"):
        return ["-vn"]
    raise ErroFerramenta(f"Formato de saída desconhecido: {formato}")


def converter(
    arquivo: Path,
    pasta: Path,
    formato: str,
    qualidade: int,
    inicio: float | None,
    fim: float | None,
    ctx: Contexto,
    ao_progredir: Callable[[float], None] | None = None,
) -> Path:
    """Converte (e opcionalmente corta) um arquivo de áudio ou vídeo."""
    if inicio is not None and fim is not None and fim <= inicio:
        raise ErroFerramenta("O tempo final precisa ser maior que o inicial.")

    total = duracao(arquivo)
    if total is not None:
        total = (min(fim, total) if fim is not None else total) - (inicio or 0)

    saida = caminho_livre(pasta / f"{arquivo.stem}.{formato}")
    comando = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-nostats"]
    if inicio is not None:
        comando += ["-ss", f"{inicio:.3f}"]
    if fim is not None:
        comando += ["-to", f"{fim:.3f}"]
    comando += ["-i", str(arquivo), *_codecs(formato, qualidade),
                "-progress", "pipe:1", str(saida)]

    processo = subprocess.Popen(
        comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        text=True, encoding="utf-8", errors="replace", creationflags=_SEM_JANELA,
    )
    registro: list[str] = []
    try:
        for linha in processo.stdout:
            if ctx.cancelado:
                raise Cancelado()
            chave, _, valor = linha.strip().partition("=")
            if chave == "out_time_us" and valor.isdigit():
                if ao_progredir and total and total > 0:
                    ao_progredir(min(1.0, int(valor) / 1_000_000 / total))
            elif not re.fullmatch(r"[a-z_0-9]+", chave) or not valor:
                registro.append(linha.strip())
        codigo = processo.wait()
    except BaseException:
        processo.kill()
        processo.wait()
        saida.unlink(missing_ok=True)
        raise

    if codigo != 0:
        saida.unlink(missing_ok=True)
        detalhe = "\n".join(linha for linha in registro[-4:] if linha) or f"código {codigo}"
        raise ErroFerramenta(f"Falha ao converter '{arquivo.name}':\n{detalhe}")
    return saida
