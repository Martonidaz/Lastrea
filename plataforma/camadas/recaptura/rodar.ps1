# O que a tarefa agendada roda todo dia: a recaptura das fontes (R1) e a Selic (R2), com o registro em
# plataforma\camadas\recaptura\recaptura.log. Sai com o código da recaptura (0 igual; 1 erro; 2 mudança em quarentena),
# para o Agendador de Tarefas mostrar quando algo deu errado (antes, saía sempre com 0).
$raiz = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $raiz
$python = "$raiz\venv\Scripts\python.exe"                 # o ambiente dentro do repositório (desde 01/11)
if (-not (Test-Path $python)) { $python = "$raiz\.venv\Scripts\python.exe" }
if (-not (Test-Path $python)) { $python = "C:\venvs\tcc\Scripts\python.exe" }   # o de antes
if (-not (Test-Path $python)) { $python = "python" }      # sem o ambiente do TCC, o python do PATH
$log = "$PSScriptRoot\recaptura.log"
"===== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
& $python plataforma\camadas\recaptura\recapturar.py 2>&1 | Out-File -Append -Encoding utf8 $log
$codigo = $LASTEXITCODE
& $python dominio\corretora\selic\selic.py atualizar 2>&1 | Out-File -Append -Encoding utf8 $log
if ($LASTEXITCODE -ne 0 -and $codigo -eq 0) { $codigo = 1 }
"código de saída: $codigo" | Out-File -Append -Encoding utf8 $log
exit $codigo
