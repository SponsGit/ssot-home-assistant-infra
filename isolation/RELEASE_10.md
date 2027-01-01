# RELEASE-10 · DSM10.1 · RELEASE_HOLD

Deze kaart vervangt de terugvalinstructies van RELEASE-04 tot en met RELEASE-09.
Alle hostvoorbeelden vanaf fase 2 zijn uitsluitend voor een later, afzonderlijk
goedgekeurd venster. Een commandoregel verleent geen toestemming.

## Wat herstelt dit pakket?

Houd de productiebron vast op `b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f`. Bouw uit
dezelfde gecontroleerde Git-boom een nieuwe uitvoeringsomgeving. Maak vóór de
eerste overdracht per rol een tweede gestopte container met een eigen ID en
dezelfde goedgekeurde lokale image-ID. Gebruik uitsluitend lokale afbeeldingen
van de engine, zonder een tag opnieuw op te halen. Vergelijk elke ID met de
afzonderlijk geverifieerde image en het afgeschermde dienstenregister.

De kandidaat en het hersteldoel hebben twee afzonderlijk gekopieerde Python-bomen.
Beide komen uit de onafhankelijke receptuur en worden volledig teruggelezen. Het
hersteldoel gebruikt dezelfde verzegelde productiebasis, Git-controle, goedgekeurde
dienstconfiguratie, accounts, SSH-mounts en actuele schrijfmappen als de kandidaat.
Alleen de gestopte naam en de alleen-lezen Python-bron verschillen. De oude
omgeving blijft bewaard en mag nooit een herstelproces starten. De opdracht
`rollback` vervalt in dit pakket.

Dit dekt een defecte container of een mislukte overdracht met een compleet
overdrachtsbewijs. Beide nieuwe instanties delen de gevalideerde basis en de
fysieke opslag. Fouten in die basis, het volume, de images of de gedeelde
configuratie blokkeren beide. Bij een afwijking aan een van de twee Python-bomen
stopt de integriteitscontrole. Herstel dan eerst de vertrouwde bron via een
afzonderlijk beoordeeld plan. Houd alle oorspronkelijke diensten, gegevens,
werkbomen en bewijzen beschikbaar.

## 1. Eerste eigenaarshandeling · buiten productie

