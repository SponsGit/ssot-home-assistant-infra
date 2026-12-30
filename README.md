# Devcontainer + SSOT Setup

## Architectuur

- NAS = single source of truth
- Devcontainer = runtime omgeving
- HA = target systeem
- Recovery bundle = client bootstrap

## Productie-isolatie bij oplevering

Volg vóór iedere voorbereiding de [Git- en opslaggrens](PRODUCTION_GIT_BOUNDARY.md).
Het gedeelde pad blijft bestemd voor de bestaande DSM-uitvoering.
Gebruik voor ontwikkeling per lane een onafhankelijke clone rechtstreeks
vanaf GitHub. De historische launcher met brede schrijfbare koppeling en
verwijderstap is uitgesloten van deze overdracht. Iedere wijziging aan
hostrechten, bindmounts of de container vereist afzonderlijke toestemming.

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
