
# Recovery & Portability

## Recovery bundle locatie
/volume1/docker/devcontainer-build/recovery-bundle

## Inhoud
- powershell_profile.ps1 → CLI shortcuts (nas, devcontainer)
- ssh_config → SSH configuratie
- secrets/id_ed25519 → private key (beveiligd)
- SETUP.md → quickstart nieuwe PC

## Nieuwe PC setup (samenvatting)

1. SSH key plaatsen:
   ~/.ssh/id_ed25519

2. SSH config:
   ~/.ssh/config

3. PowerShell profiel:
   $PROFILE

4. Test:
   nas
   devcontainer

## Belangrijk
- SSOT draait volledig op NAS
- PC is enkel client
- Geen afhankelijkheid van lokale C-schijf

