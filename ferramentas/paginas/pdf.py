from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit

from ..core import ErroFerramenta, em_lote, imagens, pdf
from ..widgets import ListaArquivos, PaginaBase, SeletorPasta

JUNTAR, SEPARAR, EXTRAIR, GIRAR, COMPRIMIR, PROTEGER, DESPROTEGER, IMAGENS = range(8)
OPERACOES = [
    "Juntar vários PDFs em um",
    "Separar em uma página por arquivo",
    "Extrair páginas",
    "Girar páginas",
    "Comprimir",
    "Proteger com senha",
    "Remover senha",
    "Criar PDF a partir de imagens",
]


class PaginaPdf(PaginaBase):
    titulo = "PDF"
    descricao = "Junte, separe, gire, comprima e proteja documentos PDF."

    def montar(self) -> None:
        self.lista = ListaArquivos({".pdf"})

        self.operacao = QComboBox()
        self.operacao.addItems(OPERACOES)
        self.paginas = QLineEdit()
        self.angulo = QComboBox()
        self.angulo.addItem("90° à direita", 90)
        self.angulo.addItem("90° à esquerda", 270)
        self.angulo.addItem("180°", 180)
        self.senha = QLineEdit()
        self.senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.saida = SeletorPasta()

        self.form = QFormLayout()
        self.form.addRow("Operação:", self.operacao)
        self.form.addRow("Páginas:", self.paginas)
        self.form.addRow("Ângulo:", self.angulo)
        self.form.addRow("Senha:", self.senha)
        self.form.addRow("Salvar em:", self.saida)

        self.corpo.addWidget(self.lista, 1)
        self.corpo.addLayout(self.form)

        self.operacao.currentIndexChanged.connect(self._atualizar)
        self._atualizar()

    def _atualizar(self) -> None:
        op = self.operacao.currentIndex()
        self.form.setRowVisible(self.paginas, op in (EXTRAIR, GIRAR))
        self.form.setRowVisible(self.angulo, op == GIRAR)
        self.form.setRowVisible(self.senha, op in (PROTEGER, DESPROTEGER))
        self.paginas.setPlaceholderText(
            "todas (ou ex.: 1-3, 5, 8-)" if op == GIRAR else "ex.: 1-3, 5, 8-"
        )
        self.lista.extensoes = imagens.EXTENSOES if op == IMAGENS else {".pdf"}

    def iniciar(self) -> None:
        arquivos = self.lista.caminhos()
        if not arquivos:
            raise ErroFerramenta("Adicione pelo menos um arquivo.")
        op = self.operacao.currentIndex()
        aceitos = imagens.EXTENSOES if op == IMAGENS else {".pdf"}
        fora = [a.name for a in arquivos if a.suffix.lower() not in aceitos]
        if fora:
            tipo = "imagens" if op == IMAGENS else "arquivos PDF"
            raise ErroFerramenta(
                f"Esta operação aceita apenas {tipo}. Remova da lista: {', '.join(fora)}"
            )

        paginas = self.paginas.text()
        senha = self.senha.text()
        graus = self.angulo.currentData()
        if op == EXTRAIR and not paginas.strip():
            raise ErroFerramenta("Informe as páginas, por exemplo: 1-3, 5, 8-")
        if op in (PROTEGER, DESPROTEGER) and not senha:
            raise ErroFerramenta("Informe a senha.")
        pasta = self.saida.pasta(arquivos[0].parent)

        def tarefa(ctx):
            if op == JUNTAR:
                return pdf.juntar(arquivos, pasta, ctx)
            if op == IMAGENS:
                return imagens.para_pdf(arquivos, pasta, ctx)
            por_arquivo = {
                SEPARAR: lambda a: pdf.separar(a, pasta, ctx),
                EXTRAIR: lambda a: pdf.extrair(a, pasta, paginas),
                GIRAR: lambda a: pdf.girar(a, pasta, graus, paginas),
                COMPRIMIR: lambda a: pdf.comprimir(a, pasta),
                PROTEGER: lambda a: pdf.proteger(a, pasta, senha),
                DESPROTEGER: lambda a: pdf.desproteger(a, pasta, senha),
            }[op]
            return em_lote(arquivos, ctx, por_arquivo)

        self.rodar(tarefa, pasta)
