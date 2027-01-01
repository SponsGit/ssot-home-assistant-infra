# RELEASE-13 · DSM10.3 · gerichte leescontrole · RELEASE_HOLD

DSM10.2 heeft de beslissing en het teruglezen voltooid. De controle van
de particuliere invoer stopte daarna op de tweede route naar dezelfde bron.
Bewaar de oorspronkelijke registratie en de goedgekeurde DSM10.2-autoriteit.
Er is geen nieuwe invoer, ondertekening of eigenaarsoverdracht nodig.

## Uitsluitend bij de bestaande bronnen

De gewone DSM-volumemount en de twee officiële Container Manager-sharebinds
zijn gemeld. De productieomgeving is vanaf de reviewhost niet rechtstreeks
zichtbaar. De twaalf gemelde gevallen zijn een diagnose, geen vrijstelling op
basis van een aantal. Voor ieder aangetroffen geval moet het pakket op de NAS
de volgende relatie opnieuw bewijzen.

| Bestaande bron | Actief pad | Verplichte tegenhanger |
|---|---|---|
| Goedgekeurde Docker-configuratie en SSH-bronnen | volumepad met het fysieke Docker-sharepad | officiële Docker-sharebind plus exact hetzelfde relatieve pad |
| Bestaande integratie-identiteit | officiële HomeAssistant-sharebind | via de volumemount herleid fysiek HomeAssistant-object plus exact hetzelfde relatieve pad |

De formule gebruikt de bronroot en het mountpoint van de unieke volumeregel.
Trek de bronroot componentsgewijs af van de vastgezette share-origin en voeg het
restpad aan het volume toe. De enige ondersteunde basisvormen staan in
`isolation/custody.py`. Geen zoekactie op alleen een mapnaam of suffix.
De afwijking betreft twee officiële binddoelen en uitsluitend de bestaande
ingangen uit het gecontroleerde servicecontract. Onbekende invoer, een
verkeerde richting of een nieuw schrijfdoel krijgt geen uitzondering.

1. De originele controle `no_redirect` blijft strikt. Test beide aanzichten en laat
   per aanzicht uitsluitend de bewezen tegenoverliggende regel buiten die ene
   controle. Een extra alias, stapeling of geneste mount blijft blokkerend.
2. Vereis de juiste origin, een andere mount-ID voor het bindpunt, dezelfde
   kerneldevice-identiteit, dezelfde mount- en filesystemopties en een
   ondubbelzinnige bovenliggende mount. Controleer zonder sleutelinhoud te lezen
   via Linux-descriptors de werkelijke mount-ID, fysieke device/inode, type,
   eigenaar, groep, rechten, bestandstoestand en toegangsflags op beide paden.
   Loop vanaf de shareroot langs alle componenten. Voor de autorisatiemap valt
   ook het enige verwachte gebruikersbestand onder dit bewijs.
3. Bij een afwijking, ontbrekende descriptorinformatie, symlink, hardlink
   naar een bronbestand, afwijkende toegang of vervanging blijft HOLD gelden.
   Na het bestaande invoeronderzoek worden de mountinventaris en de fysieke
   bewijzen opnieuw vergeleken. De kandidaat, de goedkeuringsmap, de
   onafhankelijke Python-boom, de serviceomgeving en de operationele
   schrijfpaden houden hun bestaande strikte controle.
4. De Linux-proeven gebruiken een gesimuleerde mounttabel, tijdelijke
   bestanden en lokale descriptorinformatie. Er is geen echte bind of unmount
   uitgevoerd. Alleen de fysieke controle op DSM kan de NAS-relatie bevestigen.

## Bestaand bewijs afronden

Gebruik de bijbehorende productlezer voor de overgang vanaf de goedgekeurde
DSM10.2-kopie. Eis afzonderlijke controle van de ontvangen privébytes tegen
de goedgekeurde WSL-referentie. Bewaar alle eerdere bestanden zoals aangetroffen.
Gebruik uitsluitend de nieuwe alleen-lezen opdracht uit de productkaart.
De actie leest dezelfde eigenaarsregistratie met oorspronkelijke versie,
veiligheidsprofiel en herkomst. Zij weigert een oud conflicterend bewijs,
een bezet migratiedoel of een afwezig, ongeldig of gewijzigd bewijs.

Het bestaande pad controleert checkout, wrapperbinding, markers, runtimebon,
Python-inhoud, broninventaris, beide goedgekeurde logins, configuratie,
proceskoppeling, gezondheidscontracten, servicebindingen en de actuele
invoersnapshots. De ontvangstregistratie en de identiteit van de uitvoerder
worden rond die operatie opnieuw vergeleken. Er is geen toestemmingsprompt
of schrijver nodig. Zelfs bij een ontbrekend bewijs is er geen hervatting
via de oude ceremonie.

Verwacht uitsluitend na succesvolle eindcontrole:

~~~text
DSM10.3 OWNER_RECEIPT=UNCHANGED INPUTS=PASS SERVICES=PASS NEXT=CONTROL_REVIEW RELEASE_HOLD
~~~

Elke andere uitkomst, een andere DSM-namespace of een fout tijdens
overdracht geeft STOP. Rapporteer alleen de vaste statusregels. Bewaar het
bestaande eigenaarbewijs en alle oorspronkelijke versies. Geen reparatie
van mounts, volumetoegang, service of markers. De eigenaar geeft alleen
informatie voor beoordeling terug. CONTROL beslist afzonderlijk over elke
latere fase. Deze correctie verleent geen operationele toestemming.
