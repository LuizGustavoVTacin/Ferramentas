from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit

from ..core import ErroFerramenta, arquivos, em_lote
from ..widgets import ListaArquivos, PaginaBase, SeletorPasta

COMPACTAR, EXTRAIR = range(2)


class PaginaCompactar(PaginaBase):
    titulo = "Compactar e extrair"
    descricao = "Crie arquivos ZIP ou 7z e extraia ZIP, 7z e TAR."

    def montar(self) -> None:
        self.lista = ListaArquivos(None, aceita_pastas=True)

        self.operacao = QComboBox()
        self.operacao.addItems(["Compactar arquivos e pastas", "Extrair arquivos compactados"])
        self.formato = QComboBox()
        self.formato.addItem("ZIP (mais compatível)", "zip")
        self.formato.addItem("7z (menor, aceita senha)", "7z")
        self.nome = QLineEdit()
        self.nome.setPlaceholderText("nome do primeiro item")
        self.senha = QLineEdit()
        self.senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.senha.setPlaceholderText("opcional")
        self.saida = SeletorPasta()

        self.form = QFormLayout()
        self.form.addRow("Operação:", self.operacao)
        self.form.addRow("Formato:", self.formato)
        self.form.addRow("Nome do arquivo:", self.nome)
        self.form.addRow("Senha:", self.senha)
        self.form.addRow("Salvar em:", self.saida)

        self.corpo.addWidget(self.lista, 1)
        self.corpo.addLayout(self.form)

        self.operacao.currentIndexChanged.connect(self._atualizar)
        self.formato.currentIndexChanged.connect(self._atualizar)
        self._atualizar()

    def _atualizar(self) -> None:
        compactando = self.operacao.currentIndex() == COMPACTAR
        self.form.setRowVisible(self.formato, compactando)
        self.form.setRowVisible(self.nome, compactando)
        self.form.setRowVisible(
            self.senha, not compactando or self.formato.currentData() == "7z"
        )

    def iniciar(self) -> None:
        itens = self.lista.caminhos()
        if not itens:
            raise ErroFerramenta("Adicione pelo menos um arquivo ou pasta.")
        senha = self.senha.text()
        pasta = self.saida.pasta(itens[0].parent)

        if self.operacao.currentIndex() == COMPACTAR:
            formato = self.formato.currentData()
            nome = self.nome.text().strip() or itens[0].stem
            if any(c in nome for c in '\\/:*?"<>|'):
                raise ErroFerramenta('O nome não pode conter: \\ / : * ? " < > |')
            if formato != "7z":
                senha = ""

            def tarefa(ctx):
                return arquivos.compactar(itens, pasta, nome, formato, senha, ctx)
        else:
            pastas = [i.name for i in itens if i.is_dir()]
            if pastas:
                raise ErroFerramenta(
                    f"Para extrair, a lista deve ter apenas arquivos compactados. "
                    f"Remova: {', '.join(pastas)}"
                )

            def tarefa(ctx):
                return em_lote(itens, ctx, lambda a: arquivos.extrair(a, pasta, senha, ctx))

        self.rodar(tarefa, pasta)
