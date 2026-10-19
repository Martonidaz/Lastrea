# Sobe o chat da Lastrea (o Open WebUI, para o usuario comum) neste computador, sem Docker.
#
#   powershell -ExecutionPolicy Bypass -File .\iniciar_webui.ps1
#
# Antes: na pasta TCC, `python -m plataforma.autenticacao` (cria o .env desta pasta) e a API da base no ar
# (`python -m plataforma.servico`, em outro terminal). Depois abra http://localhost:3000. Parar: Ctrl+C.
#
# Na primeira vez, cria um ambiente Python 3.12 (ou 3.11; o Open WebUI ainda nao roda no 3.13) e instala o
# Open WebUI nele: alguns GB e alguns minutos. Sem o py (o lancador do Python), usa o uv, que baixa o 3.12.
# O ambiente e os dados do chat (contas, conversas) ficam em
# %LOCALAPPDATA%\tcc-open-webui, fora da pasta TCC: o OneDrive nao precisa sincronizar gigabytes, e o banco
# do chat (com os hashes das senhas) nao vai para a nuvem.
$ErrorActionPreference = "Stop"
$Versao = "0.12.3"                                   # a versao testada com a plataforma
$Pasta = Join-Path $env:LOCALAPPDATA "tcc-open-webui"
$Venv = Join-Path $Pasta "venv"
$Env_ = Join-Path $PSScriptRoot ".env"

if (-not (Test-Path $Env_)) {
    throw "Falta $Env_ : rode antes, na pasta TCC, python -m plataforma.autenticacao"
}

$Python = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Python)) {
    New-Item -ItemType Directory -Force -Path $Pasta | Out-Null
    $Lancador = $null
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in @("3.12", "3.11")) {
            # no PowerShell 5.1, um aviso do py no stderr viraria erro fatal: o try deixa seguir para a proxima
            try { & py "-$v" -c "import sys" 2>$null; if ($LASTEXITCODE -eq 0) { $Lancador = $v; break } } catch { }
        }
    }
    if ($Lancador) {
        Write-Host "Criando o ambiente com Python $Lancador em $Venv ..."
        & py "-$Lancador" -m venv $Venv
        & $Python -m pip install --upgrade pip
        Write-Host "Instalando o Open WebUI $Versao (alguns minutos) ..."
        & $Python -m pip install "open-webui==$Versao"
    } else {
        # Sem o py com 3.12 ou 3.11: o uv baixa um Python 3.12 so para este ambiente, sem instalar nada no
        # sistema. Usa o python deste terminal (o ambiente do TCC) so para instalar o uv.
        Write-Host "Sem o Python 3.12 pelo py: o uv vai baixar um Python 3.12 so para o chat ..."
        & python -m pip install --quiet uv
        if ($LASTEXITCODE -ne 0) { throw "Nao consegui instalar o uv. Instale o Python 3.12 do python.org (com o 'py launcher') e rode de novo." }
        & python -m uv venv --python 3.12 --seed $Venv
        if ($LASTEXITCODE -ne 0) { throw "O uv nao criou o ambiente com o Python 3.12 (veja as mensagens acima)." }
        Write-Host "Instalando o Open WebUI $Versao (alguns minutos) ..."
        & python -m uv pip install --python $Python "open-webui==$Versao"
    }
    if ($LASTEXITCODE -ne 0) { throw "A instalacao do Open WebUI falhou (veja as mensagens acima)." }
}

# A configuracao: cada linha CHAVE=valor do .env vira uma variavel de ambiente deste terminal
foreach ($linha in Get-Content -Encoding UTF8 $Env_) {
    $linha = $linha.Trim()
    if ($linha -and -not $linha.StartsWith("#") -and $linha.Contains("=")) {
        $i = $linha.IndexOf("=")
        [Environment]::SetEnvironmentVariable($linha.Substring(0, $i).Trim(), $linha.Substring($i + 1).Trim(), "Process")
    }
}
# O Open WebUI carregaria na partida um modelo proprio de busca em documentos, que a plataforma nao usa
# (o envio de arquivos esta desligado); sem internet (OFFLINE_MODE), isso aparece como erro no terminal.
# Com o motor "ollama", ele nao carrega nada na partida.
if (-not $env:RAG_EMBEDDING_ENGINE) { $env:RAG_EMBEDDING_ENGINE = "ollama" }
# O nome do sistema no topo do chat e na aba do navegador; o Open WebUI acrescenta " (Open WebUI)", como pede
# a licenca dele. Um WEBUI_NAME no .env vence este padrao.
if (-not $env:WEBUI_NAME) { $env:WEBUI_NAME = "Lastrea" }
$env:DATA_DIR = Join-Path $Pasta "dados"
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

Write-Host "Open WebUI em http://127.0.0.1:3000: abra quando aparecer a linha 'Uvicorn running' (Ctrl+C para parar). A primeira conta criada vira administradora."
& (Join-Path $Venv "Scripts\open-webui.exe") serve --host 127.0.0.1 --port 3000
