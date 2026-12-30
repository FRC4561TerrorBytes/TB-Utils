$ErrorActionPreference = "Stop"

$remoteIp = "10.45.61.2"
$sshPort = 22
$pollIntervalSeconds = 3
$copyScript = Join-Path $PSScriptRoot "CopySCLogs.ps1"

function Test-TcpPort {
    param(
        [string]$Address,
        [int]$Port,
        [int]$TimeoutMilliseconds = 1000
    )

    $client = New-Object System.Net.Sockets.TcpClient
    $asyncResult = $null

    try {
        $asyncResult = $client.BeginConnect($Address, $Port, $null, $null)
        if (-not $asyncResult.AsyncWaitHandle.WaitOne($TimeoutMilliseconds)) {
            return $false
        }

        $client.EndConnect($asyncResult)
        return $true
    }
    catch {
        return $false
    }
    finally {
        if ($asyncResult) {
            $asyncResult.AsyncWaitHandle.Close()
        }
        $client.Close()
    }
}

Write-Host "Watching for SSH at ${remoteIp}:$sshPort..."

while ($true) {
    while (-not (Test-TcpPort -Address $remoteIp -Port $sshPort)) {
        Start-Sleep -Seconds $pollIntervalSeconds
    }

    Write-Host "SSH is available at ${remoteIp}:$sshPort. Starting log copy."
    & $copyScript -NoPause

    Write-Host "Waiting for ${remoteIp} to disconnect..."
    while (Test-TcpPort -Address $remoteIp -Port $sshPort) {
        Start-Sleep -Seconds $pollIntervalSeconds
    }
}
