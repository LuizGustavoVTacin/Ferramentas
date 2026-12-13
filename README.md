# Ferramentas

App desktop para Windows com utilitários do dia a dia. Tudo roda localmente e usa
apenas bibliotecas gratuitas e open source.

| Ferramenta | O que faz |
|---|---|
| PDF | Juntar, separar, extrair e girar páginas, comprimir, proteger/remover senha, imagens → PDF |
| Imagens | Converter (JPG, PNG, WEBP, HEIC, BMP, TIFF, GIF, ICO), redimensionar, comprimir, remover metadados |
| Áudio e vídeo | Converter formatos, extrair áudio, cortar trecho, reduzir tamanho, gerar GIF |
| Compactar e extrair | Criar ZIP e 7z (com senha), extrair ZIP, 7z e TAR |
| Baixar vídeos | Vídeo ou só áudio (MP3) de sites de vídeo; única ferramenta que usa internet |
| Buscar arquivos | Localizar arquivos por tipo e nome em uma pasta e enviá-los para outra ferramenta |

## Telas

![Buscar arquivos](docs/imagens/buscar.png)

| PDF | Imagens |
|---|---|
| ![PDF](docs/imagens/pdf.png) | ![Imagens](docs/imagens/imagens.png) |

| Áudio e vídeo | Compactar e extrair |
|---|---|
| ![Áudio e vídeo](docs/imagens/audio-video.png) | ![Compactar e extrair](docs/imagens/compactar.png) |

| Baixar vídeos |
|---|
| ![Baixar vídeos](docs/imagens/baixar-videos.png) |

## Rodar

Requer Windows e Python 3 instalado.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Gerar o executável

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\build.ps1
```

O resultado fica em `dist\Ferramentas\`. A pasta inteira é necessária, não só o `.exe`.

## Criar o atalho na área de trabalho

Depois de gerar o executável:

```powershell
.\criar_atalho.ps1
```

O script cria (ou atualiza) o atalho `Ferramentas` na área de trabalho apontando para
`dist\Ferramentas\Ferramentas.exe`. Para o ícone, ele usa `assets\icone.png` ou, se esse
arquivo não existir, o PNG mais recente da pasta `assets`, e o converte para
`assets\icone.ico`. Para trocar o ícone, coloque outro PNG em `assets\icone.png` e rode o
script de novo.

## Estrutura

- `ferramentas/core/`: a lógica de cada ferramenta, sem interface (dá para testar isoladamente).
- `ferramentas/paginas/`: uma tela por ferramenta. Para criar outra, herde de `PaginaBase`
  e inclua a classe em `PAGINAS` (`paginas/__init__.py`).
- `ferramentas/widgets.py`: lista de arquivos, seletor de pasta e execução em segundo plano.
- `main.py`: ponto de entrada do app.
- `build.ps1`: gera o executável com o PyInstaller.
- `criar_atalho.ps1`: cria o atalho na área de trabalho com o ícone de `assets/`.
- `docs/imagens/`: capturas de tela usadas neste README.

## Observações

- O FFmpeg vem embutido pelo pacote `imageio-ffmpeg`; não é preciso instalar nada à parte.
- Sites de vídeo mudam com frequência. Se o download parar de funcionar, atualize o yt-dlp:
  `.\.venv\Scripts\python.exe -m pip install -U yt-dlp` (e gere o executável de novo).

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
