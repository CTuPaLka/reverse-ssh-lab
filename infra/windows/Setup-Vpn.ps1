[CmdletBinding(SupportsShouldProcess)]
param([switch]$Apply, [switch]$Unattended)
$ErrorActionPreference = 'Stop'
$cli = Join-Path $env:ProgramFiles 'Tailscale\tailscale.exe'
if (!(Test-Path $cli)) { throw 'Install Tailscale first' }
if ($Apply -and $PSCmdlet.ShouldProcess('Tailscale', 'Update local preferences')) {
    $flags = @('set','--accept-dns=false','--accept-routes=false')
    if ($Unattended) { $flags += '--unattended=true' }
    & $cli @flags
    if ($LASTEXITCODE) { throw 'tailscale set failed' }
}
Get-Service Tailscale | Select-Object Status,StartType
& $cli ip -4
if ($LASTEXITCODE) { throw 'Check Tailscale sign-in' }
