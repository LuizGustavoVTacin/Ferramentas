from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QPlainTextEdit

from ..core import ErroFerramenta, download
from ..widgets import PaginaBase, SeletorPasta


class PaginaDownload(PaginaBase):
    titulo = "Baixar vídeos"
    descricao = (
        "Baixe vídeos ou apenas o áudio de redes sociais e sites de vídeo. "
        "Esta é a única ferramenta que precisa de internet."
    )
    rotulo_executar = "Baixar"

    def montar(self) -> None:
        self.urls = QPlainTextEdit()
        self.urls.setPlaceholderText("Cole aqui os links, um por linha")
        self.modo = QComboBox()
        self.modo.addItems(download.MODOS)
        self.padrao = Path.home() / "Downloads"
        self.saida = SeletorPasta(str(self.padrao))

        form = QFormLayout()
        form.addRow("Baixar como:", self.modo)
        form.addRow("Salvar em:", self.saida)

        aviso = QLabel("Baixe apenas conteúdo seu ou que você tenha permissão para baixar.")
        aviso.setObjectName("dica")

        self.corpo.addWidget(self.urls, 1)
        self.corpo.addLayout(form)
        self.corpo.addWidget(aviso)

    def iniciar(self) -> None:
        urls = [linha.strip() for linha in self.urls.toPlainText().splitlines() if linha.strip()]
        if not urls:
            raise ErroFerramenta("Cole pelo menos um link.")
        invalidos = [u for u in urls if not u.lower().startswith(("http://", "https://"))]
        if invalidos:
            raise ErroFerramenta(f"Link inválido: {invalidos[0]}")
        modo = self.modo.currentIndex()
        pasta = self.saida.pasta(self.padrao)

        self.rodar(lambda ctx: download.baixar(urls, pasta, modo, ctx), pasta)
