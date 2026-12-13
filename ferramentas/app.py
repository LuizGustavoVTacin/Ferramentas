"""Janela principal."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QListWidget, QMainWindow, QMessageBox, QStackedWidget, QWidget,
)

from .paginas import PAGINAS

ESTILO = """
QWidget { font-family: "Segoe UI"; font-size: 10pt; color: #1f2933; }
QMainWindow, QStackedWidget, QStackedWidget > QWidget { background: #f5f7fa; }
QListWidget#menu {
    background: #1f2937; border: none; outline: none; padding-top: 12px;
}
QListWidget#menu::item { color: #d1d5db; padding: 11px 18px; border-left: 3px solid transparent; }
QListWidget#menu::item:hover { background: #2b3648; }
QListWidget#menu::item:selected {
    background: #374357; color: white; border-left: 3px solid #60a5fa;
}
QLabel#titulo { font-size: 17pt; font-weight: 600; }
QLabel#descricao { color: #52606d; margin-bottom: 6px; }
QLabel#dica, QLabel#status { color: #616e7c; }
QTreeWidget { alternate-background-color: #f5f7fa; }
QHeaderView::section {
    background: #eef2f6; border: none; border-right: 1px solid #cbd2d9; padding: 5px 8px;
}
QListWidget, QTreeWidget, QLineEdit, QPlainTextEdit, QComboBox, QSpinBox {
    background: white; border: 1px solid #cbd2d9; border-radius: 5px; padding: 5px;
}
QListWidget:focus, QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #3b82f6;
}
QPushButton {
    background: white; border: 1px solid #cbd2d9; border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #eef2f6; }
QPushButton:disabled { color: #9aa5b1; background: #eef2f6; }
QPushButton#principal {
    background: #2563eb; border-color: #2563eb; color: white; font-weight: 600; padding: 7px 22px;
}
QPushButton#principal:hover { background: #1d4ed8; }
QPushButton#principal:disabled { background: #93b4f5; border-color: #93b4f5; color: white; }
QProgressBar { background: #e4e7eb; border: none; border-radius: 4px; }
QProgressBar::chunk { background: #2563eb; border-radius: 4px; }
"""


class Janela(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Ferramentas")
        self.resize(940, 640)
        self.setMinimumSize(760, 520)

        self.menu = QListWidget()
        self.menu.setObjectName("menu")
        self.menu.setFixedWidth(200)
        self.pilha = QStackedWidget()
        self.paginas = [classe() for classe in PAGINAS]
        for pagina in self.paginas:
            self.menu.addItem(pagina.titulo)
            self.pilha.addWidget(pagina)
        com_lista = [pagina for pagina in self.paginas if hasattr(pagina, "lista")]
        for pagina in self.paginas:
            if hasattr(pagina, "definir_destinos"):
                pagina.definir_destinos(com_lista)
                pagina.ir_para.connect(lambda alvo: self.menu.setCurrentRow(self.paginas.index(alvo)))
        self.menu.currentRowChanged.connect(self.pilha.setCurrentIndex)
        self.menu.setCurrentRow(0)

        centro = QWidget()
        layout = QHBoxLayout(centro)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.menu)
        layout.addWidget(self.pilha, 1)
        self.setCentralWidget(centro)

    def closeEvent(self, evento) -> None:
        ocupadas = [pagina for pagina in self.paginas if pagina.ocupada]
        if ocupadas:
            resposta = QMessageBox.question(
                self, "Ferramentas", "Há uma tarefa em andamento. Cancelar e sair?"
            )
            if resposta != QMessageBox.StandardButton.Yes:
                evento.ignore()
                return
            for pagina in ocupadas:
                pagina.aguardar()
        evento.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(ESTILO)
    janela = Janela()
    janela.show()
    return app.exec()
