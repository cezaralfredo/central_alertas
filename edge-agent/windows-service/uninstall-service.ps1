# ==============================================================================
# Remove o Serviço / Tarefa Agendada do QOS Tec Edge Agent no Windows
# ==============================================================================
param(
    [string]$StationCode = "POSTO-ALDEOTA-01"
)
$TaskName = "QOSTec_EdgeAgent_$StationCode"
Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Write-Host "Serviço $TaskName removido com sucesso." -ForegroundColor Yellow
