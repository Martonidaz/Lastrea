# Muda a Lastrea do OneDrive para C:\Lastrea, com um ambiente Python novo DENTRO dela (C:\Lastrea\.venv).
# Roda uma vez só, na pasta ANTIGA, num PowerShell comum (sem o ambiente ativo):
#
#   cd C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea
#   powershell -ExecutionPolicy Bypass -File executar\0_mudar_de_pasta\mudar_de_pasta.ps1
#
# O que faz, em ordem (para no primeiro problema, sem apagar nada):
#   1. confere a pasta antiga: tudo enviado ao GitHub, a etiqueta tcc15-impresso lá, a API e o chat fechados;
#   2. clona o repositório em C:\Lastrea, no ramo de trabalho;
#   3. copia o que o Git não guarda: os dois .env (a chave da API e o segredo das sessões do chat), sistema\dados
#      (o registro de consultas e os logs) e qualquer outro arquivo ignorado que não se refaz sozinho;
#   4. cria o ambiente C:\Lastrea\.venv com o Python 3.13 (o terminal passa a mostrar "(lastrea)");
#   5. instala o requirements.txt;
#   6. roda o testes\verificar.py, que tem de terminar em "tudo ok";
#   7. só então pergunta (s/n) se apaga o ambiente antigo C:\venvs\tcc e a pasta antiga do OneDrive (que vai para a
#      lixeira do OneDrive, de onde ainda dá para recuperar por 30 dias).
#
# Não mexe: no Ollama e nos modelos (ficam em %USERPROFILE%\.ollama), no chat e nas contas (ficam em
# %LOCALAPPDATA%\tcc-open-webui) nem no repositório Faculdade (a tag protocolo-congelado).
param(
    [string]$Destino = "C:\Lastrea",
    [string]$Ramo = "tcc16-objetividade"
)
$ErrorActionPreference = "Stop"
$origem = (Resolve-Path "$PSScriptRoot\..\..").Path
$venvAntigo = "C:\venvs\tcc"

function Passo([int]$n, [string]$texto) { Write-Host "`n[$n/7] $texto" -ForegroundColor Cyan }
function Parar([string]$texto) {
    Write-Host "`nParou, sem apagar nada: $texto" -ForegroundColor Red
    exit 1
}
# sem a faxina automática do Git (gc e maintenance): na pasta do OneDrive, ela tenta apagar pastas que o OneDrive
# segura, e o Git pergunta "Deletion of directory ... failed. Should I try again? (y/n)" (a resposta seria n)
function GitOk { & git.exe -c gc.auto=0 -c maintenance.auto=false @args; if ($LASTEXITCODE -ne 0) { Parar "o comando  git $args  falhou." } }

