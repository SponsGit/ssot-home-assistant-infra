# Devcontainer + SSOT Setup

## Architectuur

- NAS = single source of truth
- Devcontainer = runtime omgeving
- HA = target systeem
- Recovery bundle = client bootstrap

## Belangrijk

Deze setup is:
- PC onafhankelijk
- reproduceerbaar
- veilig (met juiste rechten)

## Startpunten

- Recovery: recovery-bundle/SETUP.md
- SSOT scripts: /ssot
- Devcontainer build: Dockerfile

## Operationeel runbook

- [Devcontainer-image lifecycle, cutover en rollback](DEVCONTAINER_LIFECYCLE.md)