De inventaris over de zes versieverschillen blijft gesloten. Geen zoektocht naar
een oude installatie. Run [53070166370](https://github.com/SponsGit/ssot-home-assistant/actions/runs/53070166370/job/164335545999) blijft geldig voor
de gepinde productbasis en het ongewijzigde Python-recept. De runner was tijdelijk.
Gebruik een bewaard, beschermd bouwresultaat indien beschikbaar. Bij ontbrekende
overdraagbare bytes is uitsluitend nieuwe materialisatie nodig. De 369 tests,
22 imports en de 20 eerdere simulaties blijven geaccepteerd.

Werk op een afzonderlijke Linux x86-64-machine met CPython 3.12 als normale
gebruiker. Geen productieboom, NAS-mount, servicegeheim of enginesocket. Gebruik
de productlezer en een onafhankelijk goedgekeurd controlebewijs vóór het uitvoeren
van het private bestand. Voorbeeldlayout na gecontroleerde ontvangst, telkens
met een nieuw privéwerkgebied. De checkout bevat de vastgezette bootstraplinks
en bestanden in de originele Git-modi. Gebruik een Linux-bestandssysteem dat
symlinks ondersteunt.

~~~sh
set -eu
umask 077
KIT="$HOME/dsm10-01-b0d63397.py"
LAB="$HOME/ssot-recovery10"
SEED="$LAB/source"
OUT="$LAB/output"
WHEELS="$LAB/wheels"
test "$(id -u)" -ne 0
test "$(git -C "$SEED" rev-parse HEAD)" = 'b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f'
test -f "$KIT"
test -d "$OUT"
python3.12 -IBS "$KIT" recovery-proof "$OUT"
~~~

**Als de CI-uitvoer niet is bewaard**, creëer dan uitsluitend op de aparte
werkplek eerst de ontbrekende overdraagbare omgeving. Start met een nieuw leeg
werkgebied. Gebruik rechtstreeks de GitHub-bron via een eigen clone op de
vastgezette revisie. Zet de goedgekeurde bootstrapbestanden op hun oorspronkelijke
plaats. Een DSM08.1-bouwbon kan voor de offline bronvergelijking worden gebruikt.
Op DSM is een aan DSM10.1 gebonden bon nodig. Wijzig nooit een bestaande bon.
Als een overdraagbare actuele bon ontbreekt, gebruik dan de onderstaande
materialisatie met het ongewijzigde recept. De volledige oude installatie van de NAS wordt nergens ingelezen.

~~~sh
set -eu
umask 077
KIT="$HOME/dsm10-01-b0d63397.py"
LAB="$HOME/ssot-recovery10"
mkdir "$LAB" "$LAB/wheels" "$LAB/output"
git clone --no-checkout --no-local --filter=blob:none https://github.com/SponsGit/ssot-home-assistant.git "$LAB/source"
git -C "$LAB/source" checkout --detach 'b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f' -- 'tools/energy-market-ingest/.venv'
python3.12 -IBS "$KIT" wheelhouse "$LAB/wheels"
~~~

Schakel het netwerk van de onafhankelijke werkplek fysiek of via de externe
isolatie van de proef af vóór de volgende twee regels. Gebruik hetzelfde absolute
werkpad en een leeg doel. Doe geen applicatiestart.

~~~sh
set -eu
KIT="$HOME/dsm10-01-b0d63397.py"
LAB="$HOME/ssot-recovery10"
python3.12 -IBS "$KIT" rebuild "$LAB/wheels" "$LAB/source" "$LAB/output"
python3.12 -IBS "$KIT" recovery-proof "$LAB/output"
~~~

Stop na `RECOVERY_SOURCE=PASS` met `RELEASE_HOLD`. STOP bij elk ander resultaat,
afwijkende herkomst, gedeelde map, ontbrekende symlinks, verkeerde platformversie
of ontbrekende koppeling aan de vertrouwde pakketlezer. Houd uitvoer en
`runtime.json` privé en draag beide als één geheel over met behoud van modi en
links. CONTROL bewaakt de afzonderlijke referentie. Publiceer geen private pins,
omgevingswaarden, sleutelgegevens of ontvangstbestanden.

## 2. NAS-voorbereiding · uitsluitend na toestemming

Gebruik de aparte DSM-beheerverbinding. Bewaar de ontwikkelverbinding. De beschermde
goedkeuringsmap ontvangt na akkoord de gecontroleerde, aan DSM10.1 gebonden boom `python` en het
bijbehorende bestand `runtime.json`. Houd de bestaande afgeschermde controle
voor eigenaar, configuratie, endpoints, beide afzonderlijke brokeraccounts,
hostidentiteiten, beide goedgekeurde toegangen en operationele markers.
De bevestigde Windows-vergelijking is afgerond. De lokale onafhankelijke
certificeringscontrole blijft gelden. Stop bij ontbrekende onafhankelijke bron,
onjuiste UID, ACL, alias, afwijkende image of onbekende schrijfroute. Behoud
de actuele taakgrenzen, bestaande schema's, de pauzestatus en alle locks.
Geen taak handmatig aanroepen.

Stel KIT lokaal in op het onafhankelijk geverifieerde absolute DSM-pad.
Iedere opdracht hieronder vereist de bijbehorende fasegoedkeuring. Onderbreek
bij elke afwijking. De hulpfunctie voert één opdracht per keer uit.

~~~sh
dsm() { sudo /usr/bin/python3 -IBS "${KIT:?}" "$@"; }
~~~

- Eerst `dsm evidence` en uitsluitend gerichte beoordeling van actuele productieafwijkingen.
  Een melding over afwezige historische Python-herkomst geeft geen bevoegdheid
  om de oude omgeving te gebruiken. Onderzoek geen nieuwe archieflocaties.
- Na lokale goedkeuring van de bronnen, `dsm certify --approve certify`,
  daarna afzonderlijk `dsm stage --approve stage`. Bewaar uitsluitend het nieuwe
  controleplan, de uitleesbare image- en mountcontracten, de oorspronkelijke
  containers en een consistente, lokaal gecontroleerde kopie van geraakte
  bedrijfsgegevens. Verifieer beschermde reserve- en primaire runtime,
  schrijfrechten, bron- en doelapparaat, vrije ruimte en afwezigheid van andere
  schrijvers. Geen kopie van een actieve databaseschrijver als bewijs.
- Volg voor elke rol apart eerst `dsm prepare "$R" --approve "prepare-$R"`,
  daarna `dsm verify "$R" --approve "verify-$R"` en
  `dsm reserve "$R" --approve "reserve-$R"`. Gebruik de rollen
  `normalizer` → `admin` → `executor`. Controleer `RESERVE_STOPPED`
  en `dsm status`. Eis drie verschillende vaste ID's per rol, één draaiende
  bron en twee nooit gestarte doelen zonder herstartbeleid. Bij een gedeeltelijke
  create zonder bewijs niets herhalen of opruimen.
- Bevestig in het echte venster gezondheid, DSM-toegang, vrije taken en
  schrijfgrenzen. Monitor het ontbreken van parallelle schrijvers ook van buiten
  Docker. De slotmeting is een momentopname. Bij actieve taken of nieuwe
  schrijfactiviteit stoppen. Na afzonderlijk GO per rol in dezelfde volgorde
  `dsm switch "$R" --approve "switch-$R"` en `dsm validate "$R"`.
  Alleen na succesvolle validatie doorgaan. Geen automatische voortzetting.
  Houd de oude dienst na elke overdracht gestopt met herstartbeleid uit.
  Stop bij een storing vóór de overdrachtsbon. Laat de toestand staan voor
  gecontroleerde reconstructie van de overdracht.

## 3. Herstel bij een storing · aparte bevoegdheid per rol

Herstel uitsluitend overgedragen rollen in de volgorde
`executor` → `admin` → `normalizer`. De overige nog werkende oorspronkelijke instanties
blijven actief. Een niet-overgedragen rol heeft geen herstelstart nodig. De
rolnaam moet exact kloppen. Iedere regel is een afzonderlijk besluit.

1. Zet verwerking door andere schrijvers van dezelfde gegevens aantoonbaar stil.
   Controleer de image, de namen, de vaste ID's en de overdrachtsbon. Bij het
   ontbreken van een bewezen rustige executor of bij een kalenderwissel: HOLD.
   `dsm fence "$R" --approve "fence-$R"` zet herstart uit en wacht op een
   normale stop van de kandidaat. Alleen een aantoonbaar nooit gestarte kandidaat
   met overdrachtsbon mag nog in created staan. De bron blijft gestopt.
   Bij time-out, onzuivere exit, achtergebleven schrijver, gewijzigde identiteit,
   onvolledig bewijs of onzekere lock: geen start. De voorwaartse route sluit.
2. Eis `FENCED_REVIEW_LIVE_STATE`. Beoordeel lokaal de actuele bestanden, eventuele
   transacties en externe posities. Maak de consistent bevonden actuele gegevens
   veilig buiten de schrijfpaden vóór start. Neem geen oude momentopname terug
   over nieuwe metingen. Controleer de bedrijfsstanden van database, externe
   berichten en laatste verwerkte invoer. Geen replay of manipulatie van offsets.
3. Bij gelijkblijvende, stabiele toestand en akkoord:
   `dsm recover "$R" --approve "recover-$R"`. Alleen het eigen herstel-ID kan
   starten. De naam verhuist tussen twee stilstaande kandidaten. De actuele
   mappen blijven op hun plaats. Na de naamswisseling worden opnieuw de
   verzegeling, exclusiviteit en de actuele gegevens gecontroleerd.
4. Afwijking van het overdrachtsbewijs betekent STOP. Als er legitiem nieuw
   bedrijfsverkeer is geweest, vereist behoud van die nieuwe staat de hieronder
   beschreven onafhankelijke controle. Nooit het eerste overdrachtsbewijs
   aanpassen of een tweede start forceren. Bij fout tijdens hernoemen of start
   uitsluitend de dienstidentiteiten en status vaststellen. Geen automatische retry.
5. Na `RECOVERY_STARTED_VALIDATE_REQUIRED` staat herstart nog uit. Controleer de
   daadwerkelijke gezondheid, de verwachte schrijver, dienstspecifieke verwerking,
   vastgelegde koppelingen en uitblijvende dubbele consumptie. Alleen na akkoord:
   `dsm activate-recovery "$R" --approve "activate-recovery-$R"` gevolgd door
   `dsm check-recovery "$R"`. Controleer vóór de volgende rol precies één
   gezonde eigenaar. Stop bij een nieuw proces, health-fout, tellerwijziging,
   mislukte Git-guard of onduidelijke gegevensoverdracht. Een onverwacht actieve
   schrijver vereist onmiddellijke escalatie en afzonderlijke stopbevoegdheid.
6. Verifieer na herstel van de executor passief de reguliere taken 10, 12 en 13,
   harde foutstatus, nieuwe loguitvoer, markers, maandgrenzen en actuele
   zaakregistraties. Na herstel van de andere rollen gelden de bestaande
   gezondheidscontrole en aantoonbare berichtvoortgang. Geen testbericht,
   geforceerde schrijftaak, autorisatiewijziging of herstart van de oude dienst.

### Afzonderlijke route voor aantoonbaar gewijzigde gegevens

De besloten bon `/volume1/ssot-release-06/rollback/<rol>.frozen.json` bindt de oude en nieuwe
ID's, het herstel-ID, basis, image, maand, overdracht, verzegeling en actuele
gegevens. Een bevoegde, onafhankelijke beheerder controleert bij stilstaande
schrijvers of de actuele gegevens transactioneel intact zijn, overeenkomen
met de laatste externe commit en geen dubbele verwerking zullen veroorzaken.
Bij twijfel, extra maand, journal, onbekende schrijvers of ontbrekende
onafhankelijke bevestiging blijft de rol gestopt. Verwijder geen lock of WAL.

Uitsluitend na deze beoordeling en afzonderlijke toestemming mag CONTROL de
exacte goedgekeurde bon via een apart vertrouwd kanaal binden aan een
root-eigenaarbestand met modus 0600 zonder ACL of koppeling op
`/volume1/ssot-release-06-approval/<rol>.reviewed-live.json`. Schema voor de lokale beheerder:

~~~json
{"transaction":"CLEAN","writers":"FENCED","external":"RECONCILED","permission":"REUSE_CURRENT","proof":"<private onafhankelijke SHA-256 van de beoordeelde bevroren bon>"}
~~~

Alle waarden zijn verplicht. Geen goedkeuring afleiden van de huidige mutable
boom alleen. Gebruik na afzonderlijk akkoord in stap 3 uitsluitend
`dsm recover-current "$R" --approve "recover-current-$R"`. Exacte aansluiting
op de beschermde beoordeling is zowel vóór de naamswisseling als vlak vóór de
start vereist. Vervolg uitsluitend via stap 5. Bij drift blijven de schrijvers
gestopt. De engine wordt niet automatisch gerepareerd.

## Bewijsgrens

De 369/369 applicatietests en 20/20 gesimuleerde hersteltests van RELEASE-09
blijven afgesloten. De 20 aanvullende tests betreffen de nieuwe code met
synthetische bestanden, gesimuleerde rollen en geblokkeerde engine. Een
werkelijke NAS-handoff is niet uitgevoerd. Dit is een koud herstel van
container en Python op dezelfde goedgekeurde codebasis. Een fout in de
gemeenschappelijke baseline of de bedrijfslogica vereist afzonderlijk herstel.
Geen vrijgave van een functionele update, productieopdracht of merge.
