# RELEASE-07 • DSM07.4 • toegang en overdrachtsgrenzen

**RELEASE_HOLD. De inventaris is afgerond. Geen nieuwe NAS-opdracht nodig.**
De bestaande eigenaarstoegang via VS Code blijft operationeel. De tweede
login blijft uitgesloten van de productieomgeving. Geen wijziging van de
bestaande autorisaties, geen omschakeling en geen stop van de oude dienst.
Alle volgende beslissingen betreffen alleen de code voor een later, afzonderlijk
goedgekeurd venster. De versiegebonden kaart vervangt DSM07.3.

| Levering | Waarde |
|---|---|
| Privépakket | `dsm07-04-b0d63397.py` in het bestaande ontwikkelhome |
| Lengte | 245876 bytes |
| Pakket-SHA-256 | `1b965557ef1992e8086ec9a3825058a3fc4770851f91c6e8830c91049f440d19` |
| [GitHub-productbaseline](https://github.com/SponsGit/ssot-home-assistant/blob/b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f) | `b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f` |
| [GitHub-infrastructuurbron](https://github.com/SponsGit/ssot-home-assistant-infra/tree/524b09e2473503c5ba7a40ac2b554c35e76bc0a6) | `524b09e2473503c5ba7a40ac2b554c35e76bc0a6` |
| Canonieke bronlijst | 2351 paden, bewaard uit de geverifieerde onafhankelijke bronoverdracht |
| Productcontrole | [Product-PR #296](https://github.com/SponsGit/ssot-home-assistant/pull/296), offline `ai/verify_release07.py` |

## Huidige stand en eerstvolgende beslissing

De twee regels geven toegang tot hetzelfde ontwikkelaccount. De eerste past
bij de gereviewde infrastructuurbron. De tweede heeft een aanwijzing voor
een editorwerkplek. Een vrij te kiezen commentaar levert geen onafhankelijke
bevestiging. De herstelhandleiding en de clientconfiguratie verklaren het
verbindingspad. Lokale tijdstippen van editorgebruik en aanmelding bewijzen
de gebruikte identiteit onvoldoende. Een historisch geaccepteerde aanmelding
moet uit een bestaande, betrouwbaar bewaarde client- of serverregistratie
komen. De huidige sessie blijft bruikbaar zolang haar oude route blijft staan.

De bestaande SSH-configuratie en autorisatiemap vormen de te behouden bron.
Tijdens een latere, afzonderlijk goedgekeurde overdracht controleert de kit de
vastgezette eerste identiteit, serverconfiguratie en volledige bron op drift.
Zij vraagt onafhankelijk bewijs van de eerste identiteit en een bevestigde
alternatieve toegang van de eigenaar. Geen tweede goedkeuringsroute.
Alleen in een nieuw, onbezet doel mag een enkel nieuw record uit de
eerste identiteit ontstaan. De selectie verwijdert alle commentaren en
importeert geen andere regels. Een extra bestand, tweede record, afwijkende
volgorde, onbekende optie, overlap of bronvervanging stopt de procedure.
De bindcontrole toetst de kandidaat opnieuw. Een expliciete vrijgave en
aangetoonde onafhankelijke eigenaarstoegang moeten voorafgaan aan een
eventuele wissel. Bij twijfel blijft de oude dienst de toegangsroute.
De eerdere synthetische mountproef dekt geen echte gebruikerslogin.

### Afhandeling van de bestaande meting

- De tien nevenobjecten bij taak 10 blijven in het oude pad. De vaste code
  gebruikt de precieze pauzenaam en de logmap. De nieuwe route inventariseert
  uitsluitend de directe metadata, begrensd op de gemeten vorm. De inhoud
  van nevenobjecten blijft buiten de overdracht en het bewijs van hun inhoud.
  Na expliciete latere toestemming wordt alleen de afwezigheid van de pauze
  weergegeven in een lege afgeschermde oudermap met een logkoppeling.
  Taak 13 behoudt de strikte markervergelijking. Een pauze, gewijzigde
  inventaris of onverwacht doelobject blokkeert. De eigenaar moet de functie
  van eventuele extra bedrijfsinvoer verifiëren vóór de afbakening.
- Alle 114 wrappers stemmen inhoudelijk overeen. Het meetrapport begrensde
  de lijst tot twaalf posities. De twee tellingen samen wijzen op positie
  103 als dertiende, bij stabiele toestand. Alle dertien posities verwijzen
  naar reguliere Python-bestanden in de vastgezette commit. Uitsluitend het
  terugvalpad heeft een afzonderlijk te beoordelen profiel voor precies die
  dertien extra uitvoerbits. De code verifieert de hele groep tweemaal en
  vraagt uitdrukkelijke bevestiging. De referentie van de nieuwe checkout,
  de inhoudscontrole en alle overige terugvalbestanden blijven strikt.
- De twee afzonderlijke brokeraccounts voldoen aan het vormcontract.
  Bevestiging per dienst, het onafhankelijke Python-bewijs en het herstelpad
  voor de oude omgeving blijven open. Een nieuw opgebouwde omgeving levert
  geen bewijs van de oudere omgeving. De volledige terugvalcontrole blijft
  tijdens een onafhankelijke opbouw een afzonderlijke stopvoorwaarde.

### Gearchiveerde alleen-lezen diagnose • niet opnieuw uitvoeren

Voor een latere gerichte vergelijking kan de eigenaar onderstaande kaart
na afzonderlijke afstemming gebruiken. De strikte broncontrole blijft HOLD
melden bij de oorspronkelijke tweede login en overige bronverschillen.
De opdracht schrijft geen bewijs en activeert geen kandidaat.

~~~sh
sudo /bin/sh -eu -s -- diagnose <<'DSM_DIAGNOSTIC_ONLY'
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
if not stat.S_ISREG(info.st_mode) or info.st_size!=245876:
    raise SystemExit("HOLD_KIT_LENGTH")
with os.fdopen(fd,"rb") as source:
    data=source.read(524289)
if hashlib.sha256(data).hexdigest()!="1b965557ef1992e8086ec9a3825058a3fc4770851f91c6e8830c91049f440d19":
    raise SystemExit("HOLD_KIT_SHA256")
exec(compile(data,"DSM07","exec"),{})
' "$H/dsm07-04-b0d63397.py" "$@"
DSM_DIAGNOSTIC_ONLY
~~~

Deel alleen de geaggregeerde statusregels uit de kit. Sla traceback,
terminalgeschiedenis, schermopnamen en opdrachtregels met private invoer over.
`READ_ONLY_DIAGNOSIS_COMPLETE` betekent dat de inventaris klaar is.
`RELEASE_HOLD` blijft de uitkomst, ook wanneer alle metingen slagen.
Een groeps-HOLD of `PRIOR_OR_INDEPENDENT_REBUILD` vraagt afhandeling van
die bron. Een ontbrekend volledig bestand verplicht niemand alle private
invoer opnieuw te verzamelen.

## Historische toelichting bij de DSM07.2-meting

Historische toelichting. De oude referentie had
de uitvoerbit van het overdrachtsbestandssysteem overgenomen. Van 2.348
Git-objecten kregen 394 reguliere bestanden daardoor een onjuiste X in het
pakket. Elk object is met type, lengte, object-ID en inhoud opnieuw vergeleken
met de gepinde Git-commit. De drie transportrecords blijven apart gebonden.
Bij de 114 scripts zijn 82 uitvoerbaar en 32 regulier. De gemelde 95 gelijke
en 19 afwijkende uitvoerbits zijn met de oude referentie gemeten. Zowel de
inhoud als de juiste modus moet overeenkomen voor acceptatie. Ook de nieuwe
checkout moet de bedoelde modus bij teruglezing opleveren. Pas de oude
checkout nooit aan om een controle te laten slagen.

De vervolgcontrole beperkt zich tot de vier open groepen. De vorige
inventaris van mogelijke herstelbewijzen en van de Python-omgeving blijft staan.

- De onderzochte geschiedenis van de vertrouwde SSH-bron bevat één login.
  Twee actieve regels op de NAS blijven HOLD. De diagnose toont uitsluitend
  welke posities overeenkomen, hoeveel afzonderlijke publieke identiteiten
  leesbaar zijn en hoeveel regels een afwijkende vorm hebben. Ook een
  duplicaat blijft geblokkeerd. Behoud beide regels en de bestaande sessie.
- De pauzemarker van taak 10 ontbreekt en de livemarker van taak 13 bestaat.
  De zes overige bestanden en vier mappen bij taak 10 maken automatische
  overdracht van die map onveilig. De kit telt bekende metadata en namen
  met markerprefix uitsluitend op vorm. Zij leest geen inhoud van die
  buren. Ook bij een herkenbare vorm blijft de volledige map geblokkeerd.
- De executor verwerkt het projectbestand. De normalizer krijgt uitsluitend
  zijn eigen enginebestand via Docker. De twee gebruikersnamen en wachtwoorden
  mogen per dienst verschillen als beide delen afzonderlijk aanwezig zijn en
  beide verschillen. Een hybride paar, een onvolledige combinatie en
  routeverschillen blokkeren. De latere broncontrole vraagt per dienst
  afzonderlijke bewijsvoering. Een geslaagde vormcontrole vervangt die nooit.
- De zes versieverschillen en acht extra distributies blijven reden voor
  de bestaande onafhankelijke Python-route. De gewijzigde uitvoerreferentie
  kan de gedeeltelijke Git-vergelijking beïnvloeden. Aan de afhankelijkheden
  en het aantal versies verandert zij niets. Geen installatie of overdracht.

## Historische interpretatie van DSM07.1 en DSM07.2

De referentie en de drie letterlijke invoercontroles slaagden. De laatste
controle vond zes mogelijke bewijsstukken in gebied 2. De vervolgopdracht
telt uitsluitend vormen van kleine controledocumenten, maximaal 64 KiB
per bestand en 96 vermeldingen. Een overeenkomstig formaat blijft
ongeverifieerd. Archieven worden nooit uitgepakt.

- SSH toont de logincontrole en servercontrole apart. Extra toegang en een
  afwijkende regelafsluiting blijven blokkeren. De drie hostidentiteiten en
  de integratiesleutel vereisen nog onafhankelijk bewijs.
- Taken 10 en 13 tonen de markerstatus en tellen overige objecttypen naast
  de logmap. Laat alle bestanden staan. De bestaande strikte controle beslist.
- De scriptnummers zijn 1-gebaseerd in de gesorteerde, gepinde selectie.
  Vergelijk de inhoud, uitvoerrechten, CRLF en onleesbare objecten afzonderlijk.
  Alleen een exacte match voldoet.
- Invoer 1, 2 en 3 zijn de hoofdconfiguratie, projectconfiguratie en
  brokerconfiguratie. Alleen bekende regelnamen en conflictcodes verschijnen.
  Een geldige vorm bewijst de identiteit van een dienst onvoldoende.
- De diagnose geeft uitsluitend pakketnamen uit het beoordeelde lockbestand.
  Zes versieverschillen en acht extra distributies vereisen een onafhankelijk
  opgebouwd runtimebewijs of een volledige oudere vertrouwde referentie.
  De bestaande omgeving wordt nergens gestart. De inventaris is partieel.

De actie schrijft geen goedkeuring. Gebruik geen volgende fase zolang
deze bevindingen openstaan. Bij een afwijking is exit 2 met RELEASE_HOLD verwacht.

## Bewijs per bron

De controle begint met de bestaande private referentiemap, een eerder
ontvangstbewijs, de afzonderlijke Pythonverklaring en metadata in de
bekende DSM-herstelgebieden. Zij opent geen archiefpayloads. De historische
ontwikkelsets en de kleine herstelarchieven die in de reviewomgeving konden
worden geïnspecteerd leverden geen onafhankelijke volledige private set op.
De NAS kan andere, onbereikbare herstelpunten bevatten. Een archiefnaam of
een controlebestand naast een schrijfbare kopie bewijst op zichzelf geen
onafhankelijke herkomst.

| Bron | Eerder bewijs | Zelfstandige beoordeling en stopcriterium |
|---|---|---|
| Code en Git | Ondertekende GitHub-commit, vastgelegde bronlijst, zelfstandige objecten | De controle vergelijkt de oude refs en het bereik van de taakwrappers en guard. De oude werkmap blijft gedeeltelijk beoordeeld. Alleen de per bestand geverifieerde overdrachtsbron mag de nieuwe Git-boom vullen. |
| Python | Git bevat een gedeeltelijke venv. De onafhankelijk verkregen checkout mist 13 van de 22 gekozen pakketrecords, ondanks overeenkomst van de gevolgde bestanden. | Metadata helpt de oude omgeving te karakteriseren. Een exacte, onafhankelijke historische vergelijking of een aparte nieuwe opbouw levert de autoriteit. Gebruik nooit het bestaande Python-programma als controleur. |
| Hoofdconfiguratie, projectconfiguratie en engine-envfile | De lokale controle toetst drie afzonderlijke bestanden. Exacte matches uit een vertrouwd oud bewijs blijven per bron bruikbaar. | Controleer letterlijke toewijzingen, uniekheid, databaseschema en identiteit, archiefpad, HA-, broker- en applicatiecontract, poorten, redirects, processcope en conflicten. Een nieuw anker vereist daarnaast lokale vergelijking van ontbrekende waarden met een onafhankelijke bron. Een plausibele vorm bewijst geen geldige inlog. |
| SSH-configuratie en ontwikkellogin | Gereviewde GitHub-infrastructuurconfiguratie en geautoriseerde publieke identiteit | Controleer configuratiebytes, locatie, gebruiker, toegangslijst, sleuteltype en publiek materiaal. Afwijking of extra toegang geeft HOLD. |
| SSH-hostidentiteiten en integratiesleutel | Oud vertrouwd bewijs per bestand, anders een bestaande onafhankelijke publieke registratie | Een lokale sleutelpaarcontrole bewijst samenhang. Een eerder vertrouwd serverrecord of het bij het ontvangende systeem geregistreerde publieke sleutelbewijs bewijst de identiteit. Nieuwe publieke en private waarden uit dezelfde map kunnen elkaar niet autoriseren. |
| Operationele markers | [Productiecontract](https://github.com/SponsGit/ssot-home-assistant/blob/b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f/ai/OPERATIONS.md) en de twee wrappers op dezelfde SHA | Taak 10 is ingeschakeld, met `PAUSED` afwezig. Taak 13 is ingeschakeld, met `LIVE_APPLY_ENABLED` aanwezig. Alleen de twee vaste oudermappen zijn geldig. Hardlinks, symlinks, andere markers, een afwijkend type of afwijkende toestand blokkeren de overdracht. Logs blijven buiten de markervergelijking. |

Beoordeel historische integriteit **per bestand** op basis van reeds vóór de
beoordeling vertrouwd materiaal met aantoonbare onafhankelijke bewaring.
Schrijfrecht toont veranderbaarheid aan. De rechtenproef bewijst geen
incident en een huidige opname bewijst geen ongewijzigd verleden.

Een **nieuw gecontroleerd anker** beschrijft het tijdstip van de onafhankelijke
beoordeling en de actuele bedrijfsstand. Het registreert per invoer de
vertrouwensroute. Het pakket bindt dit aan beide bronrevisies, het recept,
de gesloten invoerlijst en een herlezing vóór overdracht. Privébewijzen
blijven buiten Git, issues, gedeelde ontwikkelmappen en CI.

## Gerichte interpretatie van de inventaris

- `existing_evidence` kijkt naar de eigenaarsmap en de twee bekende
  herstel- en back-upmappen. Een bestandsnaam geeft uitsluitend een zoekrichting.
  De controle leest geen archiefpayload. Onbereikbare locaties blijven onbekend.
- `historical_scope` meldt de dekking voor configuraties, Python, identiteit
  en markers in die volgorde. Bevestig de herkomst vóór hergebruik. De volledige
  venv-vergelijking gebeurt pas tijdens een apart goedgekeurde lokale beoordeling.
- `input_1`, `input_2` en `input_3` gaan over de algemene omgeving, de
  applicatie en de normalisator. Een letterlijke toewijzing en een geldig
  configuratiecontract zijn afzonderlijke controles. Afwijkende velden vragen
  lokale beoordeling van de betreffende bron.
- `python_git_subset` toont de dekking van de vastgelegde bestanden.
  `python_lock` vergelijkt uitsluitend distributiemetadata. Een volledige
  metadataovereenkomst kan nooit zelfstandig uitvoerbare code autoriseren.
- `ssh_host_identities` is een telling. Er is pas aanvullend bewijs nodig
  voor identiteiten zonder onafhankelijke bevestiging. Het openbare bewijs van
  de integratiesleutel staat los van de SSH-serveridentiteit.
- Zonder volledige technische dekking blijft de procedure op HOLD. Houd bij
  afwijking beide bronnen vast. Laat private gegevens, bestanden en vingerafdrukken
  buiten de rapportage.

## Alleen na later besluit • onafhankelijke Python-route

Gebruik een aparte, vertrouwde Linux-werkplek buiten Docker en de NAS. De
receptuur geldt voor Ubuntu, CPython 3.12 en Linux x86-64. De ABI-waarneming
op de NAS bewijst uitsluitend het statische doelprofiel. De herkomst van
de vastgelegde interpreterimage blijft onder het bestaande imagecontract.
Een afwijkende architectuur of een ander interpreterpad vereist HOLD.

Gebruik een andere fysieke GitHub-clone op de opgegeven baseline. De twee
werkstationsmappen voor downloads en uitvoer bestaan al, zijn leeg en liggen
buiten de bron. Lees het privépakket via een vertrouwd, vooraf gecontroleerd
lokaal pad. Voer de eerste opdracht alleen op de internetwerkplek uit, de
tweede met een offline, geïsoleerde niet-rootgebruiker. De acties blijven
buiten het productiegebied. Op DSM zijn ze geblokkeerd.

~~~sh
python3 -IBS "$KIT" wheelhouse "$WHEELS"
python3 -IBS "$KIT" rebuild "$WHEELS" "$PINNED_GITHUB_CLONE" "$PRIVATE_OUTPUT"
~~~

Controleer de vooraf vastgelegde bytes tegen de gepinde publieke bestanden.
De [PyPI-metadata](https://docs.pypi.org/api/json/) levert een tweede
vergelijking van naam, versie, grootte, intrekking en digest. De 22 gekozen
publicaties en hun platformbestanden staan in [provenance.py](provenance.py).
De opbouw controleert de minimale opstartbestanden, symlinks en console uit
de canonieke Git-lijst. Python krijgt een enkel data-only pad naar de
beschermde projectbron. Alleen gecontroleerde bibliotheekbestanden worden
overgenomen. Er wordt geen installer of code uit de oude venv uitgevoerd.
De nieuwe recepten zijn een gecontroleerd voorstel. De feitelijke NAS-versies
kunnen verschillen. Vereis de inhoudelijke vergelijking, imports, versiecontrole
en dienstacceptatie op een onafhankelijke proefomgeving vóór toelating.

Bewaar de nieuwe private bewijsset `python/` en `runtime.json` uitsluitend via
een onafhankelijk, geauthenticeerd beheerpad. Behoud symlinks, uitvoerbits en
de exacte structuur. Laat het bewijs uitsluitend door de releasebeheerder onder
`/volume1/ssot-release-06-approval` beheren. De map en bewijsbestanden vereisen een reeds
beschermde root-only locatie zonder extra ACL of alternatieve koppeling.
Bij onbekende herkomst van het bewijs of toegangsrechten blijft HOLD gelden.
De voorgestelde opbouw verandert geen bestaande omgeving. Een nieuwe Python
bewijst de oude terugkeeromgeving uitsluitend bij een exacte vergelijking.

## Afzonderlijke private beoordeling en herstel

Alleen voor een later, apart goedgekeurd venster. Een bestaande, eerder
vertrouwde `approved.json` kan delen afdekken. Gebruik een eerdere meting
uitsluitend na onafhankelijke bevestiging van de herkomst. Kies bij twijfel
SKIP. Eerst de beschikbare bronnen inventariseren. Vraag geen volledige set
aan de eigenaar als een beperkte onafhankelijke vergelijking volstaat.

De volgende functie staat uitsluitend ter controle. Gebruik voor de lokale
beoordeling een aparte, vertrouwde eigenaarsterminal zonder sessieopname.
De functie accepteert uitsluitend goedgekeurde argumenten van de betreffende
fase. De bootstrap blijft nodig zolang de aanleverlocatie schrijfbaar is.

~~~sh
release07() {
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
if not stat.S_ISREG(info.st_mode) or info.st_size!=245876:
    raise SystemExit("HOLD_KIT_LENGTH")
with os.fdopen(fd,"rb") as source:
    data=source.read(524289)
if hashlib.sha256(data).hexdigest()!="1b965557ef1992e8086ec9a3825058a3fc4770851f91c6e8830c91049f440d19":
    raise SystemExit("HOLD_KIT_SHA256")
exec(compile(data,"DSM07","exec"),{})
' "$H/dsm07-04-b0d63397.py" "$@"
DSM_PRIVATE_PHASE
}
~~~

Vóór een latere certificering vergelijkt de eigenaar zijn onafhankelijke
referentie voor de eerste toegang met de gereviewde bron, bevestigt hij
de afzonderlijke hersteltoegang en sluit hij andere identiteiten uit.
Alleen in die toekomstige privésessie staan de beslistermen
`RETAIN-TEN`, `LEGACY-13` en `PRIMARY-ONLY` voor afzonderlijk beoordeelde
toestemmingen. Iedere afwijking of ontbrekende toestemming blokkeert.
Geef de beslistermen nooit vooruit aan het programma door. Deze kaart
geeft geen toestemming om de procedure uit te voeren.

De afzonderlijke procedure `release07 certify --approve certify` hergebruikt
betrouwbare historische treffers. Het programma vergelijkt resterende
instellingen alleen in de lokale, afgeschermde terminal met de onafhankelijke
bewijslast van de eigenaar, bijvoorbeeld een eerdere herstelset,
wachtwoordmanager, beheerde bronconfiguratie of bevestigd servicecontract.
Houd de controle buiten shellhistorie en gedeelde terminalopnamen.
De controle zoekt geen contact met de broker, database, HA of SSH-doelserver.
Ontbreekt een onafhankelijk verwacht gegeven, breek dan lokaal af.
Gebruik voor hostidentiteiten de eerder geverifieerde openbare registratie
van de beheerclient en voor de integratiesleutel het vertrouwde openbare
record bij het ontvangende systeem. De latere lokale controle kan
`ssh-keygen -y` via een begrensde descriptor gebruiken. Zij geeft uitsluitend
de vergelijking door. De eerste actie bovenaan leidt geen sleutels af.

Een positieve beoordeling kan één nieuw, afgeschermd ontvangstbewijs
`release07.json` schrijven. De onafhankelijke eigenaar is verantwoordelijk
voor de authenticiteit van eerdere bewijzen en het referentiepad. Een
ongeldige invoer, drift, ontbrekende bron, onbekend ACL-model, onvolledig
herstelpad of tijdsoverschrijding stopt de procedure. Behoud de twee
bewijssets bij twijfel. Geen automatische wijziging van de invoer.

Na afzonderlijk akkoord toetst `release07 probe` de gekoppelde inventaris
en de bestaande M6.2-hostgrenzen. Gebruik daarvoor en voor mogelijke
vervolgfasen alleen deze versie, met de fasevolgorde, schrijverstoetsen,
verificatie, autonome postflight en gerichte herstelregels uit
[RELEASE-06](RELEASE_06.md#uitvoeringskaart-na-afzonderlijke-toestemming).
Lees de fasenamen met `release07` als functie. Behoud de drie originele ID’s,
de vijf slapende contexten, de operationele werkmappen en de archieven.
Een vervangende runtime geeft geen automatische herstartbevoegdheid voor de
oude runtime. Voorafgaand aan een schrijverswissel moet ook de terugkeerbron
zelfstandig zijn gedekt. De toestemmingen voor certificatie, voorbereiding,
omschakeling en terugkeer zijn afzonderlijk. Dit dossier verleent geen daarvan.

## Testbereik

De gerichte offlinecontroles toetsen vervanging, ontbrekende bronnen, afwijkende
eigenaarinvoer, markerdrift, SSH-verwisseling, padinjectie, wijzigingen tijdens
beoordeling, de gekoppelde kit en het afzonderlijke alleen-lezen toegangspunt.
De 60 gerichte controles omvatten twaalf nieuwe tests rond toegang en overdracht.
Gebruik voor deze synthetische proeven in de aparte reviewclone:

~~~sh
cd isolation
python3 -BIS - <<'PY_CHECKS'
import os, sys, unittest
sys.path.insert(0, os.getcwd())
import test_release07
suite = unittest.defaultTestLoader.loadTestsFromNames(['test_review74','test_review73','test_diagnose07','test_release07','test_release06.Release06.test_markers_copied_independently_of_logs','test_release06.Release06.test_prepared_executor_receives_history_month_and_flags_in_one_scope','test_release06.Release06.test_explicit_approval_cannot_be_forged_by_empty_proof'])
raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
PY_CHECKS
~~~

De 22 publieke archieven zijn in geheugen getoetst aan hun bron, grootte
en afzonderlijke pin. De indeling is gecontroleerd zonder installatie of
import. De eerdere proeven gelden binnen hun oorspronkelijke bereik.
De werkelijke NAS-inventaris en functionele acceptatie van de onafhankelijke
Python-omgeving blijven afzonderlijk nodig.
