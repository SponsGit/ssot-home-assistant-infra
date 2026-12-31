# RELEASE-08 · DSM08.1 · RELEASE_HOLD

## Besluit en bereik

Vervangt de bedieningskaart van RELEASE-07. Beide beoordeelde toegangen zijn goedgekeurd.
De bestaande volgorde blijft gebonden aan de besloten pakketcontrole. De bron, de
geprojecteerde kandidaat en de uiteindelijke koppeling moeten dezelfde twee vermeldingen
behouden. Elke afwijking stopt de procedure. Houd beide bestaande verbindingen beschikbaar.
Herhaal de Windows-vergelijking niet. De zelfstandige eigenaarstoets bij een later
goedgekeurde certificering blijft intact. Geen sleutels of privébewijzen in CI.

## Eerstvolgende handeling

Gebruik in productconcept #296 op de eigen branch de gereviewde tekst uit
`ai/release08-offline.yml.example` voor het nieuwe bestand
`.github/workflows/release08-offline.yml`. Alleen een bevoegde workflowbeheerder
kan die handeling uitvoeren. Commit uitsluitend dit bestand op de PR-branch.
Geen token of extra toegangsrecht aanleveren. Controleer dat beide bronrevisies
ongewijzigd zijn. De test hoort uitsluitend op een tijdelijke GitHub-hosted Linux x64
runner voor dezelfde repository. Stop bij een andere scope, ontbrekende runner,
onbekende bron of gedeeltelijke uitslag.

1. De voorbereiding leest zeven Git-bootstrapobjecten op de vaste basis, 22 vergrendelde
   distributies en vier afzonderlijke testhulpmiddelen. Alleen deze voorbereiding
   gebruikt netwerk. Controleer bron, grootte, versie en inhoud vóór verwerking.
2. Drie nieuwe afgeschermde processen krijgen geen netwerk, productiedata,
   service-endpoints of engine-socket. De bouwer vergelijkt alle 3485 bestanden
   en 410 mappen met de afzonderlijk berekende verwachting. De lezer controleert
   de alleen-lezen omgeving voor en na de imports, de console en 17 testbestanden.
   Vereist zijn nul fouten en nul overgeslagen tests, minstens 200 geslaagde tests
   en een ongewijzigde omgeving. De herstelsimulatie gebruikt een synthetische
   engine en tijdelijke gegevens. Een mislukking of ontbrekende eindregel houdt de release tegen.
3. Accepteer alleen een groene run op de juiste commit met
   `RELEASE08_REHEARSAL=PASS`. De proef publiceert geen productieomgeving of
   ontvangstbewijs. De testmachine wordt na afloop vrijgegeven. Een afgebroken
   proef vraagt uitsluitend een nieuwe geïsoleerde run na diagnose.
4. Houd het privépakket en het apart vertrouwd controlebewijs buiten GitHub.
   Volg de productkaart voor de statische vergelijking. Een nieuwe, lege en
   zelfstandige Linux x86-64 werkplek met CPython 3.12 gebruikt na toestemming
   `wheelhouse ABSOLUUT_CACHEPAD` voor de vastgezette distributies. Koppel het
   netwerk vervolgens los. Gebruik `rebuild CACHE BRON LEEG_DOEL` met absolute
   fysieke paden, in een onafhankelijke checkout van de vaste baseline met de
   zeven oorspronkelijke bootstrapobjecten. Beide opdrachten gebruiken
   `python3 -IBS "$KIT"` als voorvoegsel. Houd de uitvoer en runtime.json
   afzonderlijk beschermd. De proef op GitHub levert geen invoer voor de NAS.

## Stopcriteria en terugval

De vier hersteltests modelleren de drie rollen, weigeren overlappende schrijvers,
blokkeren een onveilige terugstart en vergelijken een echte kopie van synthetische
bestanden heen en terug. De oude omgeving wijkt op zes versies af van de lock.
Een geldige nieuwe build bewijst haar historische integriteit niet. Voor een
echte terugval blijven onafhankelijke eerdere bewijzen voor de oude omgeving of
een apart geverifieerd herstelpad vereist. Stop bij ontbrekend bewijs, gewijzigde
inhoud, een dubbel actieve schrijver of een onduidelijke marker.

Voor elke latere ingreep blijven afzonderlijke toestemming, controle van de
SSH-hostidentiteiten, lokale beoordeling van beide brokeraccounts, exacte
bedrijfsmarkers en beveiligde herstelbronnen nodig. De DSM-proef met de
werkelijke images en de 17 eerdere infratests blijven geldig binnen hun bereik.
Geen staging, wijziging aan bestaande toestemmingen of containeractie in deze fase.
De oude containers, werkbomen en archieven blijven bewaard.
