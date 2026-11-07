# Roda os passos de 24/10 do estudo 2 (pesquisa/estudo2/PROTOCOLO.md, secao 5). Para no primeiro erro.
# Uso (PowerShell): powershell -ExecutionPolicy Bypass -File "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea\_rodar_estudo2.ps1"
# O log fica em _rodar_estudo2.log, nesta pasta (o Claude acompanha por ele). Pode apagar os dois arquivos no fim.
Set-Location "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea"
Start-Transcript -Path ".\_rodar_estudo2.log" -Force | Out-Null

function Passo([string]$nome, [scriptblock]$bloco) {
    Write-Host "`n===== $nome  ($(Get-Date -Format 'HH:mm:ss'))"
    & $bloco
    if ($LASTEXITCODE -ne 0) { Write-Host "FALHOU: $nome (codigo $LASTEXITCODE)"; Stop-Transcript | Out-Null; exit 1 }
}

if (Test-Path "C:\venvs\tcc\Scripts\Activate.ps1") { & "C:\venvs\tcc\Scripts\Activate.ps1" }
Passo "python do ambiente" { python -c "import sys; print(sys.executable, sys.version)" }
Passo "git pull (main)" { git pull }
Passo "git switch tcc16-objetividade" { git switch tcc16-objetividade }
Passo "git pull (ramo)" { git pull }
Passo "pip install" { python -m pip install -r requirements.txt }
Passo "verificar.py (tem de dar tudo ok)" { python testes\verificar.py }
Passo "tag estudo2-congelado" { git tag -f estudo2-congelado 9b9e2d5 }
Passo "push da tag" { git push origin estudo2-congelado }
Passo "versao do Ollama (o estudo 1 usou a 0.40.3)" { ollama --version }
Passo "ollama pull llama3.1:8b (~4,9 GB)" { ollama pull llama3.1:8b }
Passo "ollama pull gemma2:9b (~5,4 GB)" { ollama pull gemma2:9b }
Passo "gerar as candidatas (1 a 1,5 h)" { python pesquisa\estudo2\estudo2.py gerar --modelo llama3.1:8b }
Write-Host "`n===== FIM: tudo rodou ($(Get-Date -Format 'HH:mm:ss'))"
Stop-Transcript | Out-Null
