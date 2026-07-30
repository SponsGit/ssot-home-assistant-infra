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

## Stap 6 — GitHub CLI in de devcontainer

De devcontainerimage bevat de officiële GitHub CLI als `gh`.

Controleer na het openen van de devcontainer:

    gh --version
    gh auth status --hostname github.com

Wanneer nog geen authenticatie bestaat:

    gh auth login \
      --hostname github.com \
      --git-protocol ssh \
      --web \
      --skip-ssh-key

De authenticatie is persoonlijk voor gebruiker `dev`. Een OAuth-token mag nooit
in de Dockerfile, containerimage, recoverybundle of Git-repository worden
opgenomen.

Wanneer geen systeemcredentialstore beschikbaar is, kan GitHub CLI het token
opslaan in:

    /home/dev/.config/gh/hosts.yml

Beperk de toegangsrechten:

    chmod 700 /home/dev/.config /home/dev/.config/gh
    chmod 600 /home/dev/.config/gh/hosts.yml

Controleer zonder het token te tonen:

    gh auth status --hostname github.com
    stat -c '%a %U:%G %n' \
      /home/dev/.config/gh \
      /home/dev/.config/gh/hosts.yml

Gebruik nooit:

    gh auth status --show-token

Wanneer `/home/dev` bij containerreplacement niet persistent is, moet de
interactieve login opnieuw worden uitgevoerd.
