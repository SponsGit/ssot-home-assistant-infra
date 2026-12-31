# RELEASE-07 • DSM07.5 • toegang en overdrachtsgrenzen

**RELEASE_HOLD. De enige open cliëntuitkomst is de openbare vergelijking op de
referentiewerkplek. De bestaande verbindingen en autorisaties blijven behouden.**
Geen gebruik van een eerdere overdrachtskaart, geen hernieuwde NAS-inventaris,
geen privégoedkeuring, geen voorbereiding van een productiedoel of dienstwissel.

| Levering | Waarde |
|---|---|
| Privépakket | `dsm07-05-b0d63397.py` in het bestaande ontwikkelhome |
| Lengte | 246904 bytes |
| [GitHub-productbaseline](https://github.com/SponsGit/ssot-home-assistant/blob/b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f) | `b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f` |
| [GitHub-infrastructuurbron](https://github.com/SponsGit/ssot-home-assistant-infra/tree/524b09e2473503c5ba7a40ac2b554c35e76bc0a6) | `524b09e2473503c5ba7a40ac2b554c35e76bc0a6` |
| Canonieke bronlijst | 2351 paden, bewaard uit de geverifieerde onafhankelijke bronoverdracht |
| Productcontrole | [Product-PR #296](https://github.com/SponsGit/ssot-home-assistant/pull/296), offline `ai/verify_release07.py` |

## Referentiewerkplek en toegangsbesluit

De eigenaar bevestigde twee gescheiden aanmeldingen vanaf de referentie-pc.
De Synology is rechtstreeks bereikbaar met strikte controle van de server.
De ontwikkelcontainer accepteerde een afzonderlijke publickey-aanmelding als
ontwikkelaar met één expliciete identiteit, zonder agent. De eerste regel past
bij de vastgelegde infrastructuurbron. De tweede is een andere geldige
identiteit. De naam van een bestand en een vrij commentaar bepalen geen rol.

Voor DSM07.5 telt uitsluitend de *uitvoer* van de al verstrekte, alleen-lezen
Windows-vergelijking. Een teruggestuurd opdrachtblok, stilte, een fout of een
onbekend resultaat houdt de rol op `PENDING`. Herhaal de twee eerdere
aanmeldproeven niet. Deel uitsluitend de status. Gebruik het bevestigde
herstelpad bij latere besluitvorming vanaf een afzonderlijke eigenaarsessie.

| Uitkomst | Gevolg voor de beoordeelde kandidaat |
|---|---|
| `PENDING` of `HOLD` | Geen doelregistratie en geen eigenaarsbewijs. De diagnostische kit kan de eigenaar nooit stilzwijgend uitsluiten. |
| `FIRST` | De eigenaar valt samen met de gereviewde eerste identiteit. Alleen die regel is voor het afzonderlijk te beoordelen nieuwe doel geselecteerd. |
| `SECOND` | Behoud de gereviewde eerste regel en neem de onafhankelijk aangetoonde editoridentiteit als tweede record mee. Bij ontbrekende tweede regel blokkeert ook de bindcontrole. |

De keuze ligt in het versiegebonden privépakket, buiten de CLI, de NAS-invoer
en GitHub. Het productcontroleprogramma accepteert uitsluitend de hieronder
besproken geblokkeerde versie. Een bevestigde uitkomst vereist een nieuwe
gebonden beoordeling. De twee oorspronkelijke records zijn in vaste volgorde
aan de gecontroleerde inventaris gekoppeld. De bron kan zichzelf niet toelaten.
Bij vervanging, uitbreiding, omwisseling, duplicatie, extra gebruikersbestand,
gewijzigde serverconfiguratie of opties geldt HOLD. Een later toegestane kopie
bouwt een aparte nieuwe map uit uitsluitend de beoordeelde records en toetst
die opnieuw bij de koppeling. De kit kan de bronmap niet als doel gebruiken.

Alleen bij een afzonderlijk geautoriseerde private certificeringsfase moet
de onafhankelijke referentie van de eigenaar passen bij de bevestigde positie.
De bestaande afgeschermde terminalcontrole en het expliciete CONTROL-besluit
blijven vereist. Bewaar de bevestigde directe Synology-route buiten de
ontwikkelcontainer. Een login op de NAS bewijst alleen bereikbaarheid voor die
eigenaar. Geprivilegieerde herstelhandelingen en een daadwerkelijke test van
het nieuwe doel blijven apart te beoordelen. Geen toegangstest tegen een
nieuwe productieomgeving in deze fase.

## Pythoncontrole zonder installatie

Een tweede, onafhankelijke berekening op de reviewwerkplek heeft de
vastgezette Git-opstartbestanden en 22 openbare CPython 3.12-distributies
in het geheugen verwerkt. Alle acht directe afhankelijkheden en de volledige
actieve afhankelijkheidsketen voldoen. Controle van alle 3.478 pakketrecords
en de projectie van 3.485 bestands- en koppelingspaden en 410 mappen is
geslaagd. De berekening voert geen code uit de distributies uit. Ze schrijft
geen omgeving en geeft geen recht op installatie, herstel of uitvoering.

De verwachte inhoud staat besloten in het pakket. Zowel de offline bouwer als
de latere ontvangstcontrole vergelijken het werkelijke resultaat hiermee.
Een gelijkluidend overdrachtsbewijs uit dezelfde map volstaat nooit zelfstandig.
De onafhankelijke offlinebouw en functionele test blijven open. Bouw uitsluitend
op een afzonderlijke offline werkplek. De bestaande ontwikkelhost heeft een
productiekoppeling en wordt geweigerd. Geen uitspraak over historische
integriteit van de oude omgeving of haar geschiktheid voor terugkeer.

## Eerder vastgesteld operationeel bereik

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

## Afgeschermde koppeling

De kaart geeft geen uitvoercommando voor de NAS. De gereviewde bouw gebruikt
`kit.review_scope` uitsluitend op de afzonderlijke beoordelingswerkplek met
de twee voor de pc-vergelijking bekeken bronrecords, de terugontvangen status
en de onafhankelijk berekende Python-referentie. Herlees vóór vastlegging de
eerste infra-identiteit, serverconfiguratie en volledige invoer. Controleer
dezelfde volgorde na de vergelijking. De toestemming is gebonden aan de
specifieke kandidaat. Een ongewijzigd script met een ander resultaat vraagt
een nieuwe onafhankelijke koppeling. Een gewone bronbuild levert altijd
`PENDING` op en kan geen toestemmingsbewijs produceren.

De receptuur en de bewijscontrole zijn reproduceerbaar met de vastgezette
productclone en de complete gecontroleerde openbare archieven als invoer van
`runtime_reference.expected`. Alleen het besloten pakket draagt de verwachte
referentie. Gebruik als productbewijs uitsluitend het vooraf goedgekeurde
exemplaar uit een afzonderlijk beheerd kanaal. Houd de actuele kit en de
vergelijkingswaarde gescheiden.
 De onafhankelijke productlezer
vraagt het eerder en afzonderlijk door de reviewer beheerde pakketbewijs via
een besloten invoerstroom. Publiceer het bewijs nooit. De levering mag haar
eigen referentie niet aanleveren. Historische opdrachten met andere
toegangsregels vervallen.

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
| SSH-configuratie en ontwikkeltoegang | Gereviewde eerste bron, bevroren volgorde van beide records, afzonderlijk bevestigd werkstation | Bij open status of afwijkende koppeling blokkeert de private goedkeuring. Behoud de eerdere ontwikkeltoegang tot afzonderlijke vrijgave. |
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

Alle uitvoeringsblokken voor eerdere pakketversies zijn vervallen. Certificering
vraagt naast de persoonscontrole een afzonderlijke beslissing over de tien
achterblijvende objecten, de dertien oude uitvoerbits en de beide operationele
markers. Een nieuw beschermd ontvangstbewijs bindt de bevestigde eigenaarsrol,
beide bronnen, de volledige inputset en de Python-receptuur. DSM07.4-bewijzen
geven geen toestemming voor dit gewijzigde toegangscontract. Vóór vrijgave
moet de oude omgeving zelfstandig herstelbaar blijken. Behoud elke bestaande
Remote SSH-route en een rechtstreeks aanmeldpad buiten de executor.

## Testbereik

De gerichte offlinecontroles toetsen vervanging, ontbrekende bronnen, afwijkende
eigenaarinvoer, markerdrift, SSH-verwisseling, padinjectie, wijzigingen tijdens
beoordeling, de gekoppelde kit en het afzonderlijke alleen-lezen toegangspunt.
De 74 gerichte controles omvatten dertien rol- en receptuurtests en de relevante regressieproeven.
Gebruik voor deze synthetische proeven in de aparte reviewclone:

~~~sh
cd isolation
python3 -BIS - <<'PY_CHECKS'
import os, sys, unittest
sys.path.insert(0, os.getcwd())
import test_release07
suite = unittest.defaultTestLoader.loadTestsFromNames(['test_reference75','test_review75','test_synology.Dsm05.test_kit_has_no_docker_access_at_import','test_review74','test_review73','test_diagnose07','test_release07','test_release06.Release06.test_markers_copied_independently_of_logs','test_release06.Release06.test_prepared_executor_receives_history_month_and_flags_in_one_scope','test_release06.Release06.test_explicit_approval_cannot_be_forged_by_empty_proof'])
raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
PY_CHECKS
~~~

De 22 publieke archieven zijn in geheugen getoetst aan hun bron, grootte
en afzonderlijke pin. De indeling is gecontroleerd zonder installatie of
import. De eerdere proeven gelden binnen hun oorspronkelijke bereik.
De werkelijke NAS-inventaris en functionele acceptatie van de onafhankelijke
Python-omgeving blijven afzonderlijk nodig.
