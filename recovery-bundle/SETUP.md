# SSOT Recovery Setup (Nieuwe PC)

## Doel
Deze map bevat de minimale client-config om opnieuw te kunnen werken met:
- nas
- devcontainer

## Stap 1 — SSH client
Gebruik bestaande ssh.exe of installeer OpenSSH indien toegestaan.

## Stap 2 — SSH key
Plaats je private key als:
~/.ssh/id_ed25519

## Stap 3 — SSH config
Kopieer bestand `ssh_config` naar:
~/.ssh/config

## Stap 4 — PowerShell profiel
Voeg de inhoud van `powershell_profile.ps1` toe aan je PowerShell profiel ($PROFILE).

## Stap 5 — testen
In PowerShell:

nas
devcontainer

## Verwacht resultaat
- `nas` opent SSH naar de NAS
- `devcontainer` opent SSH naar de container
