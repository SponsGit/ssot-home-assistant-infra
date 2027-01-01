# RELEASE-12 · DSM10.2 · RELEASE_HOLD

**Owner-adopted-current-state** is de actuele, door de eigenaar beoordeelde
uitgangssituatie. De historische authenticiteit is niet volledig bewezen.
De registratie doet uitsluitend een uitspraak over de gecontroleerde toestand
op het vastgelegde tijdstip. Een bekende afwijking van een beschermde referentie
blijft een veto. De bronboom kan zichzelf niet tot historisch bewijs verklaren.

## Status bij hervatting

De vorige invoer is op verzoek van CONTROL afgebroken. Er is geen bevestiging
van een geslaagde certificering. Voer bij ontbrekende rechtstreekse hosttoegang
uitsluitend deze stap uit als eigenaar in de bestaande DSM-SSH-sessie. Alleen
metadata van de twee mogelijke eigenaarsbewijzen en het gereserveerde doelpad
wordt opgevraagd. Geen service-inspectie, plan of opslagscan.

~~~sh
sudo /usr/bin/python3 -IBS - <<'PY'
import os,stat,sys
from pathlib import Path
try:
    root=Path('/volume1/ssot-release-06-approval')
    if os.geteuid()!=0 or root.resolve(strict=True)!=root or not root.is_dir():
        raise ValueError()
    def exists(item):
        try:
            item.lstat()
            return True
        except FileNotFoundError:
            return False
    old=exists(root/'release07.json')
    new=exists(root/'release12.json')
    stage=exists(Path('/volume1/ssot-release-06'))
    print('DSM10_1_RECEIPT='+('PRESENT_HOLD' if old else 'ABSENT'),
          'DSM10_2_RECEIPT='+('PRESENT_HOLD' if new else 'ABSENT'),
          'STAGE='+('OCCUPIED_HOLD' if stage else 'ABSENT'),'RELEASE_HOLD')
except Exception:
    sys.exit('CERTIFICATE_STATUS=UNKNOWN RELEASE_HOLD')
PY
~~~

Alleen driemaal ABSENT geeft ruimte voor de eigenaarshandeling na apart GO.
STOP bij PRESENT, UNKNOWN, een gebroken link, een fout of een bezet doel.
Een aanwezig bestand bewijst op zichzelf geen voltooiing. Open of overschrijf
het niet. De oude goedkeuringsmap, runtimebon, omgevingsboom, het controlebewijs
en het beschermde archief blijven in hun oorspronkelijke vorm beschikbaar.
DSM10.2 controleert de status opnieuw direct vóór registratie. Het oorspronkelijke
DSM10.1-pakket blijft bewaard als referentie. Gebruik uitsluitend de beoordeelde
opvolger voor deze certificering en voor eventuele latere lezing van dit bewijs.

## Wat de eigenaar aanvaardt

De eigenaar bevestigt in één afgeschermde handeling het actuele werkende
bedrijfsprofiel, de bedoelde afzonderlijke accounts, beide toegangen en de
aparte DSM-hersteltoegang. Weiger bij een bekende afwijking, uitgevallen
dienst of onverklaarde wijziging. De reeds beoordeelde tien buren en dertien
uitvoerbits blijven exact begrensd. Er volgt geen nieuwe Windows-aanmelding,
herhaling van geheimen of historische inventaris. Het oude Python-exemplaar
blijft buiten beide uitvoeringspaden.

* De bestaande strikte configuratielezer valideert drie afgebakende bronnen,
  veldtypen, dubbele of onverwachte sleutels, consistente accounts en
  endpointovereenkomsten. Lokale routes zijn beperkt tot de gereviewde
  lokale adresklassen en lokale namen. Er is geen nieuwe DNS-opvraag.
* De drie echte containers worden passief gekoppeld aan hun oorspronkelijke
  checkout, mounts, image, hoofdproces, herstartteller en gezondheid. De
  beheerdienst moet gezond zijn. De normalizer moet zijn eigen complete
  brokercontract daadwerkelijk in het actieve proces hebben. De begrensde
  vergelijking gebeurt uitsluitend in geheugen. Alleen een bestaande lokale
  brokerverbinding op de verwachte poort telt. Bij een numeriek adres moet de
  peer overeenkomen. Een lokale alias bewijst geen onafhankelijke DNS-identiteit.
  Ontbrekende proc-toegang, service-uitval of onverklaarde afwijking geeft HOLD.
* De eigenaar beoordeelt de al bekende werkende DB-, HA-, broker- en API-functies.
  Een actieve socket bewijst geen succesvolle applicatietransactie. Er is geen
  aanmeldverzoek, API-probe, publicatie of gegevensmutatie.
* De gekoppelde host- en integratie-identiteiten krijgen lokale publieke afleiding.
  Een aanwezige publieke partner moet gelijk zijn. De vastgezette serverpolicy,
  de exacte volgorde van beide goedgekeurde logins, de beoordeelde loginpositie
  en eerdere beschermde referenties blijven bindend. Tegenstrijdigheden stoppen
  vóór de toestemmingsvraag. De eigenaar stopt ook bij een elders bekende
  tegenstrijdige referentie.
* De bestaande omschakelbeveiliging blijft gelden. Git-pinning, bestandstoestand,
  schrijfgrenzen, markers, runtimebon, koude reserve, actuele operationele
  gegevens, taakgrenzen, schrijversuitsluiting en terugval blijven behouden.
  De productiebasis en alle overige modules blijven bytegelijk aan DSM10.1.

## Eén eigenaarshandeling, uitsluitend na toestemming

Gebruik de versiegebonden WSL-overgang in product-PR #296. Controleer het nieuwe
pakket buiten productie tegen de goedgekeurde DSM10.1-referentie en de beoordeelde
infrabron. Gebruik voor beschermd transport dezelfde eerder goedgekeurde route.
Gebruik nieuwe bestandsnamen. Bewaar het controlebewijs afzonderlijk en toets de
ontvangen bytes tegen de vertrouwde WSL-referentie vóór gebruik. De onderstaande
opdracht veronderstelt het gecontroleerde private bestand op het vaste pad.
Deze opdracht schrijft bij succes uitsluitend een **nieuw lokaal eigenaarbewijs**.
Zij valt buiten de huidige uitvoeringsmachtiging.

~~~sh
sudo /usr/bin/python3 -IBS '/volume1/ssot-release-06-approval/dsm10-02-b0d63397.py' certify --approve certify
~~~

De eigenaar typt alleen `ADOPT-CURRENT` in het verborgen toestemmingsveld, uitsluitend
wanneer de beschreven situatie klopt. Geen servicewaarde of SSH-vingerafdruk invoeren.
Afbreken bij elke andere prompt of iedere afwijking. De invoer vóór en na de beslissing
moet identiek blijven. Het pakket schrijft privé met exclusieve creatie, leest het
bewijs terug en controleert de effectieve bronnen. Verander of verwijder geen
bewijs bij een onderbreking. Ook een fout ná de eerste schrijfhandeling kan
een bezet bewijs achterlaten. Dan opnieuw alleen de status aan CONTROL melden.

Alleen `OWNER_ADOPTION=PASS` met `NEXT=CONTROL_REVIEW RELEASE_HOLD` sluit deze fase.
De controle blijft lokale, door de eigenaar bekrachtigde actuele provenance.
In het beschermde bewijs staan de tijd, beslissingsscope, operationele koppelingen
en brongebonden integriteitswaarden. Publiceer uitsluitend de vaste statusregels.
Geen stage, start, deploy, herbouw, wijziging aan bestaande toelatingen of
operationele vrijgave is onderdeel van deze fase.
