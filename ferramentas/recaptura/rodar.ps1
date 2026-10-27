# O que a tarefa agendada roda todo dia: a recaptura das fontes (R1) e a Selic (R2), com o registro em
# ferramentas\recaptura\recaptura.log.
$raiz = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $raiz
if (Test-Path "C:\venvs\tcc\Scripts\Activate.ps1") { & "C:\venvs\tcc\Scripts\Activate.ps1" }
"===== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 "$PSScriptRoot\recaptura.log"
python ferramentas\recaptura\recapturar.py 2>&1 | Out-File -Append -Encoding utf8 "$PSScriptRoot\recaptura.log"
python ferramentas\selic\selic.py atualizar 2>&1 | Out-File -Append -Encoding utf8 "$PSScriptRoot\recaptura.log"
