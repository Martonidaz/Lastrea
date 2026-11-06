# Parte 3: espera a parte 2 terminar (candidatas geradas) e roda, sem precisar de ninguem:
#   1) o filtro de parafrases (bge-m3), 2) o 2o conferente (gemma2:9b, cego ao gabarito) nas candidatas novas,
#   3) o 2o conferente nas 106 do estudo 1. Pode demorar varias horas (CPU): deixe rodando a noite.
# Uso: powershell -ExecutionPolicy Bypass -File "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea\_rodar_estudo2_parte3.ps1"
Set-Location "C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea"
Start-Transcript -Path ".\_rodar_estudo2_parte3.log" -Force | Out-Null
function Passo([string]$nome, [scriptblock]$bloco) {
    Write-Host "`n===== $nome  ($(Get-Date -Format 'HH:mm:ss'))"
    & $bloco
    if ($LASTEXITCODE -ne 0) { Write-Host "FALHOU: $nome (codigo $LASTEXITCODE)"; Stop-Transcript | Out-Null; exit 1 }
}
if (Test-Path "C:\venvs\tcc\Scripts\Activate.ps1") { & "C:\venvs\tcc\Scripts\Activate.ps1" }
Write-Host "Esperando a parte 2 terminar (o arquivo pesquisa\estudo2\candidatas.jsonl)..."
while (-not (Test-Path ".\experimento2\candidatas.jsonl")) {
    if ((Test-Path ".\_rodar_estudo2_parte2.log") -and (Select-String -Path ".\_rodar_estudo2_parte2.log" -Pattern "FALHOU" -Quiet)) {
        Write-Host "A parte 2 falhou: veja _rodar_estudo2_parte2.log"; Stop-Transcript | Out-Null; exit 1 }
    Start-Sleep -Seconds 60
}
Start-Sleep -Seconds 10
Passo "parafrases (bge-m3)" { python pesquisa\estudo2\estudo2.py parafrases }
Passo "2o conferente nas candidatas novas (gemma2:9b)" { python pesquisa\estudo2\estudo2.py segundo --modelo gemma2:9b }
Passo "2o conferente nas 106 do estudo 1 (gemma2:9b)" { python pesquisa\estudo2\estudo2.py segundo --modelo gemma2:9b --estudo1 }
Write-Host "`n===== FIM da parte 3 ($(Get-Date -Format 'HH:mm:ss')). Proximo passo: python pesquisa\estudo2\estudo2.py conferir (o Daniel)."
Stop-Transcript | Out-Null
