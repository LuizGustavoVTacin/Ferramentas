from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem,
)

from ..core import ErroFerramenta, busca
from ..widgets import PaginaBase, SeletorPasta

TIPOS = [
    ("Fotos HEIC (iPhone)", "heic, heif"),
    ("Imagens", "jpg, jpeg, png, webp, gif, bmp, tiff, heic"),
    ("PDF", "pdf"),
    ("Vídeos", "mp4, mkv, mov, avi, webm, wmv"),
    ("Áudios", "mp3, m4a, wav, flac, ogg"),
    ("Documentos", "doc, docx, xls, xlsx, ppt, pptx, odt, txt"),
    ("Compactados", "zip, 7z, rar, tar, gz"),
    ("Todos os arquivos", ""),
]
LIMITE_EXIBIDO = 20000
_NUMERO = Qt.ItemDataRole.UserRole + 1


def _tamanho(valor: int) -> str:
    tamanho = float(valor)
    for unidade in ("B", "KB", "MB", "GB"):
        if tamanho < 1024 or unidade == "GB":
            return f"{tamanho:.0f} {unidade}" if unidade == "B" else f"{tamanho:.1f} {unidade}"
        tamanho /= 1024
    return ""


class _Linha(QTreeWidgetItem):
    """Ordena tamanho e data pelo valor numérico, não pelo texto."""

    def __lt__(self, outra) -> bool:
        coluna = self.treeWidget().sortColumn()
        a, b = self.data(coluna, _NUMERO), outra.data(coluna, _NUMERO)
        if a is not None and b is not None:
            return a < b
        return self.text(coluna).lower() < outra.text(coluna).lower()


