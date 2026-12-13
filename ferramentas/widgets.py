"""Componentes de interface compartilhados pelas páginas."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget,
)

from .core import Cancelado, Contexto, ErroFerramenta


class Tarefa(QThread):
    """Executa uma função em segundo plano, sem travar a janela."""

    progresso = Signal(int, int, str)
    concluida = Signal(object)
    falhou = Signal(str)
    cancelada = Signal()

    def __init__(self, funcao: Callable[[Contexto], object], parent=None) -> None:
        super().__init__(parent)
        self._funcao = funcao
        self._cancelar = threading.Event()

    def cancelar(self) -> None:
        self._cancelar.set()

    def _emitir(self, atual: float, total: float, mensagem: str) -> None:
        # Normaliza para 0..1000: os totais podem ser bytes e estourar 32 bits.
        if total and total > 0:
            self.progresso.emit(int(min(1.0, max(0.0, atual / total)) * 1000), 1000, mensagem)
        else:
            self.progresso.emit(0, 0, mensagem)

    def run(self) -> None:
        ctx = Contexto(self._emitir, self._cancelar.is_set)
        try:
            resultado = self._funcao(ctx)
        except Cancelado:
            self.cancelada.emit()
        except ErroFerramenta as erro:
            self.falhou.emit(str(erro))
        except Exception as erro:  # erro inesperado: mostra em vez de fechar o app
            self.falhou.emit(f"Erro inesperado ({type(erro).__name__}): {erro}")
        else:
            self.concluida.emit(resultado)


class _ListaSoltavel(QListWidget):
    soltos = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

    def dragEnterEvent(self, evento) -> None:
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, evento) -> None:
        caminhos = [Path(url.toLocalFile()) for url in evento.mimeData().urls() if url.isLocalFile()]
        if caminhos:
            evento.acceptProposedAction()
            self.soltos.emit(caminhos)


class ListaArquivos(QWidget):
    """Lista de arquivos com arrastar e soltar, reordenação e remoção."""

    def __init__(self, extensoes: set[str] | None = None, aceita_pastas: bool = False) -> None:
        super().__init__()
        self.extensoes = extensoes
        self.aceita_pastas = aceita_pastas

        self.lista = _ListaSoltavel()
        self.lista.soltos.connect(self.adicionar)
        self.lista.setMinimumHeight(140)

        botoes = QHBoxLayout()
        self._botao(botoes, "Adicionar arquivos…", self._escolher_arquivos)
        if aceita_pastas:
            self._botao(botoes, "Adicionar pasta…", self._escolher_pasta)
        botoes.addStretch(1)
        self._botao(botoes, "▲", lambda: self._mover(-1), "Mover para cima")
        self._botao(botoes, "▼", lambda: self._mover(1), "Mover para baixo")
        self._botao(botoes, "Remover", self._remover)
        self._botao(botoes, "Limpar", self.lista.clear)

        dica = QLabel("Dica: você também pode arrastar os arquivos para a lista.")
        dica.setObjectName("dica")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.lista, 1)
        layout.addLayout(botoes)
        layout.addWidget(dica)

    def _botao(self, layout, texto: str, acao, dica: str = "") -> None:
        botao = QPushButton(texto)
        botao.setToolTip(dica)
        botao.clicked.connect(acao)
        layout.addWidget(botao)

    def _aceita(self, caminho: Path) -> bool:
        return not self.extensoes or caminho.suffix.lower() in self.extensoes

    def adicionar(self, caminhos: list[Path]) -> None:
        existentes = set(self.caminhos())
        novos: list[Path] = []
        for caminho in caminhos:
            if caminho.is_dir():
                if self.aceita_pastas:
                    novos.append(caminho)
                else:
                    novos.extend(sorted(p for p in caminho.iterdir() if p.is_file() and self._aceita(p)))
            elif caminho.is_file() and self._aceita(caminho):
                novos.append(caminho)
        for caminho in novos:
            if caminho in existentes:
                continue
            existentes.add(caminho)
            item = QListWidgetItem(caminho.name + ("  (pasta)" if caminho.is_dir() else ""))
            item.setToolTip(str(caminho))
            item.setData(Qt.ItemDataRole.UserRole, str(caminho))
            self.lista.addItem(item)

    def caminhos(self) -> list[Path]:
        return [
            Path(self.lista.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self.lista.count())
        ]

    def _escolher_arquivos(self) -> None:
        if self.extensoes:
            padroes = " ".join(f"*{ext}" for ext in sorted(self.extensoes))
            filtro = f"Arquivos suportados ({padroes});;Todos os arquivos (*)"
        else:
            filtro = "Todos os arquivos (*)"
        nomes, _ = QFileDialog.getOpenFileNames(self, "Adicionar arquivos", "", filtro)
        self.adicionar([Path(nome) for nome in nomes])

    def _escolher_pasta(self) -> None:
        nome = QFileDialog.getExistingDirectory(self, "Adicionar pasta")
        if nome:
            self.adicionar([Path(nome)])

    def _remover(self) -> None:
        for item in self.lista.selectedItems():
            self.lista.takeItem(self.lista.row(item))

    def _mover(self, direcao: int) -> None:
        linha = self.lista.currentRow()
        destino = linha + direcao
        if linha < 0 or not 0 <= destino < self.lista.count():
            return
        item = self.lista.takeItem(linha)
        self.lista.insertItem(destino, item)
        self.lista.setCurrentRow(destino)


class SeletorPasta(QWidget):
    """Campo para escolher a pasta de saída."""

    def __init__(self, padrao: str = "Mesma pasta do arquivo original") -> None:
        super().__init__()
        self.campo = QLineEdit()
        self.campo.setPlaceholderText(padrao)
        self.campo.setClearButtonEnabled(True)
        botao = QPushButton("Escolher…")
        botao.clicked.connect(self._escolher)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.campo, 1)
        layout.addWidget(botao)

    def _escolher(self) -> None:
        nome = QFileDialog.getExistingDirectory(self, "Pasta de saída", self.campo.text())
        if nome:
            self.campo.setText(nome)

    def pasta(self, padrao: Path) -> Path:
        """Pasta escolhida (criada se preciso) ou o padrão quando vazio."""
        texto = self.campo.text().strip()
        pasta = Path(texto) if texto else padrao
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta


class PaginaBase(QWidget):
    """Estrutura comum: título, opções, progresso e botões de ação."""

    titulo = ""
    descricao = ""
    rotulo_executar = "Executar"

    def __init__(self) -> None:
        super().__init__()
        self._tarefa: Tarefa | None = None
        self._pasta_resultado: Path | None = None

        titulo = QLabel(self.titulo)
        titulo.setObjectName("titulo")
        descricao = QLabel(self.descricao)
        descricao.setObjectName("descricao")
        descricao.setWordWrap(True)

        self.corpo = QVBoxLayout()
        self.corpo.setSpacing(12)

        self.barra = QProgressBar()
        self.barra.setTextVisible(False)
        self.barra.setFixedHeight(8)
        self.barra.hide()

        self.status = QLabel("")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)

        self.botao_abrir = QPushButton("Abrir pasta")
        self.botao_abrir.clicked.connect(self._abrir_pasta)
        self.botao_abrir.hide()
        self.botao_cancelar = QPushButton("Cancelar")
        self.botao_cancelar.clicked.connect(self.cancelar)
        self.botao_cancelar.hide()
        self.botao_executar = QPushButton(self.rotulo_executar)
        self.botao_executar.setObjectName("principal")
        self.botao_executar.clicked.connect(self._ao_clicar)

        rodape = QHBoxLayout()
        rodape.addWidget(self.status, 1)
        rodape.addWidget(self.botao_abrir)
        rodape.addWidget(self.botao_cancelar)
        rodape.addWidget(self.botao_executar)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(28, 24, 28, 20)
        raiz.setSpacing(10)
        raiz.addWidget(titulo)
        raiz.addWidget(descricao)
        raiz.addLayout(self.corpo, 1)
        raiz.addWidget(self.barra)
        raiz.addLayout(rodape)

        self.montar()

    # --- pontos de extensão das páginas -------------------------------------

    def montar(self) -> None:
        """Adiciona os controles da página em self.corpo."""

    def iniciar(self) -> None:
        """Valida as opções e chama self.rodar(...)."""

    # --- execução ------------------------------------------------------------

    @property
    def ocupada(self) -> bool:
        return self._tarefa is not None

    def avisar(self, mensagem: str) -> None:
        QMessageBox.warning(self, self.titulo, mensagem)

    def _ao_clicar(self) -> None:
        try:
            self.iniciar()
        except ErroFerramenta as erro:
            self.avisar(str(erro))
        except OSError as erro:
            self.avisar(f"Não foi possível usar a pasta de saída: {erro}")

    def rodar(self, funcao: Callable[[Contexto], object], pasta_resultado: Path) -> None:
        self._pasta_resultado = pasta_resultado
        self._tarefa = Tarefa(funcao, self)
        self._tarefa.progresso.connect(self._ao_progredir)
        self._tarefa.concluida.connect(self._ao_concluir)
        self._tarefa.falhou.connect(self._ao_falhar)
        self._tarefa.cancelada.connect(lambda: self._finalizar("Cancelado."))
        self.botao_executar.setEnabled(False)
        self.botao_cancelar.setEnabled(True)
        self.botao_cancelar.show()
        self.botao_abrir.hide()
        self.barra.setRange(0, 0)
        self.barra.show()
        self.status.setText("Iniciando…")
        self._tarefa.start()

    def cancelar(self) -> None:
        if self._tarefa:
            self._tarefa.cancelar()
            self.botao_cancelar.setEnabled(False)
            self.status.setText("Cancelando…")

    def aguardar(self) -> None:
        """Cancela e espera a tarefa terminar (usado ao fechar a janela)."""
        if self._tarefa:
            self._tarefa.cancelar()
            self._tarefa.wait(5000)

    def _ao_progredir(self, atual: int, total: int, mensagem: str) -> None:
        self.barra.setRange(0, total)
        self.barra.setValue(atual)
        if mensagem and self.botao_cancelar.isEnabled():
            self.status.setText(mensagem)

    def _ao_concluir(self, resultado) -> None:
        quantidade = len(resultado) if isinstance(resultado, list) else 1
        plural = "item gerado" if quantidade == 1 else "itens gerados"
        self._finalizar(f"Concluído: {quantidade} {plural}.")
        self.botao_abrir.setToolTip(str(self._pasta_resultado))
        self.botao_abrir.show()

    def _ao_falhar(self, mensagem: str) -> None:
        self._finalizar("Não foi possível concluir.")
        self.avisar(mensagem)

    def _finalizar(self, mensagem: str) -> None:
        if self._tarefa:
            self._tarefa.wait()
            self._tarefa.deleteLater()
            self._tarefa = None
        self.barra.hide()
        self.botao_cancelar.hide()
        self.botao_executar.setEnabled(True)
        self.status.setText(mensagem)

    def _abrir_pasta(self) -> None:
        if self._pasta_resultado:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._pasta_resultado)))
