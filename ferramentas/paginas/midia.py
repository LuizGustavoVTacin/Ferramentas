from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit

from ..core import ErroFerramenta, midia
from ..widgets import ListaArquivos, PaginaBase, SeletorPasta


class PaginaMidia(PaginaBase):
    titulo = "Áudio e vídeo"
    descricao = (
        "Converta formatos, extraia o áudio de um vídeo, corte um trecho, "
        "reduza o tamanho ou gere um GIF."
    )
    rotulo_executar = "Converter"

    def montar(self) -> None:
        self.lista = ListaArquivos(midia.EXTENSOES)

        self.formato = QComboBox()
        for formato in midia.FORMATOS_VIDEO:
            self.formato.addItem(f"Vídeo: {formato.upper()}", formato)
        for formato in midia.FORMATOS_AUDIO:
            self.formato.addItem(f"Áudio: {formato.upper()}", formato)
        self.qualidade = QComboBox()
        self.qualidade.addItems(midia.QUALIDADES)
        self.inicio = QLineEdit()
        self.inicio.setPlaceholderText("início (ex.: 0:30)")
        self.fim = QLineEdit()
        self.fim.setPlaceholderText("fim (ex.: 1:45)")
        corte = QHBoxLayout()
        corte.addWidget(self.inicio)
        corte.addWidget(QLabel("até"))
        corte.addWidget(self.fim)
        self.saida = SeletorPasta()

        form = QFormLayout()
        form.addRow("Formato de saída:", self.formato)
        form.addRow("Qualidade:", self.qualidade)
        form.addRow("Cortar trecho (opcional):", corte)
        form.addRow("Salvar em:", self.saida)

        self.corpo.addWidget(self.lista, 1)
        self.corpo.addLayout(form)

    def iniciar(self) -> None:
        arquivos = self.lista.caminhos()
        if not arquivos:
            raise ErroFerramenta("Adicione pelo menos um arquivo de áudio ou vídeo.")
        formato = self.formato.currentData()
        qualidade = self.qualidade.currentIndex()
        inicio = midia.segundos(self.inicio.text())
        fim = midia.segundos(self.fim.text())
        pasta = self.saida.pasta(arquivos[0].parent)

        def tarefa(ctx):
            saidas = []
            total = len(arquivos)
            for indice, arquivo in enumerate(arquivos):
                ctx.verificar()
                prefixo = f"[{indice + 1}/{total}] " if total > 1 else ""
                mensagem = f"{prefixo}Convertendo {arquivo.name}…"
                ctx.progresso(indice, total, mensagem)
                saidas.append(
                    midia.converter(
                        arquivo, pasta, formato, qualidade, inicio, fim, ctx,
                        lambda fracao, i=indice, m=mensagem: ctx.progresso(i + fracao, total, m),
                    )
                )
            return saidas

        self.rodar(tarefa, pasta)
