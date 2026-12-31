# RELEASE-05 • Synology onder beheer van de eigenaar

HOLD op hostvoorbereiding en omschakeling. Deze instructie vervangt de algemene
RELEASE-04-procedure voor de eerste scheiding op productie. [Product en acceptatie](https://github.com/SponsGit/ssot-home-assistant/pull/296)
en [werkpunt #226](https://github.com/SponsGit/ssot-home-assistant/issues/226). Alle muterende voorbeelden
zijn bestemd voor een afzonderlijk goedgekeurd venster. Een technisch geslaagde
proef verleent geen toestemming voor een volgende fase.

## Actuele beslissing na M5 en de DSM-rechtenmeting

**HOLD vóór stage en omschakeling.** De uitvoerkaarten verderop beschrijven
de beoogde procedure. Het M5-pakket is bruikbaar voor de afgeronde
metadatacontrole. Gebruik de muterende fasen pas na correctie en review.

De eigenaar bevestigde READ_ONLY_COMPLETE en de bestaande productiepin.
De proef met alleen de ontwikkel-UID en primaire groep toonde schrijfrecht
op beide configuratiebestanden en schrijf- en zoekrecht op hun bovenliggende
mappen, de oude checkout, diens bovenliggende map en de vier taakmappen.
De bovenliggende map van het nieuwe doel gaf voor die groepsset geen
schrijf- en zoekrecht. Andere groepen en toekomstige overerving blijven
onbeoordeeld. De proef meet toegang. Historische wijzigingen zijn hiermee niet vast te stellen.

### Vereiste aanpassing van de koppelingen

- Houd de nieuwe checkout, Git en de bestaande guard op de vastgelegde SHA.
  Gebruik een door de releasebeheerder beheerde bron buiten de oude
  schrijfbare boom voor beide configuratiebestanden en de virtuele omgeving.
  Laat de eigenaar de configuratie tegen een vertrouwde bron verifiëren.
  Gebruik een gecontroleerde omgeving met dezelfde interpreter, afhankelijkheden
  en interne paden. Neem uitvoerbare bestanden uit de oude boom pas over
  nadat hun herkomst is geverifieerd.
- Inventariseer ook de overblijvende bronkoppelingen uit bindings. Bescherm
  markers, historie, beheergegevens en normalisatorstatus tegen vervanging
  via de oude boom. Behoud de vastgelegde schrijvers, locks en herstelbronnen.
  De vier nieuwe taakmappen hebben al eigen bronnen in het ontwerp.
- Controleer vóór kandidaatcreatie en opnieuw vóór de wissel wie bestanden
  kan wijzigen of via bovenliggende mappen kan vervangen. Neem de echte
  aanvullende groepen, DSM-ACL’s en alternatieve hostkoppelingen mee.
  Bij een gedeeld schrijfpad of onbekende bevoegdheid volgt HOLD.
  Een alleen-lezen Docker-bind beperkt uitsluitend de containerzijde.
- Laat de bestaande rechten en gegevens intact. De activiteitsmeting geldt
  alleen voor het meetmoment. Voer de bestaande controles rond de overdracht
  van de actieve maand en direct vóór de stop uit in het goedgekeurde venster.

## Onderhoudsversie 05.5

M4 bevestigde de drie bronmappen, SSH-koppeling, invoermetadata en bestaande
productiecommit. Docker wees de procesopvraag met extra ps-opties af. De
reden blijft onbekend. M5 gebruikt voor de bestaande activiteitscontrole de
procfs van de executor. De controle vergelijkt de PID-naamruimte van de
executor met die van PID 1 in die procfs en sluit de hostnaamruimte uit.
Ze leest alleen procesnamen (comm), met maximaal 1024 directory-items
en maximaal 32 bytes per naam. Bij onvolledige informatie volgt HOLD.

Een negatieve idle_sample betekent dat een lock of mogelijk actieve taak
is waargenomen. Ook een positieve steekproef geldt alleen op dat moment.
Bekijk de gemelde ruime toegangsrechten en DSM-ACL’s vóór de omschakeling.
De bestaande SSH-controle volgt het [directorycontract](../DEVCONTAINER_LIFECYCLE.md#authorizedkeys-contract).

## Nu • één begrensde alleen-lezen controle

De eigenaarsproef op DSM met de drie bestaande images en de onafhankelijke
17 infratests zijn PASS. De bestaande DSM-bewijzen voor opgeslagen output,
Bash, beleidsinstellingen en normale en foutieve exits blijven geldig. Behoud
de vijf geparkeerde contexten, alle historische werkbomen en beide stashes.
Hun latere archivering heeft een eigen opdracht. Dit pakket inventariseert
of exporteert die contexten niet.

De aparte overdrachtsclone **ssot-release05-source-b0d63397** en het privébestand
**dsm05-05-b0d63397.py** staan naast elkaar in het bestaande ontwikkelhome.
De overdrachtsclone heeft eigen refs, objecten, index en werkmap. Open die
map tijdens deze overdracht niet in een editor. Reguliere ontwikkeling gaat
verder in de eigen onafhankelijke lane-clones.

| Kenmerk | Vastgelegde waarde |
|---|---|
| Product, HEAD, lokale origin/main en GitHub-baseline bij voorbereiding | `b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f` |
| Privépakket | 201617 bytes |
| SHA-256 van het daadwerkelijk afgeleverde pakket | `361050fe9a71d423d20a71dba5dac0dffc5b5a21eb6543d3dd923811b59fc03c` |
| Nieuwe hostbestemming | `/volume1/ssot-release-05` |
| Interpreter | DSM Python 3.8+ met de standaardbibliotheek |
| Servicecode | huidige image-ID’s, gepinde Git-baseline, bestaande guard |
| Uitvoeringspad | /ssot |

Gebruik een **rechtstreekse DSM-SSH-sessie**, onafhankelijk van de te vervangen
uitvoerder. Het eerste blok vraagt uitsluitend ontbrekende metadata op. Het
controleert de private kit vóór uitvoering in geheugen. Het start geen proef-
of dienstproces in containers. Er is één tijdslimiet van 48 seconden in de
kit, met kortere time-outs per opvraag. Gebruik alleen de resulterende
geaggregeerde regels en eventuele HOLD-code voor CONTROL. Houd alle gegevens
over interne adressen, accountnamen, configuratie en identiteit lokaal.
De statische probe gebruikt de geselecteerde applicatiepaden en vaste
servicenamen. De uitvoer bevat geen waarden uit private configuratie,
inspectiedumps of sleutelmateriaal. De oude foutpositieve beheertoegangscontrole
en de afgeronde schrijfproef zijn uitgesloten.

~~~sh
sudo /bin/sh -eu -s -- probe <<'DSM_READ_ONLY'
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
if not stat.S_ISREG(info.st_mode) or info.st_size!=201617:
    raise SystemExit("HOLD_KIT_LENGTH")
with os.fdopen(fd,"rb") as source:
    data=source.read(524289)
if hashlib.sha256(data).hexdigest()!="361050fe9a71d423d20a71dba5dac0dffc5b5a21eb6543d3dd923811b59fc03c":
    raise SystemExit("HOLD_KIT_SHA256")
exec(compile(data,"DSM05","exec"),{})
' "$H/dsm05-05-b0d63397.py" "$@"
DSM_READ_ONLY
~~~

`READ_ONLY_COMPLETE` betekent dat de metadatacontrole afgelopen is.
Een hold met een rolnaam identificeert de ontbrekende technische aanname.
Onvoldoende rechten, onbekende startdefinitie, afwijkende healthcheck,
onduidelijke bron, dubbel gemapte invoer, een andere netwerkmodus of een
bezet doel vereisen gerichte beoordeling. Corrigeer eerst het profiel in de
reviewclone bij aangetoonde afwijkingen. Een bezet doel blijft bewaard.
De momentopname van activiteit is indicatief. Poorttellers beschrijven
bestaande TCP-verbindingen per netwerknaamruimte. Een achterliggende proxy,
versleuteld verkeer, afwijkende poort of kortstondige sessie maakt een
conclusie over applicatie-authenticatie onzeker.

## Wat de feitelijke invoer verandert

De waarnemingen uit de ontwikkelcontext zijn metagegevens en het gecontroleerde
broncontract. De volledige hostdefinitie en de live dienstacceptatie blijven
te toetsen. In het bijzonder betreft de venv Python 3.12 met een absolute
console-interpreter onder /ssot. De bestaande omgeving blijft op haar
oorspronkelijke plaats en wordt read-only ingebonden. De private invoer voor
beide configuratielocaties, de SSH-configuratie, toegangsbestanden, bestaande
hostidentiteit en HA-identiteit blijven private bindbronnen. De beheer- en
normalisatiedienst krijgen geen SSH-home. De normalisator gebruikt de bestaande
private DSM-envfile uitsluitend bij latere, goedgekeurde kandidaatcreatie.
Alleen namen van variabelen worden vergeleken. Stop bij twijfel over de actuele
versie van een bindbron of envfile. Metadata bevestigt geen geheime inhoud.

| Onderdeel | Doel en controle |
|---|---|
| Checkout | Verse fysieke hoofdmap buiten ontwikkeling en oude checkout. Eigen Git-objecten, main, HEAD, origin/main en een eigen index. Geen alternates, setup hooks, werkboomverwijzingen of fetch in een gemounte checkout. |
| Releasebeheer | Afgeschermde hostmap en exclusieve technische schrijver. Gebruik het unieke bestaande releaseaccount of de gecontroleerd vrije gereserveerde numerieke eigenaar. Geen gedeelde ontwikkel-UID of groepsschrijfrecht. Alleen de nieuw aangemaakte boom krijgt deze eigenaar. |
| Taken | De vier bewezen schrijfmappen krijgen eigen nieuwe root-private bronnen. De oude mappen zijn lokaal met modus 0777 waargenomen. De actieve markers blijven aan dezelfde oude ouder gekoppeld met alleen-lezen toegang. De twee tijdelijke proceslocks blijven privé per uitvoerder. De directorylock blijft binnen de allocator. |
| Prijsinvoer | De effectieve RAW_ARCHIVE_ROOT wijst naar de bestaande archive-locatie onder /ssot. In de marktmap staan negen maandmappen in de lokale opname van december. Git volgt 300 historische bestanden in april 2026. De oude bron blijft read-only. Oudere maandmappen zijn als alleen-lezen kinderen zichtbaar. De actuele UTC-maand gaat naar de beschermde schrijfmap onder hetzelfde containerpad. Een maandwissel tussen opbouw en wissel stopt de overdracht. |
| Beheer | Zelfde bereikte poort en gezondheidstest. De voorkeurenmap blijft beschikbaar voor vervanging via tijdelijk bestand. De voertuigcache is alleen-lezen. |
| Normalisatie | Bestaande netwerkidentiteit, abonnement en MQTT-route behouden. Alleen de oorspronkelijke projectstatusmap blijft schrijfbaar voor de cache en tijdelijke bestanden. |
| Remote SSH | Zelfde hostnaam voor de eigenaar, gepubliceerde SSH-poort, gemounte hostidentiteit, configuratie, gebruikershome en VS Code-server. Controleer de bestaande vertrouwde identiteit via de Windows-client. |
| Bevoegdheid | Code, guard en Git worden per consument alleen-lezen. Nieuwe taakmappen zijn privé. Bestaande DSM-overerving, geprivilegieerde beheerprocessen en alternatieve schrijfkanalen vereisen effectieve beoordeling. Een gedeelde beheeridentiteit die een bind kan vervangen is een technisch stopcriterium. |

De contractdefinitie volgt de bestaande DSM-opdrachten, de release-SHA en
het concrete inspectieprofiel van iedere actieve rol. Geheugenlimieten,
statische IP-adressen, extra devices of aangepaste opstartargumenten die
buiten de ondersteunde definities vallen geven HOLD. Een verschillend aantal
of andere namen van omgevingsvariabelen houdt de kandidaat tegen. De nieuwe
definitie behoudt de oorspronkelijke gepinde image, commandovector en gebruiker
en voorkomt privilegeverhoging. Controleer na de wissel de werking van SSH en
van het ontwikkelaccount afzonderlijk.

## Afzonderlijke toestemming voor voorbereiding

Dit deel is uitsluitend een uitvoerkaart voor later gebruik. Gebruik pas na
goedkeuring dezelfde vertrouwde eigenaarsterminal. Houd de terminal open.
De onderstaande functie controleert telkens het volledige pakket voordat
zij precies de opgegeven fase uitvoert. Het controlewoord maakt een typefout
herkenbaar. Het is geen vervanging voor de toestemming van de eigenaar.

~~~sh
release05() {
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
if not stat.S_ISREG(info.st_mode) or info.st_size!=201617:
    raise SystemExit("HOLD_KIT_LENGTH")
with os.fdopen(fd,"rb") as source:
    data=source.read(524289)
if hashlib.sha256(data).hexdigest()!="361050fe9a71d423d20a71dba5dac0dffc5b5a21eb6543d3dd923811b59fc03c":
    raise SystemExit("HOLD_KIT_SHA256")
exec(compile(data,"DSM05","exec"),{})
' "$H/dsm05-05-b0d63397.py" "$@"
DSM_PRIVATE_PHASE
}
~~~

### Alleen bestanden en terugkeerbewijs

~~~sh
release05 stage --approve stage
~~~

Verwacht `PREPARED_FILES_ONLY`. Deze fase schrijft uitsluitend in het nieuwe
NAS-gebied. Zij creëert, start of stopt geen dienst. De vorige checkout, Git,
virtuele omgeving, DSM-opdrachten en bestaande gekoppelde gegevens blijven
behouden. Het overdrachtspakket bevat 2.351 vastgelegde invoerpaden inclusief
het zelfstandige Git-pack, de packindex en de checkoutindex. De invoer wordt
per bestand gecontroleerd terwijl de fysieke nieuwe checkout wordt opgebouwd.
Git-instellingen en hooks uit de ontwikkelomgeving worden uitgesloten. Een
lege nieuwe doelmap en minimaal 512 MiB vrije ruimte zijn vereist.

De gerichte back-up legt uitsluitend de drie echte service-identiteiten,
naam, oorspronkelijke policy, image, poorten, netwerk, bindbeschrijvingen
en contractmetadata vast. De oude containers met hun originele writable
layers en bestaande configuratie vormen de terugkeerbron. Het pakket bewaart
een root-only herstelregister met readback en SHA-256-bewijzen in de
rollbackmap. Sleutels en runtimegeheimen blijven bij hun oorspronkelijke
bronnen. De terugkeerproef vergelijkt de metadata opnieuw met de behouden
ID's. Een digest op hetzelfde apparaat beschermt tegen verwisseling en
onvolledige overdracht. Calamiteitenherstel na verlies van de hele NAS valt
buiten deze wijziging.

Alleen in een later goedgekeurd stil interval voor de uitvoerder wordt de
lopende prijsmaand overgedragen. De kopie is begrensd tot 1.500 reguliere
bestanden en 24 MiB. Zij wordt per bestand op inhoud en op verzameling
gecontroleerd. Het origineel blijft aanwezig. De oude logbestanden blijven
op hun bron. Nieuwe taaklogs beginnen onder de beschermde staat. De
voorkeuren, normalisatorcache en bestaande vlaggen blijven de actuele
gedeelde bestanden. Privébewijzen en onvolledige doelen blijven bij HOLD
behouden. Geen algemene snapshot, historische export of sleuteloperatie.
Bij wijziging van UTC-maand of onzekere kandidaatstatus stopt de procedure.

### Afzonderlijke toestemming voor gestopte kandidaten

Maak de drie kandidaten eerst in gestopte toestand met herstartbeleid
`no`. Controleer iedere rol op ID, startup, effectieve bronlijst, poort- en
netwerkprofiel. Iedere opdracht moet afzonderlijk slagen. Bij een onderbroken
creatie gebruik de gereserveerde naam en het lokale register voor identificatie.
Bij ontbrekend ontvangstbewijs blijft de originele service leidend. Voer geen
tweede create uit om een onbekende uitkomst te verhelpen.

~~~sh
release05 prepare admin --approve prepare-admin
release05 verify admin --approve verify-admin
release05 prepare normalizer --approve prepare-normalizer
release05 verify normalizer --approve verify-normalizer
release05 prepare executor --approve prepare-executor
release05 verify executor --approve verify-executor
release05 status
~~~

## Apart goedgekeurde omschakeling

Gebruik een DSM-terminal die onafhankelijk van de uitvoerder blijft werken.
Wissel één naam per keer. Vereis de autonome taakgrenzen, geen actieve
schrijver en een beschikbaar terugkeerpad. Neem geen lock over en wijzig geen
taak. Een service kan bij start al een bericht verwerken. Voor switch is
daarom expliciete toestemming voor de reguliere live-effecten van die
ene rol vereist. Controleer vóór de eerste wissel dat alle drie kandidaten
gestopt en exclusief zijn en dat er geen concurrerende beheerder actief is.
Laat de uitvoerder als laatste wisselen. Sluit vooraf alleen actieve
editorsessies in deze uitvoerder. De afzonderlijke ontwikkelclones blijven
behouden.

~~~sh
release05 switch admin --approve switch-admin
release05 validate admin
~~~

Wacht op de normale gezondheidstest en bevestig dat de beheerinterface en
opgeslagen voorkeuren beschikbaar zijn. Een healthcheck kan nog aan het
opstarten zijn. Gebruik status en valideer opnieuw. Bij onverwachte
effecten stopt iedere volgende fase.

~~~sh
release05 switch normalizer --approve switch-normalizer
release05 validate normalizer
~~~

Verifieer passief dat de bestaande abonnementen en datastroom hervatten,
de normale cursor vooruitgaat en de cache actueel is. Geen testbericht,
verversing of geforceerde synchronisatie.

~~~sh
release05 switch executor --approve switch-executor
release05 validate executor
release05 status
~~~

Laat op Windows de bestaande vertrouwde Remote SSH-verbinding intact.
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

## Gerichte terugkeer na apart akkoord

Neem de werkelijk gewisselde rollen in omgekeerde volgorde. Sla rollen die
hun oorspronkelijke service nog actief hebben over. Voer bij twijfel eerst
alleen de statusregel uit. De oorspronkelijke ID’s en namen blijven de basis.
Het pakket schakelt herstart van de vervanger uit, wacht op diens volledige
stop, herstelt de naam van het origineel en start alleen de originele ID
met de oorspronkelijke restartpolicy. De nieuwe ID blijft behouden en
afgeschermd. Een onderbroken stop escaleert niet naar een geforceerd einde.
Na timeout, OOM, gewijzigde bron, UTC-overgang tijdens overdracht of
dubbelzinnige naam blijft de status HOLD. Verifieer beide ID’s vanuit de
onafhankelijke terminal voordat herstel wordt hervat.

~~~sh
release05 status
release05 rollback executor --approve rollback-executor
release05 status
release05 rollback normalizer --approve rollback-normalizer
release05 status
release05 rollback admin --approve rollback-admin
release05 status
~~~

Bevestig per rol de oorspronkelijke naam, ID, policy en unieke actieve
schrijver. Verifieer daarna opnieuw de bestaande SSH-identiteit, service-
gezondheid en autonome taakresultaten. De oude bron houdt haar oude
schrijfrisico. Behoud daarom HOLD op #285 bij terugkeer. De nieuwe taaklogs,
maandbestanden en ontvangstbewijzen blijven op hun locatie beschikbaar.
Een terugkeer voegt nieuw aangemaakte raw-bestanden niet automatisch samen
met de oude map. Houd beide bewaard en reconcilieer eventuele nieuwe
bestanden afzonderlijk op tijd en inhoud. Herstel geen oude cache over
nieuwere waarnemingen. Bestaande archieven, de vijf oude contexten en
historische werkbomen blijven geheel buiten deze wissel.