# ---------------------------------------------------------------------------------------------------- 1
Passo 1 "conferindo a pasta antiga: $origem"
Set-Location $origem
if ((Resolve-Path $origem).Path -eq (Resolve-Path $Destino -ErrorAction SilentlyContinue).Path) {
    Parar "este script roda na pasta ANTIGA; a Lastrea já está em $Destino."
}
$sujo = & git status --porcelain
if ($sujo) { Parar "há mudanças que ainda não foram para o GitHub:`n$($sujo -join "`n")`nFaça o commit e o push (GitHub Desktop) e rode de novo." }
GitOk fetch origin --quiet
# cada ramo local contra o seu par no GitHub (o main com o origin/main, o de trabalho com o dele): "ahead" quer dizer
# commit que só existe aqui. Não importa qual ramo está aberto.
$naoEnviados = & git for-each-ref --format="%(refname:short) %(upstream:track)" refs/heads | Where-Object { $_ -match "ahead" }
if ($naoEnviados) { Parar "há commits que ainda não foram para o GitHub:`n$($naoEnviados -join "`n")`nFaça o push (GitHub Desktop) e rode de novo." }
if (-not (& git ls-remote --tags origin tcc15-impresso)) { Parar "a etiqueta tcc15-impresso não está no GitHub: rode  git push origin tcc15-impresso" }
foreach ($porta in 8000, 3000) {
    if (Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue) {
        Parar "alguma coisa está usando a porta $porta (a API ou o chat): feche com Ctrl+C e rode de novo (o banco de consultas não pode estar aberto durante a cópia)."
    }
}
$url = (& git remote get-url origin).Trim()
Write-Host "  ok: tudo no GitHub ($url, ramo $Ramo), etiqueta tcc15-impresso lá, API e chat fechados"

# ---------------------------------------------------------------------------------------------------- 2
Passo 2 "clonando em $Destino"
if (Test-Path $Destino) {
    if (Get-ChildItem -Force $Destino | Select-Object -First 1) { Parar "$Destino já existe e não está vazia: confira o que há nela e apague-a, ou escolha outro lugar com  -Destino" }
}
GitOk clone --branch $Ramo $url $Destino
GitOk -C $Destino fetch --tags --quiet
Write-Host "  ok: clonado; as etiquetas vieram junto"

# ---------------------------------------------------------------------------------------------------- 3
Passo 3 "copiando o que o Git não guarda"
# o que se refaz sozinho (ou é o ambiente antigo) não vem; o resto, sim
$refaz = '__pycache__', '.ipynb_checkpoints', '.venv', 'tcc/fonte/build', 'tcc/fonte/eq/src'
$ignorados = & git status --porcelain --ignored | Where-Object { $_.StartsWith('!! ') } | ForEach-Object { $_.Substring(3).Trim('"') }
$copiados = 0
foreach ($rel in $ignorados) {
    $rel = $rel.TrimEnd('/', '\')
    if ($refaz | Where-Object { $rel -like "*$_*" }) { continue }
    if ($rel -like '*.pyc' -or $rel -like 'fig_*.png' -or $rel -like '*/fig_*.png') { continue }
    $de = Join-Path $origem $rel
    $para = Join-Path $Destino $rel
    if ((Get-Item $de -Force) -is [System.IO.DirectoryInfo]) {
        robocopy $de $para /E /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Parar "o robocopy não conseguiu copiar $rel (código $LASTEXITCODE)." }
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path $para) | Out-Null
        Copy-Item -Force $de $para
    }
    Write-Host "  copiado: $rel"
    $copiados++
}
foreach ($env in 'sistema\.env', 'sistema\chat\.env') {
    $a = Join-Path $origem $env; $b = Join-Path $Destino $env
    if ((Test-Path $a) -and ((Get-FileHash $a).Hash -ne (Get-FileHash $b).Hash)) { Parar "o $env copiado não é igual ao original." }
}
Write-Host "  ok: $copiados item(ns) copiado(s); os dois .env conferidos byte a byte"

# ---------------------------------------------------------------------------------------------------- 4
Passo 4 "criando o ambiente Python em $Destino\.venv"
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { Parar "não achei o lançador do Python (o comando  py). Instale o Python 3.13 pelo python.org e rode de novo." }
& py -3.13 -c "import sys" | Out-Null
if ($LASTEXITCODE -ne 0) { Parar "não achei o Python 3.13 (o comando  py -3.13). Instale pelo python.org e rode de novo." }
& py -3.13 -m venv --prompt lastrea "$Destino\.venv"
if ($LASTEXITCODE -ne 0) { Parar "o  py -3.13 -m venv  falhou." }
$python = "$Destino\.venv\Scripts\python.exe"
Write-Host "  ok: $(& $python --version)"

# ---------------------------------------------------------------------------------------------------- 5
Passo 5 "instalando o requirements.txt (alguns minutos)"
Set-Location $Destino
& $python -m pip install --upgrade pip --quiet
& $python -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) {
    Parar "o pip não instalou tudo. Se ele disse 'from versions: none', veja o COMO_EXECUTAR.md, seção 2 (o pip.ini). Depois, rode de novo a partir do passo 5:  cd $Destino;  .venv\Scripts\python -m pip install -r requirements.txt"
}
Write-Host "  ok: instalado"

# ---------------------------------------------------------------------------------------------------- 6
Passo 6 "rodando o testes\verificar.py (3 a 5 minutos)"
& $python testes\verificar.py
if ($LASTEXITCODE -ne 0) { Parar "o verificar não terminou em 'tudo ok' (acima, o que falhou). A pasta antiga continua intacta." }

# ---------------------------------------------------------------------------------------------------- 7
Passo 7 "a Lastrea está em $Destino e passou no verificar"
if (Test-Path $venvAntigo) {
    $resposta = Read-Host "  Apagar o ambiente antigo $venvAntigo agora? (s/n)"
    if ($resposta -eq 's') {
        $abertos = Get-Process python, pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$venvAntigo\*" }
        if ($abertos) { Write-Host "  não apaguei: há um Python rodando desse ambiente (feche os terminais e o VS Code e apague depois: Remove-Item -Recurse -Force $venvAntigo)" -ForegroundColor Yellow }
        else { Remove-Item -Recurse -Force $venvAntigo; Write-Host "  apagado: $venvAntigo" }
    }
}
Write-Host "`n  Antes de apagar a pasta antiga, tire-a do GitHub Desktop (Repository > Remove) e adicione a nova"
Write-Host "  (File > Add local repository > $Destino). Feche o VS Code e os terminais que estejam nela."
$resposta = Read-Host "  Apagar a pasta antiga $origem agora? Ela vai para a lixeira do OneDrive (s/n)"
if ($resposta -eq 's') {
    Set-Location $Destino
    try { Remove-Item -Recurse -Force $origem; Write-Host "  apagada: $origem" }
    catch { Write-Host "  não deu para apagar tudo (algum programa a está usando): feche-o e apague pelo Explorador. $_" -ForegroundColor Yellow }
}
Write-Host "`nPronto. Daqui em diante, cada terminal começa com:" -ForegroundColor Green
Write-Host "  cd $Destino"
Write-Host "  .venv\Scripts\Activate.ps1          (o terminal mostra (lastrea) no começo da linha)"
Write-Host "No app do Claude, conecte a pasta $Destino no lugar da antiga."
