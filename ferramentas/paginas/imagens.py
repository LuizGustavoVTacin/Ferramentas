from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QSpinBox

from ..core import ErroFerramenta, em_lote, imagens
from ..widgets import ListaArquivos, PaginaBase, SeletorPasta


class PaginaImagens(PaginaBase):
    titulo = "Imagens"
    descricao = (
        "Converta, redimensione e comprima imagens em lote "
        "(JPG, PNG, WEBP, HEIC, BMP, TIFF, GIF, ICO)."
    )
    rotulo_executar = "Converter"

    def montar(self) -> None:
        self.lista = ListaArquivos(imagens.EXTENSOES)

        self.formato = QComboBox()
        self.formato.addItems(list(imagens.FORMATOS))
        self.qualidade = QSpinBox()
        self.qualidade.setRange(10, 100)
        self.qualidade.setValue(85)
        self.qualidade.setSuffix(" %")
        self.largura = QSpinBox()
        self.largura.setRange(0, 20000)
        self.largura.setSingleStep(100)
        self.largura.setSuffix(" px")
        self.largura.setSpecialValueText("Manter tamanho original")
        self.sem_metadados = QCheckBox("Remover metadados (localização, câmera, data)")
        self.saida = SeletorPasta()

        self.form = QFormLayout()
        self.form.addRow("Formato de saída:", self.formato)
        self.form.addRow("Qualidade:", self.qualidade)
        self.form.addRow("Largura máxima:", self.largura)
        self.form.addRow("", self.sem_metadados)
        self.form.addRow("Salvar em:", self.saida)

        self.corpo.addWidget(self.lista, 1)
        self.corpo.addLayout(self.form)

        self.formato.currentTextChanged.connect(self._atualizar)
        self._atualizar()

    def _atualizar(self) -> None:
        self.form.setRowVisible(self.qualidade, self.formato.currentText() in ("JPG", "WEBP"))

    def iniciar(self) -> None:
        arquivos = self.lista.caminhos()
        if not arquivos:
            raise ErroFerramenta("Adicione pelo menos uma imagem.")
        formato = self.formato.currentText()
        qualidade = self.qualidade.value()
        largura = self.largura.value()
        sem_metadados = self.sem_metadados.isChecked()
        pasta = self.saida.pasta(arquivos[0].parent)

        def tarefa(ctx):
            return em_lote(
                arquivos, ctx,
                lambda a: imagens.converter(a, pasta, formato, qualidade, largura, sem_metadados),
            )

        self.rodar(tarefa, pasta)
