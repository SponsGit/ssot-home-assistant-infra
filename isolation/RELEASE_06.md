> **Alleen als historisch overdrachtscontract.** De
> [RELEASE-07-kaart](RELEASE_07.md) vervangt de invoerprocedure, pakketpin,
> startopdracht en toelating. De lifecycle-invarianten en de bewijzen van
> eerdere tests blijven geldig voor hun oorspronkelijke bereik. Gebruik
> geen opdrachten met het eerdere pakket.

> **Vervangen door [RELEASE-07](RELEASE_07.md).** Deze kaart blijft het
> contract voor de oorspronkelijke koppelingen, fasering en herstelproeven.
> Gebruik uitsluitend de nieuwe pakketpin en de nieuwe toegangsprocedure.

# RELEASE-06 • DSM06.2 • eigenaarskaart voor Synology

**HOLD op hostwijzigingen.** Dit is de enige uitvoerkaart voor de eerste scheiding.
Het pakket is opgeleverd voor onafhankelijke review. De beheerder geeft elke
muterende stap apart vrij. De opdrachtregels hieronder vormen geen batch.
[Product-PR #296](https://github.com/SponsGit/ssot-home-assistant/pull/296) bevat de onafhankelijke pakketcontrole.

## Versie en grenzen

| Onderdeel | Vastlegging |
|---|---|
| Privépakket in het bestaande ontwikkelhome | `dsm06-02-b0d63397.py` • 213831 bytes |
| SHA-256 | `48ac24b9ca843a3596f2da40f1f34f746964167fe8fcc36838342db5114afc38` |
| Releasepin en bestaande productiebaseline | `b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f` |
| Invoer | 2351 paden, inclusief zelfstandige Git-pack, packindex en index |
| Canonieke SHA-256 van de invoerlijst | `0e993e2e7d090a16200474a2da3df8c6950277902a6f2da1b31c4c999d884404` |
| Onafhankelijke overdrachtsclone | `ssot-release05-source-b0d63397` uit M5 |
| Nieuwe hostboom | `/volume1/ssot-release-06` |
| Containerpad | `/ssot` |
| Beveiligde beheerinvoer | `/volume1/ssot-release-06-approval/approved.json` |

De ontwikkelidentiteit kon op de oude NAS-bron beide configuraties schrijven
en paden via de bovenliggende mappen vervangen. Alleen-lezen in Docker volstaat
daarom niet. M5 blijft bewijs voor de productiepin, gemeenschappelijke checkout,
SSH-bron en de drie profielen. Behoud de afgesloten NAS-proef met de drie
images, de 17 oorspronkelijke tests en DSM-uitvoerbewijzen. De proef dekte
de oude testkoppelingen. Effectieve rechten en toepassingstoegang op de nieuwe
boom zijn nog open. Twaalf eerdere herstarts geven geen tijdstip of oorzaak.

### Vertrouwensgrens

De eigenaar beheert DSM-root, het Docker-beheerkanaal en de onafhankelijke
goedkeuring. Beperk die rechten tot vertrouwde beheerders. Controleer ook
alle toegangswegen buiten Docker zoals DSM-groepen, SSH-beheer, gedeelde
mappen en exportbeleid. Een ontwikkelaar met host-root of toegang tot de
Docker-daemon kan bindbeveiliging omzeilen. Stop in die situatie.
Gebruik voor de nieuwe bovenliggende map uitsluitend root-eigendom zonder
groeps- of wereldschrijfrecht. De kit weigert uitgebreide ACL’s met onbekende
semantiek, inclusief ACL's op voorouders. M5 gaf daarvoor review.
Een HOLD is geen opdracht om toegangsrechten van bestaande data aan te passen.

De controle vergelijkt mountinfo, fysieke paden, herhaalde inode- en
metadata-afdrukken, ACL-metadata en een begrensde Docker-inventaris van
actieve en gestopte peers. Bij alias, dubbelzinnige bron, afwijkend beeld,
onverwachte hosttoegang, ander brondevice, symlink buiten het erkende
Python-contract, hardlink of onvolledige inspectie volgt HOLD. Controleer
de vrijgaveboom opnieuw vóór elke schrijversoverdracht en na de start.
Geen andere beheerder mag in het venster engine, mounts of rechten wijzigen.

| Onderdeel | Bron en schrijver |
|---|---|
| Productiecode, guard en Git | Privéboom met eigen HEAD, index, objecten, main en origin/main. De release-UID is de enige technische schrijver. Geen fetch, worktrees, alternates, gedeelde configuratie of beheersocket bij consumenten. |
| Configuratie en Python | Twee private bestanden, controle van de service-envfile en een volledige afzonderlijke venv met gepinde inhoud, afhankelijke modules, uitvoerrechten, consolepad en interpreterlinks. De oude absolute paden blijven bruikbaar in de container. De kit gebruikt uitsluitend de beschermde envfile bij creatie. |
| SSH | Bestaande gebruikershome voor Remote SSH en onafhankelijke clones. Configuratie, vertrouwde hostidentiteit, geautoriseerde gebruiker en integratie-identiteit komen uit de afgeschermde momentopname. Alleen de executor koppelt de ontwikkelhome schrijfbaar. De executor krijgt zijn bekende poort. |
| Runtime | Vier eigen schrijfmappen voor de executor. De generieke ouder met statusvlaggen blijft alleen-lezen. Directorylocks, tijdelijke bestanden en atomair vervangen blijven binnen de betreffende schrijfmappen. Bestaande servicelocks blijven in hun bestaande namespace. |
| Operationele staat | De beheerder en normalisator hebben ieder een eigen schrijfmap. De beheerinterface ziet de beschermde normalisatorcache alleen-lezen. De oude bron blijft beschikbaar voor herstel. |
| Marktgegevens | Beschermde, alleen-lezen kopie van afgesloten maanden, een afzonderlijk schrijfgebied voor de actieve UTC-maand en alleen-lezen overlays voor de historie. Elke maand blijft op hetzelfde interne pad. Controle van verzameling en inhoud vóór herstart van de schrijver. De oude historie blijft bewaard. |

## Benodigde onafhankelijke referentie

De eigenaar of een vertrouwde beheerder verstrekt één onafhankelijk
geverifieerde referentie. Gebruik een vertrouwde back-up of een met dezelfde
versies gecontroleerde installatie. Een vingerafdruk die uitsluitend uit de
aangetoonde schrijfbare oude boom afkomstig is, kan de herkomst niet aantonen.

Gebruik een privé-Linuxomgeving zonder netwerk, met de goedgekeurde kopie van
het pakket en een bestaande, gecontroleerde invoermap. Houd de venv-links,
uitvoerbits en relatieve paden intact. Gebruik geen chat, tickets, logs,
Git, gedeeld ontwikkelhome of tijdelijke openbare map voor deze gegevens.
De referentiemap bevat precies de volgende invoer:

- `.env`, `tools/energy-market-ingest/.env` en `tools/energy-market-ingest/.venv/` inclusief de
  absolute console-interpreter en de complete werkende dependencyset.
- `engine.env` voor de normalisator. Gebruik de bewezen DSM-invoer.
- `identity/` met de relatieve doelpaden van de bestaande SSH-invoer,
  de autorisatiemap met het per-gebruikerbestand en de integratie-identiteit.
  Gebruik bijvoorbeeld `identity/etc/ssh/sshd_config`. De persoonlijke
  ontwikkelhome valt buiten deze set.
- De twee hieronder vermelde mappen voor bedrijfsmarkers in de goedgekeurde
  bedrijfsstand. Neem de map ook op als de vlag ontbreekt. De logsubmap
  blijft buiten de vergelijking.

- `runtime-data/energy_registration`
- `runtime-data/live_charging_registration`

Voer dit op de onafhankelijke referentiemachine uit. De opdracht schrijft
uitsluitend het nieuwe private bestand `approved.json`. Zij weigert een
bestaand resultaat. Het bestand bevat privésamenvattingen en blijft lokaal.
Controleer eerst de SHA-256 tegen de gereviewde commit.

~~~sh
(
  set -eu
  cd /private/release06
  printf '%s  %s\n' '48ac24b9ca843a3596f2da40f1f34f746964167fe8fcc36838342db5114afc38' 'dsm06-02-b0d63397.py' | sha256sum -c -
  python3 -IBS dsm06-02-b0d63397.py reference /private/release06/approved-input
)
~~~

Lever uitsluitend het vertrouwensbestand aan via de bestaande beveiligde
beheerroute, in de hierboven genoemde approval-map buiten de ontwikkelshare.
De host verwacht root als eigenaar, map 0700, bestand 0600, geen alternatieve
mount of gedeelde schrijver. Breng dit pas aan na toestemming voor die
hostvoorbereiding. Publiceer ook de digests van afzonderlijke geheimen niet.
De inhoudsvergelijking gebeurt bij de goedgekeurde voorbereiding, voordat de
kandidaat een private bron kan gebruiken. Iedere afwijking stopt de procedure.

### Grenzen voor de overdracht

Reserveer minimaal 3 GiB plus de werkelijke ruimte voor Git, de broncode,
de virtuele omgeving en de afzonderlijke staat. Bij ruimtegebrek blijft
het gedeeltelijk resultaat bewaard. De kit begrenst een private invoerboom
tot 384 MiB en 24.000 objecten, de totale geschiedenis tot 24 maanden met
24 MiB per maand, een statusmap tot 32 MiB en een map met vlaggen tot
1 MiB. Stop bij verdwaalde submappen, ontbrekende oude data, niet-gesloten
journals of een actieve taak. Het toepassingscontract bepaalt wie schrijft.

### Offline controle van de twee reviewbronnen

Voer in een onafhankelijke clone van de product-PR de volgende controle uit
met het privépakket en de gereviewde infraclone. Deze controle voert de kit
niet uit. Vergelijk ook de SHA-256 via een vertrouwd kanaal.

~~~sh
python3 -IBS ai/verify_release06.py "$HOME/dsm06-02-b0d63397.py" ../infra-review/isolation
~~~

Verwacht `RELEASE06_PAIR_OK` met dezelfde pin en pakketdigest. Het resultaat
geldt voor de bestaande privékit. Een latere rebuild heeft eigen bytes door
de Git-index en het Git-pack. Publiceer dan één nieuwe versie én bijpassende
productcontrole. Gebruik de zelfstandige ontwikkelclone met de beoordeelde
objecten. Hergebruik het oude bronpakket uitsluitend aan de hand van de
eerder gecontroleerde index.

## Privéfunctie voor DSM-SSH

Gebruik een onafhankelijke eigenaarsterminal. Kopieer dit blok één keer.
De functie controleert het geopende reguliere bestand, de lengte en de
SHA-256 alvorens dezelfde bytes met geïsoleerde Python 3.8+ uit te voeren.
Lees de pin uit de gereviewde uitvoerkaart. Een tweede terminal blijft
beschikbaar voor herstel. Definiëren van de functie voert geen fase uit.

~~~sh
release06() {
  sudo /bin/sh -eu -s -- "$@" <<'DSM_PRIVATE_PHASE'
set -eu
PATH=/usr/local/bin:/usr/bin:/bin
export PATH
D=$(command -v docker) || exit 2
P=$(command -v python3) || { echo HOLD_PYTHON3; exit 2; }
H=$("$D" inspect --type=container -f '{{range .Mounts}}{{if eq .Destination "/home/dev"}}{{.Source}}{{end}}{{end}}' dev-ubuntu)
case "$H" in /volume*/*) ;; *) echo HOLD_HOME; exit 2;; esac
exec "$P" -IBS -c '
import hashlib,os,stat,sys
path=sys.argv.pop(1)
fd=os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
info=os.fstat(fd)
if not stat.S_ISREG(info.st_mode) or info.st_size!=213831:
    raise SystemExit("HOLD_KIT_LENGTH")
with os.fdopen(fd,"rb") as source:
    data=source.read(524289)
if hashlib.sha256(data).hexdigest()!="48ac24b9ca843a3596f2da40f1f34f746964167fe8fcc36838342db5114afc38":
    raise SystemExit("HOLD_KIT_SHA256")
exec(compile(data,"DSM06","exec"),{})
' "$H/dsm06-02-b0d63397.py" "$@"
DSM_PRIVATE_PHASE
}
~~~

De kit wordt via een schrijfbare ontwikkelmap aangeleverd. De ontwikkelcontext
rapporteerde modus 0777 voor de afgeleverde kit. Behandel het bestand in die
map als onbetrouwbaar. De onafhankelijke pakketpin in deze instructie is
vereist. Voer op DSM nooit rechtstreeks een Python-bestand uit het
ontwikkelhome uit. Een vervanging leidt tot een verificatiefout.
De referentieopdracht hierboven hoort alleen thuis op de afzonderlijke
beveiligde referentiemachine.

### Alleen-lezen preflight

~~~sh
release06 probe
~~~

Verwacht `READ_ONLY_COMPLETE`. De nieuwe controles omvatten de beschermde
voorouders, het referentieprofiel en de engine-inventaris. Een nog ontbrekende
referentie blijft HOLD. Stop ook bij bestaande doelmap, onbekende ACL, een
vreemde writer, een afwijkend bronprofiel, te weinig werkruimte of UTC-drift.
Houd de normale planner, productieguard, verwijderingsblokkade en vijf
geparkeerde contexten intact. Een actieve taak blokkeert de wissel.
De executor wordt tweemaal bemonsterd met een nieuwe controle van zijn ID
en PID. Ook bij wijziging van de restartpolicy en direct voor de stop
blijft de controle op actieve schrijvers verplicht.

## Uitvoeringskaart na afzonderlijke toestemming

### 1. Afgesloten voorbereiding

~~~sh
release06 stage --approve stage
release06 status
~~~

Verwacht `PREPARED_FILES_ONLY`. Alleen het nieuwe gebied en het privé-
herstelregister worden aangemaakt. Het register bewaart de drie oorspronkelijke
ID’s, images, namen, restartpolicies, netwerk en poortprofiel, koppelingen,
de vrijgave-SHA, maand, schrijfidentiteit en gecontroleerde ontvangstbewijzen.
Behoud de oude checkout en historische werkbomen en maak geen fetch.
De bronlijst van de zelfstandige ontwikkelclone wordt bij materialisatie
per invoerpad getoetst. De operationele Git-administratie blijft zelfstandig.

De nieuwe release bewaart de private bestanden in een afzonderlijk,
voor root afgeschermd deel, inclusief SSH-identiteit en configuratie. Beperk
ook snapshots en back-ups van dit gebied tot de eigenaar. De oorspronkelijke
bestanden en containers blijven behouden. Houd bij HOLD elk onvoltooid doel
apart. Heraanleg gebeurt pas in een nieuw goedgekeurd venster. Een bestaande
boom wordt nooit leeggemaakt of hergebruikt.

### 2. Gestopte kandidaten

Bevestig de herstelsessie, image-ID’s, netwerk, poorten, oorspronkelijke
containerstatus en beschikbare ruimte. Iedere opdracht vereist de genoemde
fase en rol. Voer elke regel apart uit en stop bij de eerste afwijking.

~~~sh
release06 prepare normalizer --approve prepare-normalizer
release06 verify normalizer --approve verify-normalizer
release06 prepare admin --approve prepare-admin
release06 verify admin --approve verify-admin
release06 prepare executor --approve prepare-executor
release06 verify executor --approve verify-executor
release06 status
~~~

Geen kandidaat mag al draaien of automatisch herstarten. Bij ontbrekend
ontvangstbewijs volgt handmatige identificatie aan de hand van ID en naam.
Maak geen tweede kandidaat voor een onzekere uitkomst.

### 3. Eén dienst per keer

Wacht op de natuurlijke taakgrens zonder actieve schrijvers of editorprocessen.
Bij een stopfout, lock, open journal, onvolledige overdracht, derde schrijver,
gewijzigde maand of afwijkende marker volgt HOLD. Sluit actieve editorsessies
pas vlak voor de wissel van de executor. Wijzig geen DSM-taak. Een gestart
proces kan direct normale live-effecten hebben. Vereis per rol goedkeuring.

De oude schrijver moet schoon zijn gestopt met herstartbeleid uit. Pas dan
vult het pakket de vooraf gekoppelde lege mappen en vergelijkt bron, doel en
bron opnieuw. Bestaande logs blijven in de oude mappen. De nieuwe schrijver
begint in eigen logs. Na ontvangstbewijs, hercontrole van de verzegeling en
controle van de data start precies de vastgelegde kandidaat. Geen geforceerde
stop, overschrijving of herhaalde overdracht bij een onzekere uitkomst.

~~~sh
release06 switch normalizer --approve switch-normalizer
release06 validate normalizer
release06 status
~~~

Controleer de bestaande MQTT-route, voortgang van de cache en passieve
servicegegevens. Stop als de publicerende dienst nog niet gereed is.

~~~sh
release06 switch admin --approve switch-admin
release06 validate admin
release06 status
~~~

Wacht tot de bestaande gezondheidstest slaagt. Verifieer bereikbaarheid en
behoud van de beheerinstellingen. Bevestig het stille interval voor de executor.
Bij een nieuw bericht, schrijvende taak of UTC-maandwissel opnieuw HOLD.

~~~sh
release06 switch executor --approve switch-executor
release06 validate executor
release06 status
~~~

## Postflight en stopcriteria

Open opnieuw met strikte hostcontrole en verifieer een zelfstandige
werkruimte, ontwikkelhome en VS Code-server. Bij gewijzigde hostidentiteit
direct HOLD. Vergelijk de servicegezondheid en bestaande afhankelijke
observaties met de beginsituatie. Controleer ten minste tien autonome
gelegenheden van taken 10, 12 en 13 met dezelfde uitvoerings-SHA, start,
eindtijd, exitstatus, exclusieve locks, loguitvoer en werkelijke
registratievoortgang. Maak onderscheid tussen een vertraagde logmutatie en
een gemiste uitvoering. Controleer ook de volgende daggrens en de bestaande
HA-, PostgreSQL- en MQTT-status. De endpointtellers zijn passieve signalen.
Een bestaande succesvolle applicatiecyclus levert het functionele bewijs.
Geen handmatig gestart bedrijfsproces.



Gebruik een nieuwe vertrouwde SSH-verbinding vanaf Windows en verifieer de
bestaande hostidentiteit, account en VS Code-server. Controleer de werkelijke
alleen-lezen mounts, interpreter, imports, guard, exacte SHA en een eigen
Git common-dir. Controleer ook dat ontwikkeling de release, private bronnen
en taakstatus niet kan wijzigen of via een andere mount kan vervangen.
Bij een mismatch, een gemiste taak, een tweede schrijver, een achterblijvende
cache of onverklaarde registratiedrift blijft de volgende stap geblokkeerd.
Geen extra bedrijfsopdracht, automatische samenvoeging van data of restart.

## Terugkeer na aparte toestemming

Begin met status. Herstel uitsluitend werkelijk gewisselde rollen in omgekeerde
volgorde en controleer elke stap. De oorspronkelijke ID’s blijven beschikbaar.
De kandidaat wordt eerst afgeschermd. Vóór de oude start worden de oude
invoer, pin, vastgelegde bestanden en fasebewijzen getoetst. De oude checkout
heeft de eerdere, gedeelde rechten. Ook bij geslaagde terugkeer blijft het
isolatiedoel open.

~~~sh
release06 status
release06 rollback executor --approve rollback-executor
release06 status
release06 rollback admin --approve rollback-admin
release06 status
release06 rollback normalizer --approve rollback-normalizer
release06 status
~~~

Controleer naam, beide ID’s, policy, gezondheid en één actieve schrijver.
Wanneer de nieuwe dienst gegevens heeft geproduceerd, kan hervatten op
een oudere toestand verlies veroorzaken. Bij gewijzigde marktgegevens,
voorkeuren, cache, markers of onzekere uitgang blijven beide gegevenssets
bewaard. Stop bij HOLD, reconcilieer de vastgelegde verschillen onder apart
besluit en start geen tweede schrijver. De procedure voert geen reverse
copy uit. Verifieer daarna opnieuw SSH, taken en normale datastroom.