class PaginaBusca(PaginaBase):
    titulo = "Buscar arquivos"
    descricao = "Encontre no computador todos os arquivos de um tipo dentro de uma pasta."
    rotulo_executar = "Buscar"

    ir_para = Signal(object)

    def montar(self) -> None:
        self._achados: list[busca.Achado] = []
        self._destinos: list[PaginaBase] = []

        self.pasta = SeletorPasta("Escolha a pasta onde procurar")
        self.tipo = QComboBox()
        self.tipo.setEditable(True)
        for nome, extensoes in TIPOS:
            self.tipo.addItem(f"{nome}  ({extensoes})" if extensoes else nome, extensoes)
        self.tipo.setToolTip("Escolha um tipo ou digite as extensões, ex.: heic, jpg")
        self.nome = QLineEdit()
        self.nome.setPlaceholderText("opcional: trecho do nome do arquivo")
        self.subpastas = QCheckBox("Incluir subpastas")
        self.subpastas.setChecked(True)

        form = QFormLayout()
        form.addRow("Procurar em:", self.pasta)
        form.addRow("Tipo de arquivo:", self.tipo)
        form.addRow("Nome contém:", self.nome)
        form.addRow("", self.subpastas)

        self.tabela = QTreeWidget()
        self.tabela.setHeaderLabels(["Nome", "Pasta", "Tamanho", "Modificado"])
        self.tabela.setRootIsDecorated(False)
        self.tabela.setUniformRowHeights(True)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabela.setSortingEnabled(True)
        self.tabela.setColumnWidth(0, 230)
        self.tabela.setColumnWidth(1, 250)
        self.tabela.setColumnWidth(2, 80)
        self.tabela.itemDoubleClicked.connect(lambda *_: self._abrir_local())

        self.botao_local = QPushButton("Mostrar na pasta")
        self.botao_local.clicked.connect(self._abrir_local)
        self.botao_copiar = QPushButton("Copiar caminhos")
        self.botao_copiar.clicked.connect(self._copiar)
        self.destino = QComboBox()
        self.botao_enviar = QPushButton("Enviar")
        self.botao_enviar.setToolTip("Coloca os arquivos na lista da ferramenta escolhida")
        self.botao_enviar.clicked.connect(self._enviar)

        acoes = QHBoxLayout()
        acoes.addWidget(self.botao_local)
        acoes.addWidget(self.botao_copiar)
        acoes.addStretch(1)
        acoes.addWidget(QLabel("Enviar para:"))
        acoes.addWidget(self.destino)
        acoes.addWidget(self.botao_enviar)

        dica = QLabel(
            "As ações valem para as linhas selecionadas ou, sem seleção, para todos os resultados."
        )
        dica.setObjectName("dica")

        self.corpo.addLayout(form)
        self.corpo.addWidget(self.tabela, 1)
        self.corpo.addLayout(acoes)
        self.corpo.addWidget(dica)
        self._habilitar_acoes()

    def definir_destinos(self, paginas: list[PaginaBase]) -> None:
        """Informa as ferramentas que podem receber os arquivos encontrados."""
        self._destinos = paginas
        self.destino.clear()
        self.destino.addItems([pagina.titulo for pagina in paginas])
        self._habilitar_acoes()

    def _habilitar_acoes(self) -> None:
        tem = bool(self._achados)
        for botao in (self.botao_local, self.botao_copiar):
            botao.setEnabled(tem)
        self.botao_enviar.setEnabled(tem and bool(self._destinos))

    # --- busca ---------------------------------------------------------------

    def _extensoes(self) -> set[str]:
        indice = self.tipo.findText(self.tipo.currentText())
        texto = self.tipo.itemData(indice) if indice >= 0 else self.tipo.currentText()
        return busca.interpretar_extensoes(texto)

    def iniciar(self) -> None:
        texto = self.pasta.campo.text().strip()
        if not texto:
            raise ErroFerramenta("Escolha a pasta onde procurar.")
        pasta = Path(texto)
        if not pasta.is_dir():
            raise ErroFerramenta(f"Pasta não encontrada: {pasta}")
        extensoes = self._extensoes()
        subpastas = self.subpastas.isChecked()
        nome = self.nome.text()

        self._achados = []
        self.tabela.clear()
        self._habilitar_acoes()
        self.rodar(lambda ctx: busca.buscar(pasta, extensoes, subpastas, nome, ctx), pasta)

    def _ao_concluir(self, resultado) -> None:
        self._achados = resultado
        exibidos = resultado[:LIMITE_EXIBIDO]
        self.tabela.setSortingEnabled(False)
        linhas = []
        for achado in exibidos:
            data = datetime.fromtimestamp(achado.modificado)
            linha = _Linha([
                achado.caminho.name, str(achado.caminho.parent),
                _tamanho(achado.tamanho), data.strftime("%d/%m/%Y %H:%M"),
            ])
            linha.setData(0, Qt.ItemDataRole.UserRole, str(achado.caminho))
            linha.setData(2, _NUMERO, achado.tamanho)
            linha.setData(3, _NUMERO, achado.modificado)
            linha.setToolTip(0, str(achado.caminho))
            linha.setToolTip(1, str(achado.caminho.parent))
            linha.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            linhas.append(linha)
        self.tabela.addTopLevelItems(linhas)
        self.tabela.setSortingEnabled(True)
        self.tabela.sortByColumn(1, Qt.SortOrder.AscendingOrder)

        total = len(resultado)
        soma = _tamanho(sum(a.tamanho for a in resultado))
        if total == 0:
            mensagem = "Nenhum arquivo encontrado."
        elif total == 1:
            mensagem = f"1 arquivo encontrado ({soma})."
        else:
            mensagem = f"{total} arquivos encontrados ({soma})."
        if total > LIMITE_EXIBIDO:
            mensagem += f" A tabela mostra os primeiros {LIMITE_EXIBIDO}."
        self._finalizar(mensagem)
        self._habilitar_acoes()

    # --- ações sobre os resultados ------------------------------------------

    def _alvos(self) -> list[Path]:
        selecionados = self.tabela.selectedItems()
        if selecionados:
            return [Path(item.data(0, Qt.ItemDataRole.UserRole)) for item in selecionados]
        return [achado.caminho for achado in self._achados]

    def _abrir_local(self) -> None:
        item = self.tabela.currentItem()
        if not item:
            self.status.setText("Selecione um arquivo na tabela.")
            return
        caminho = Path(item.data(0, Qt.ItemDataRole.UserRole))
        if sys.platform == "win32":
            subprocess.Popen(f'explorer /select,"{caminho}"')
        else:
            self._pasta_resultado = caminho.parent
            self._abrir_pasta()

    def _copiar(self) -> None:
        alvos = self._alvos()
        QApplication.clipboard().setText("\n".join(str(caminho) for caminho in alvos))
        self.status.setText(f"{len(alvos)} caminho(s) copiado(s).")

    def _enviar(self) -> None:
        pagina = self._destinos[self.destino.currentIndex()]
        alvos = self._alvos()
        antes = pagina.lista.lista.count()
        pagina.lista.adicionar(alvos)
        aceitos = pagina.lista.lista.count() - antes
        if aceitos == 0:
            self.avisar(
                f"Nenhum dos arquivos é de um tipo aceito por '{pagina.titulo}' "
                "(ou eles já estavam na lista)."
            )
            return
        self.status.setText(f"{aceitos} arquivo(s) enviado(s) para {pagina.titulo}.")
        self.ir_para.emit(pagina)
