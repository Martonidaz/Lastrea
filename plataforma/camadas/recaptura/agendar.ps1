# Agenda a recaptura diaria (R1) no Agendador de Tarefas do Windows: todo dia as 7h13 ou, se o notebook estiver
# desligado nessa hora, assim que ligar (e so com rede). E o equivalente local de um job agendado do Databricks.
# Quem decide agendar e o Daniel: este script cria uma tarefa permanente no Windows. Nao agende antes da rodada
# unica do estudo 2 nem da defesa: nada pode disputar a CPU e o Ollama durante a rodada (academico\pesquisa\estudo2\LEIA-ME.md).
#   Agendar:    powershell -ExecutionPolicy Bypass -File plataforma\camadas\recaptura\agendar.ps1
#   Desagendar: powershell -ExecutionPolicy Bypass -File plataforma\camadas\recaptura\agendar.ps1 -Remover
param([switch]$Remover)
$nome = "Lastrea - recaptura diaria"
if ($Remover) { Unregister-ScheduledTask -TaskName $nome -Confirm:$false; Write-Host "Tarefa removida."; exit 0 }
$acao = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-ExecutionPolicy RemoteSigned -WindowStyle Hidden -File `"$PSScriptRoot\rodar.ps1`""
$gatilho = New-ScheduledTaskTrigger -Daily -At 7:13am
$regras = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName $nome -Action $acao -Trigger $gatilho -Settings $regras -Force `
    -Description "TCC Lastrea: baixa as 4 fontes, compara o SHA-256 e poe em quarentena as unidades que mudaram" | Out-Null
Write-Host "Agendada: '$nome', todo dia as 7h13. Registro: plataforma\camadas\recaptura\recaptura.log"
