# Devcontainer-image lifecycle

## Authority

De canonieke gewenste toestand staat in:

- repository: `SponsGit/ssot-home-assistant-infra`;
- branch: `main`.

De persistente Synology-checkout is de build- en uitvoeringscontext:

`/volume1/docker/devcontainer-build/infra-main`

Imagebuilds, containeracties, rollback en cleanup vereisen afzonderlijke
expliciete toestemming.

## Productie-isolatie bij oplevering

Volg vóór iedere voorbereiding de [Git- en opslaggrens](PRODUCTION_GIT_BOUNDARY.md).
Het gedeelde pad blijft bestemd voor de bestaande DSM-uitvoering.
Gebruik voor ontwikkeling per lane een onafhankelijke clone rechtstreeks
vanaf GitHub. De historische launcher met brede schrijfbare koppeling en
verwijderstap is uitgesloten van deze overdracht. Iedere wijziging aan
hostrechten, bindmounts of de container vereist afzonderlijke toestemming.

## Repositorypreflight

Controleer vóór wijzigingen:

- actuele `origin/main`;
- schone working tree;
- open issues en pull requests;
- recent gemergede scope-overlap;
- branch, upstream en exacte diffscope.

Ga niet verder bij drift, lokale wijzigingen, overlap of een mergeconflict.

## Imagebuild

Bouw uitsluitend vanuit de persistente Synology-checkout.

Gebruik:

- een commitgebonden imagetag;
- de absolute Dockerbinary `/usr/local/bin/docker`;
- een bewaard buildlog;
- de volledige commit-SHA;
- de Dockerfileblob;
- het resulterende image-ID.

Een mutable productietag is geen voldoende auditbinding.

## Geïsoleerde smokevalidatie

Een smokecontainer moet:

- restart policy `no` hebben;
- nul mounts hebben;
- uitsluitend een vrije loopbackpoort gebruiken;
- geen GitHub-authenticatie, HA-secret of `/ssot/.git` bevatten.

Valideer minimaal:

- image-ID en Ubuntu-baseline;
- gebruiker `dev` met UID/GID `1026:1026`;
- `sshd -t` en de productie-`sshd_config`;
- GitHub CLI, Node.js, npm en operationele tools;
- Python YAML-import en tijdelijke venv;
- wrappers: byte-identiek, mode `0755`, eigenaar `0:0`.

Op Ubuntu levert `bat` het commando `batcat` en `fd-find` het commando
`fdfind`.

## Productieaudit

Bewaar vóór cutover container- en image-inspects onder:

`/volume1/docker/devcontainer-build/rollback`

Leg vast:

- container-ID en image-ID;
- command en restart policy;
- poorten, netwerk en resources;
- labels en mounts;
- bestaan van alle hostmountbronnen;
- SHA-256 van de auditbestanden.

De verwachte Ubuntu-labels zijn:

- `org.opencontainers.image.ref.name=ubuntu`
- `org.opencontainers.image.version=24.04`

Bij mountvergelijking moeten lege regels vóór sortering worden verwijderd:

`sed '/^[[:space:]]*$/d'`

## AuthorizedKeys-contract

`/etc/ssh/authorized_keys` is een directory.

De configuratie gebruikt:

`AuthorizedKeysFile /etc/ssh/authorized_keys/%u`

Voor gebruiker `dev` is het effectieve bestand:

`/etc/ssh/authorized_keys/dev`

Valideer de directory en keyfile afzonderlijk. Verwacht respectievelijk mode
`0755` en `0600`. Gebruik geen gate die de directory als regulier bestand
behandelt.

## Productiecutover

Start een cutover nooit vanuit VS Code Remote SSH of een shell die afhankelijk
is van `dev-ubuntu`.

Gebruik een onafhankelijke interactieve Windows PowerShell-SSH-sessie naar de
Synology-host en gebruik daar `/usr/local/bin/docker`.

De cutover moet:

1. alle preflightgates uitvoeren;
2. auditbewijs opslaan;
3. de oude container onder een unieke rollbacknaam behouden;
4. de nieuwe container met exact dezelfde productieconfiguratie maken;
5. image, command, poort, mounts, labels en restart policy controleren;
6. bij iedere gatefout automatisch terugrollen;
7. stoppen vóór cleanup.

Een tijdelijk script onder `/tmp` is geen canonieke bron.

## Rollback

Rollback moet fail-closed aantonen:

- productiecontainernaam `dev-ubuntu`;
- oude imagebinding;
- running status;
- restart policy;
- poortbinding `2222:22`;
- exacte mounts;
- geldige SSH-configuratie.

Verwijder tijdens rollbackdiagnose geen containers, images of auditbestanden.

## Post-cutovervalidatie

Controleer:

- containerstatus en restart count;
- exacte imagebinding;
- restart policy `always`;
- poort `2222`;
- mounts en `sshd -t`;
- VS Code-reconnect;
- GitHub-authenticatie zonder tokenweergave;
- `/ssot`-status;
- operationele tools;
- Codexcommand en versie.

Een SSH-sessie die in `/home/dev` start is normaal. Gebruik voor repositorywerk
`cd /ssot`.

## Codexpersistentie

Codex staat persistent onder:

`/home/dev/.npm-global/bin/codex`

De wrapper `codex-ssot` wordt bewust niet gemigreerd omdat hij
`--sandbox danger-full-access` verbergt. Gebruik verhoogde sandboxrechten
alleen expliciet.

## Stabilisatie en cleanup

Begin niet onmiddellijk na cutover met cleanup.

Maak eerst een read-only plan met:

- container- en image-ID;
- status, restart policy en poorten;
- mounts en afhankelijkheden;
- bewaarperiode;
- rollbackimpact;
- exacte verwijdervolgorde.

Stop, restart, removal en prune vereisen expliciete toestemming.

## Hard boundaries

Dit runbook verleent geen toestemming voor HA-acties, containeracties,
databasewrites, MQTT- of EVCC-writes, schedulerwijzigingen, actuatorwrites,
prune, force push of branchdelete.
