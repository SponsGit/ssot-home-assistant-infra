# Release-isolatie van de DSM-uitvoeringsomgeving

Architectuur voor [productwerk #226](https://github.com/SponsGit/ssot-home-assistant/issues/226)
en [het versiegebonden productdraaiboek](https://github.com/SponsGit/ssot-home-assistant/pull/296).
De eigenaar en CONTROL beoordelen de hostactie apart. Deze pagina levert geen
toestemming voor wijzigingen aan containers, mounts, DSM, Git of toegangsrechten.

## Eigendom en scheiding

GitHub main van elke repository bepaalt de gewenste projectversie. Behoud
het productiepad /ssot voor de bestaande DSM-taken. Alleen de releasebeheerder
krijgt schrijftoegang tot de NAS-bron van die checkout en alle bovenliggende
paden waarmee code of .git vervangbaar zijn. Geef de releasebeheerder een
andere identiteit dan de SSH-gebruiker. Laat deze beheerder het bronpad
uitsluitend in een privébeheeromgeving benaderen. Verifieer effectieve DSM-ACL,
overerving, groepen, lokale mounts, exports en hostbeheerders afzonderlijk.

Een editor mag via een gedeelde werkboom de verwijzing origin/main niet kunnen
verplaatsen. Een Git-guard hoort bij afwijking productie tegen te houden.
Behoud de vergelijking en alle bestaande guardcodes. Wijzigingen aan
GitHub-main moeten pas na onafhankelijke beoordeling en in een apart
vrijgegeven exclusief venster de lokale referenties bereiken.

**Directe stopconditie.** De historische launcher in deze repository bevat
een brede schrijfbare koppeling en vervanging met verwijdering van de vorige
container. Gebruik dat script niet als migratie- of terugvalprocedure.
Bewaar de originele contexten en alle lokale gegevens. Geen werkboom,
registratie, stash, gestopte container of origineel volume opruimen.


## RELEASE-07 • toelating per bron

De [eigenaarskaart](isolation/RELEASE_07.md) koppelt de productbaseline aan
de eerder vastgelegde bronlijst, de publieke infrastructuur, een vast
Python-recept en beschermde lokale bewijzen. De eerste NAS-controle leest
uitsluitend. Elke private bron moet aantoonbaar uit een eerder betrouwbaar
bewijs komen of opnieuw onafhankelijk lokaal worden gevalideerd. GitHub
en de runtimebron hebben een verschillende bewijsomvang. Bestaande
schrijfrechten bewijzen geen historische wijziging. Een nieuw bewijs
werkt vanaf het beoordelingsmoment.

### Technische overdracht op de bestaande SHA

De eigenaar heeft het alleen-lezen gedrag en de toegestane schrijfrechten
met de bestaande drie images op de echte NAS aangetoond. CONTROL accepteerde
ook de 17 eerdere tests. De resterende invoer hoort bij het
[Synology-draaiboek](isolation/RELEASE_07.md). Containers, eerdere checkout,
oude werkbomen en alle vijf inactieve contexten blijven beschikbaar. Voor
herstel van de omschakeling volstaan het lokale serviceprofiel, de
oorspronkelijke ID's en bronkoppelingen, het actuele maandbewijs en de
overdrachtsbewijzen. De historische archivering heeft een eigen planning.

De effectieve DSM-meting bevestigde dat de ontwikkelidentiteit beide
configuraties en bovenliggende mappen kon schrijven. RELEASE-06 koppelt
private kopieën na onafhankelijke goedkeuring, inclusief de volledige venv.
De bestaande SSH-home blijft het enige ontwikkelpad. Git, code, identiteit,
bedrijfsmarkers en historie krijgen afgeschermde bronnen. Elk schrijfgebied
heeft één rol. Een andere hostkoppeling of een afwijkend bovenliggend pad
stopt de overdracht. Bij onduidelijke staat of concurrerende schrijvers
blijven beide versies beschikbaar voor herstel.

**HOLD op hostuitvoering.** Controleer de [eigenaarskaart](isolation/RELEASE_07.md)
voor de nieuwe fasecommando’s en grenzen. De hostacceptatie na de aanpassing
staat open. De bestaande releaseguard en bedrijfsbaseline blijven leidend.

## Versiebeheer en bevoegdheden

De eigenaar beheert ACL, overerving, bovenliggende mappen, exports en
hersteltoegang. Alleen de aparte technische schrijver controleert de nieuw
voorbereide productiebron en de eigen lokale Git-administratie. Houd die
identiteit buiten het ontwikkelhome en alle runtimeprocessen. Een aanvullende
Git-remote of een impliciete werkboom mag de releasegrens nooit passeren.
Laat het productiepad in de container en de canonieke guard intact.
Ontwikkeling gebruikt zelfstandige clones in het eigen home. Remote SSH blijft
via de bestaande uitvoerdersnaam bereikbaar. Een standaard beheerclient
binnen die omgeving mag geen releasebevoegdheid kunnen verkrijgen.

## Uitvoerbaar profiel

* [DSM-adapter](isolation/synology.py) legt drie afzonderlijke identiteiten
  vast, houdt oorsprong en kandidaat uit elkaar en controleert één fase per
  keer. De oorspronkelijke ID blijft de terugkeerbron.
* [Offline overdracht](isolation/seed.py) valideert per bestand de onafhankelijke
  code, pack en index, met eigen refs en zonder lokale ontwikkelconfiguratie.
* [Privépakket](isolation/kit.py) levert een lokaal aan de eigenaar geadresseerd
  hulpmiddel. De host controleert de aangeleverde bytes vóór uitvoering.
* [Profieltests](isolation/test_synology.py) gebruiken uitsluitend fictieve
  invoer en bewaken onder meer de poorten, historische meetbestanden,
  exclusieve start, maandovergang en fasescheiding.

## Eerder algemeen pakket voor RELEASE-04

| Bestand | Verantwoordelijkheid | Grenzen |
|---|---|---|
| [boundary.py](isolation/boundary.py) | Inventaris vergelijken, rolgebonden bindprofiel maken, oorspronkelijke en nieuwe ID per stap bewaken, effectieve mounts en Git controleren, omschakelen of terugkeren. | Exact profiel, exclusief venster en extern besluit vereist. |
| [release.py](isolation/release.py) | GitHub-main op goedgekeurde SHA in een nieuwe map klonen, zelfstandige metadata en refgelijkheid controleren. | Technische schrijver, geldige tijdsgrens en bestaand herstelbewijs. |
| [vault.py](isolation/vault.py) | Begroten en vergelijken van koude opnamen, onafhankelijke herstelproef en afzonderlijke bewijzen. | Privé en versleuteld, beschikbare quota, duurzame sleutelbewaring en aparte goedkeuring. |
| [fixture.py](isolation/fixture.py) | Schema en synthetische profielen voor de repetitie. | Geen hostinventaris. |
| [Tests](isolation/test_isolation.py) en [hersteltests](isolation/test_recovery.py) | Stopvoorwaarden, onderbrekingen, terugkeer, capaciteit, Git en archiefvergelijking. | De echte hosttoets blijft verplicht. |

Geen van de scripts beslist over productieacceptatie. De rollen houden hun
bestaande restartgedrag na een geslaagde wissel. Bewaar oude identiteiten
gestopt en afgeschermd voor herstel. Bij dubbelzinnige inspectie, verkeerde
afsluiting, onvoldoende geheugenruimte, onbekende schrijvers of ontbrekende
herstelgegevens geldt HOLD. Een operationele terugkeer herstelt de oude
servicedefinitie met doorlopende gegevens. Het terugzetten van historische
gegevens vereist een afzonderlijk herstelbesluit.
