# Gera dist\Ferramentas\Ferramentas.exe (requer: pip install pyinstaller)
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name Ferramentas `
    --collect-all imageio_ffmpeg --collect-submodules yt_dlp `
    --collect-all pillow_heif --collect-all py7zr `
    --log-level WARN main.py
