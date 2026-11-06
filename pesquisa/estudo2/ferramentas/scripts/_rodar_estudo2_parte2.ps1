# Parte 2 (a parte 1 parou porque o Ollama nao estava aberto). Abre o Ollama se preciso, baixa os modelos e gera.
# Uso: powershell -ExecutionPolicy Bypass -File "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea\_rodar_estudo2_parte2.ps1"
Set-Location "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea"
Start-Transcript -Path ".\_rodar_estudo2_parte2.log" -Force | Out-Null
function Passo([string]$nome, [scriptblock]$bloco) {
    Write-Host "`n===== $nome  ($(Get-Date -Format 'HH:mm:ss'))"
    & $bloco
    if ($LASTEXITCODE -ne 0) { Write-Host "FALHOU: $nome (codigo $LASTEXITCODE)"; Stop-Transcript | Out-Null; exit 1 }
}
if (Test-Path "C:\venvs\tcc\Scripts\Activate.ps1") { & "C:\venvs\tcc\Scripts\Activate.ps1" }
function OllamaNoAr { try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 3 } catch { $null } }
if (-not (OllamaNoAr)) {
    Write-Host "Abrindo o servidor do Ollama..."
    Start-Process "ollama" -ArgumentList "serve" -WindowStyle Hidden
    foreach ($i in 1..30) { Start-Sleep -Seconds 2; if (OllamaNoAr) { break } }
}
$v = OllamaNoAr
if (-not $v) { Write-Host "FALHOU: o Ollama nao respondeu em 60 s. Abra o aplicativo Ollama e rode este script de novo."; Stop-Transcript | Out-Null; exit 1 }
Write-Host "Servidor do Ollama no ar, versao $($v.version) (o estudo 1 usou a 0.40.3; desvio registrado no protocolo)"
Passo "ollama pull llama3.1:8b (~4,9 GB)" { ollama pull llama3.1:8b }
Passo "ollama pull gemma2:9b (~5,4 GB)" { ollama pull gemma2:9b }
Passo "modelos instalados" { ollama list }
Passo "gerar as candidatas (1 a 1,5 h)" { python pesquisa\estudo2\estudo2.py gerar --modelo llama3.1:8b }
Write-Host "`n===== FIM: candidatas geradas ($(Get-Date -Format 'HH:mm:ss'))"
Stop-Transcript | Out-Null
