# Cria (ou atualiza) o atalho "Ferramentas" na area de trabalho.
# Se existir assets\icone.png, ele e convertido para assets\icone.ico e usado como icone do atalho.
$ErrorActionPreference = 'Stop'
$raiz = $PSScriptRoot
$exe = Join-Path $raiz 'dist\Ferramentas\Ferramentas.exe'
$png = Join-Path $raiz 'assets\icone.png'
$ico = Join-Path $raiz 'assets\icone.ico'
$python = Join-Path $raiz '.venv\Scripts\python.exe'

if (-not (Test-Path $exe)) { throw "Nao encontrei $exe. Rode .\build.ps1 antes." }

# Sem icone.png, usa o PNG mais recente da pasta assets.
if (-not (Test-Path $png)) {
    $outro = Get-ChildItem (Join-Path $raiz 'assets') -Filter *.png -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($outro) { $png = $outro.FullName }
}

if (Test-Path $png) {
    # Aspas simples no Python: o PowerShell 5.1 remove aspas duplas ao chamar executaveis.
    $codigo = "import sys; from PIL import Image; " +
        "im = Image.open(sys.argv[1]).convert('RGBA'); " +
        "lado = max(im.size); " +
        "q = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); " +
        "q.paste(im, ((lado - im.width) // 2, (lado - im.height) // 2)); " +
        "q.save(sys.argv[2], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])"
    & $python -c $codigo $png $ico
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao converter o PNG para ICO.' }
}

$atalho = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Ferramentas.lnk'
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut($atalho)
$lnk.TargetPath = $exe
$lnk.WorkingDirectory = Split-Path $exe
$lnk.Description = 'Ferramentas'
if (Test-Path $ico) { $lnk.IconLocation = "$ico,0" } else { $lnk.IconLocation = "$exe,0" }
$lnk.Save()

if (Test-Path $ico) { "Atalho criado com icone personalizado: $atalho" }
else { "Atalho criado com o icone padrao (coloque o PNG em $png e rode de novo): $atalho" }
