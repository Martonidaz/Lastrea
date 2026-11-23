# O que a tarefa agendada roda todo dia: a recaptura das fontes (R1) e a Selic (R2), com o registro em
# data\recapture\recaptura.log. Sai com o código da recaptura (0 igual; 1 erro; 2 mudança em quarentena),
# para o Agendador de Tarefas mostrar quando algo deu errado.
# 23/11 (doc 38): a raiz vem do Git, e os programas rodam como módulos do pacote instalado (pip install -e .).
$raiz = (& git -C $PSScriptRoot rev-parse --show-toplevel).Replace('/', '\')
Set-Location $raiz
$python = "$raiz\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }      # sem o venv do repositório, o python do PATH
New-Item -ItemType Directory -Force "$raiz\data\recapture" | Out-Null
$log = "$raiz\data\recapture\recaptura.log"
"===== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append -Encoding utf8 $log
& $python -m lastrea.layers.recapture.recapture 2>&1 | Out-File -Append -Encoding utf8 $log
$codigo = $LASTEXITCODE
& $python -m lastrea.domain.brokerage.selic.selic atualizar 2>&1 | Out-File -Append -Encoding utf8 $log
if ($LASTEXITCODE -ne 0 -and $codigo -eq 0) { $codigo = 1 }
"código de saída: $codigo" | Out-File -Append -Encoding utf8 $log
exit $codigo
