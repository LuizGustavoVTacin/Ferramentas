"""Páginas (uma por ferramenta) exibidas na janela principal."""

from .busca import PaginaBusca
from .compactar import PaginaCompactar
from .download import PaginaDownload
from .imagens import PaginaImagens
from .midia import PaginaMidia
from .pdf import PaginaPdf

PAGINAS = [PaginaPdf, PaginaImagens, PaginaMidia, PaginaCompactar, PaginaDownload, PaginaBusca]
