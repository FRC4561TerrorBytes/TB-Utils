param(
    [switch]$NoPause
)

$ErrorActionPreference = "Stop"

$remoteIps = @("10.45.61.2") #(robot.local)
$remoteDirectory = "/u"
$localDirectory = "C:\Users\Documents\FRCLogs"
$sshUsername = "admin" #systemcore
$retryDelaySeconds = 1

$sshCommand = Get-Command ssh.exe -ErrorAction Stop
$scpCommand = Get-Command scp.exe -ErrorAction Stop
$sshPath = $sshCommand.Source
$scpPath = $scpCommand.Source

New-Item -ItemType Directory -Path $localDirectory -Force | Out-Null
$localRoot = [System.IO.Path]::GetFullPath($localDirectory).TrimEnd("\") + "\"
$remotePrefix = $remoteDirectory.TrimEnd("/") + "/"
$remoteCommand = "find $remoteDirectory -type f -print"

while ($true) {
    $connectionSucceeded = $false

    foreach ($robotIp in $remoteIps) {
        $target = "$sshUsername@$robotIp"

        try {
            Write-Host "Connecting to RoboRIO at $robotIp..."
            $remoteFiles = @(& $sshPath -q -o ConnectTimeout=10 $target $remoteCommand)
            if ($LASTEXITCODE -ne 0) {
                throw "SSH file listing failed with exit code $LASTEXITCODE."
            }

            $copiedCount = 0
            $skippedCount = 0

            foreach ($remoteFile in $remoteFiles) {
                if ([string]::IsNullOrWhiteSpace($remoteFile)) {
                    continue
                }
                if (-not $remoteFile.StartsWith($remotePrefix, [StringComparison]::Ordinal)) {
                    throw "Unexpected remote path returned: $remoteFile"
                }

                $relativePath = $remoteFile.Substring($remotePrefix.Length).Replace(
                    "/", [System.IO.Path]::DirectorySeparatorChar
                )
                $localFile = [System.IO.Path]::GetFullPath(
                    [System.IO.Path]::Combine($localDirectory, $relativePath)
                )
                if (-not $localFile.StartsWith($localRoot, [StringComparison]::OrdinalIgnoreCase)) {
                    throw "Remote path resolves outside the destination: $remoteFile"
                }

                if (Test-Path -LiteralPath $localFile -PathType Leaf) {
                    Write-Host "Skipping existing file: $localFile"
                    $skippedCount++
                    continue
                }
                if (Test-Path -LiteralPath $localFile) {
                    throw "Destination exists but is not a file: $localFile"
                }

                $parentDirectory = [System.IO.Path]::GetDirectoryName($localFile)
                New-Item -ItemType Directory -Path $parentDirectory -Force | Out-Null

                $quotedRemoteFile = "'" + $remoteFile.Replace("'", "'\''") + "'"
                # Legacy SCP matches the transfer protocol used by the Python version.
                & $scpPath -q -O "${target}:$quotedRemoteFile" $localFile
                if ($LASTEXITCODE -ne 0) {
                    throw "SCP failed for $remoteFile with exit code $LASTEXITCODE."
                }
                Write-Host "Copied: $remoteFile"
                $copiedCount++
            }

            Write-Host "Copied $copiedCount new files and skipped $skippedCount existing files in $localDirectory"
            $connectionSucceeded = $true
            break
        }
        catch {
            Write-Host "Failed to copy files from ${robotIp}: $($_.Exception.Message)"
        }
    }

    if ($connectionSucceeded) {
        break
    }

    Write-Host "Retrying in $retryDelaySeconds seconds..."
    Start-Sleep -Seconds $retryDelaySeconds
}

if (-not $NoPause) {
    Read-Host "Press Enter to exit"
}
