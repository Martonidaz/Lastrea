# Parte 5 (25/10, desvio 3 aprovado): 2a passada das candidatas com resposta, as sem resposta com o prompt novo,
# o filtro de parafrases e o 2o conferente nas candidatas novas. O que ja foi feito vem do diario (nada se repete).
# Retomavel: se cair, rode de novo o mesmo comando.
# Uso: powershell -ExecutionPolicy Bypass -File "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea\_rodar_estudo2_parte5.ps1"
Set-Location "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea"
Start-Transcript -Path ".\_rodar_estudo2_parte5.log" -Append | Out-Null
function Passo([string]$nome, [scriptblock]$bloco) {
    Write-Host "`n===== $nome  ($(Get-Date -Format 'HH:mm:ss'))"
    & $bloco
    if ($LASTEXITCODE -ne 0) { Write-Host "FALHOU: $nome (codigo $LASTEXITCODE). Rode este script de novo: ele retoma."; Stop-Transcript | Out-Null; exit 1 }
}
if (Test-Path "C:\venvs\tcc\Scripts\Activate.ps1") { & "C:\venvs\tcc\Scripts\Activate.ps1" }
Passo "trazer o codigo do desvio 3 (git pull)" { git pull --ff-only origin tcc16-objetividade }
Passo "teste do estudo 2 (com um modelo falso)" { python testes\test_estudo2.py }
function OllamaNoAr { try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 3 } catch { $null } }
if (-not (OllamaNoAr)) {
    Write-Host "Abrindo o servidor do Ollama..."
    Start-Process "ollama" -ArgumentList "serve" -WindowStyle Hidden
    foreach ($i in 1..30) { Start-Sleep -Seconds 2; if (OllamaNoAr) { break } }
}
$v = OllamaNoAr
if (-not $v) { Write-Host "FALHOU: o Ollama nao respondeu em 60 s. Abra o aplicativo Ollama e rode este script de novo."; Stop-Transcript | Out-Null; exit 1 }
Write-Host "Ollama no ar, versao $($v.version)"
Passo "gerar: 2a passada (~2,5 h) e as sem resposta (~1,5 h)" { python experimento2\estudo2.py gerar --modelo llama3.1:8b }
Passo "parafrases (bge-m3, poucos minutos)" { python experimento2\estudo2.py parafrases }
Passo "2o conferente nas candidatas (so as novas vao ao gemma2:9b, ~1,5 a 2 h)" { python experimento2\estudo2.py segundo --modelo gemma2:9b }
Write-Host "`n===== FIM ($(Get-Date -Format 'HH:mm:ss')). Proximo passo (o Daniel): python experimento2\estudo2.py conferir"
Stop-Transcript | Out-Null
