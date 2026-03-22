$ErrorActionPreference = "Stop"

Write-Host "== SSOT client setup =="

$bundleDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$userHome = $HOME
$sshDir = Join-Path $userHome ".ssh"
$profilePath = $PROFILE
$profileDir = Split-Path $profilePath -Parent
$userSshExeDir = Join-Path $userHome "ssh"

Write-Host "Bundle directory: $bundleDir"
Write-Host "User home:        $userHome"
Write-Host ""

# 1. Create directories
New-Item -ItemType Directory -Force $sshDir | Out-Null
New-Item -ItemType Directory -Force $profileDir | Out-Null
New-Item -ItemType Directory -Force $userSshExeDir | Out-Null

# 2. Install SSH config
Copy-Item (Join-Path $bundleDir "ssh_config") (Join-Path $sshDir "config") -Force
Write-Host "OK: SSH config installed"

# 3. Install PowerShell profile
Copy-Item (Join-Path $bundleDir "powershell_profile.ps1") $profilePath -Force
Write-Host "OK: PowerShell profile installed"

# 4. Install private key
$keySource = Join-Path $bundleDir "secrets\id_ed25519"
$keyTarget = Join-Path $sshDir "id_ed25519"

if (Test-Path $keySource) {
    Copy-Item $keySource $keyTarget -Force
    Write-Host "OK: Private key installed"
} else {
    Write-Host "WARNING: No private key found"
}

# 5. Install ssh.exe
$sshSource = Join-Path $bundleDir "ssh\ssh.exe"
$sshTarget = Join-Path $userSshExeDir "ssh.exe"

if (Test-Path $sshSource) {
    Copy-Item $sshSource $sshTarget -Force
    Write-Host "OK: ssh.exe installed"
} else {
    Write-Host "WARNING: ssh.exe not found in bundle"
}

Write-Host ""
Write-Host "Setup complete."
Write-Host "Restart PowerShell and test:"
Write-Host "nas"
Write-Host "devcontainer"
