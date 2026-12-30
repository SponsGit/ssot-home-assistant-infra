# Release-isolatie van de DSM-uitvoeringsomgeving

Voorstel voor [productwerk #226](https://github.com/SponsGit/ssot-home-assistant/issues/226)
en [het versiegebonden productdraaiboek](https://github.com/SponsGit/ssot-home-assistant/blob/2688689/ai/PRODUCTION_GIT_ISOLATION.md).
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

## Preflight voor de eigenaar

Maak één vertrouwelijk overzicht van drie live rollen. Behoud de vijf
inactieve ontwikkelcontexten in hun oorspronkelijke stopstand.
Gebruik een afgeschermde eigenaarssessie. Registreer voor elk proces
effectieve en aanvullende groepen, juiste UID/GID, capabilities, projectbron,
device en inode, bindopties, geneste mounts, netwerk, opstartbeleid en
werkelijke taakidentiteit. Controleer ook een eventuele tweede alias via de
ontwikkelhome, het NAS-hoofdpad, SSH-bind, Docker-socket, sudo en exports.
Controleer de bron op Synology-rechten, geërfde ACL en het recht een bovenmap
te hernoemen. Deel geen inspectie-JSON, namen van privébestanden of
omgevingswaarden.

Onderstaande korte controle draait op de host. Geef enkel de drie bestaande
servicenamen in de volgorde uitvoerder, administratie en voertuigverwerker in
een privéterminal op. De controles gebruiken dezelfde bron als de eerste bind.
De gerapporteerde PID 1-identiteit moet worden aangevuld met de werkelijke
DSM- en workeridentiteit als het proces rechten laat vallen of SSH gebruikt.

```bash
set -euo pipefail
: "${EXECUTOR:?}" "${ADMIN:?}" "${NORMALIZER:?}"
for s in "$EXECUTOR" "$ADMIN" "$NORMALIZER"; do
  docker inspect --type container --format '{{.State.Running}} {{.HostConfig.Privileged}} {{.HostConfig.AutoRemove}} {{.HostConfig.RestartPolicy.Name}} {{range .Mounts}}{{if eq .Destination "/ssot"}}{{.Type}} RW={{.RW}}{{end}}{{end}}' "$s"
  p=$(docker inspect --type container --format '{{.State.Pid}}' "$s")
  test "$p" -gt 0
  awk '/^(Uid:|Gid:|Groups:|CapEff:|NoNewPrivs:)/ {print}' "/proc/$p/status"
  stat -Lc '%d:%i %u:%g %a' "/proc/$p/root/ssot" "/proc/$p/root/ssot/.git"
  awk '$5=="/ssot" || index($5,"/ssot/")==1 {print $3,$5,$6}' "/proc/$p/mountinfo" | head -32
done
```

Houd de cijfers binnen het beheerdersdossier. Verifieer buiten deze fragmenten
dat de hostbron exact overeenstemt met de bedoelde source. Een lege lijst
kan een verborgen bind of onjuiste context betekenen. Positieve ACL-toegang
en een schrijfbare bovenmap zijn blokkades. Bij onbekende opslagcontext of
onbekende alias blijft de overgang geblokkeerd.

## Ontwerp van de vervangende definitie

1. Bouw in een ander beheerpad een voorstel uit de **werkelijke** door de
   eigenaar bewaarde aanmaakdefinitie. Bewaar origineel, exacte image-ID,
   poortbinding, account, netwerken, werkmap, geheimenkoppelingen, gezondheid,
   logrotatie, DSM-doelen en herstelprocedure. Geen uitvoer van configuratie
   met secrets. Herbouw nooit vanuit alleen een geïnspecteerd fragment.
2. Geef alle consumenten dezelfde alleen-lezen bron op /ssot. Maak de hostbron
   ontoegankelijk voor de ontwikkelgebruiker buiten deze bind. Sluit writable
   aliases en mountbeheer door SSH-gebruikers en applicaties uit. Houd de
   privémappen voor VS Code, terminal en Codex persistent op het bestaande
   aparte homevolume. Start editors alleen in één onafhankelijke GitHub-clone.
   Geen gekoppelde werkboom, gedeelde common-dir of objectalternates.
3. Behoud de originele schrijfbare runtimegegevens als smalle geneste binds.
   Bevestig de feitelijke DSM-wrapperpaden. Controleer de bestaande
   tijdelijke locks van taken 10 en 13 binnen één uitvoerder, de maplock
   van 12 bij zijn log en alle markerbestanden. Splits schrijfrechten van
   editor en taakidentiteit. Bescherm de integriteit van scripts, hooks,
   omgevingsbestanden en de Python-omgeving. Hou het runtimepad voor de
   voertuigcache bereikbaar met dezelfde atomiciteitsgaranties. Onderzoek
   elke lokale administratieschrijver. Behoud HA-connectiviteit, broker,
   gegevensopslag en de externe taakresultaten.
4. Houd privégegevens buiten nieuwe ontwikkelclones. Een leesbare productiebind
   kan nog steeds gevoelige informatie tonen. Gebruik bij voorkeur een aparte
   ontwikkelcontainer zonder productiemount. Wanneer de bestaande uitvoerder
   bereikbaar moet blijven via Remote SSH, scherm de beheerder en de
   productiecredentials ook tegen die sessie af.
5. Test de gekozen bindings buiten productie met synthetische fixtures.
   Bewijs de schrijfblokkade op synthetische testpaden, de intacte Git-guard met een schone
   onafhankelijke checkout en werkende locks, logrotatie en statuspaden.
   Toets dat geen gedeelde administratie, objectalias of Git-omleiding
   terugkomt. Bevestig dat een Git-client in een aparte ontwikkelclone
   uitsluitend de eigen referenties kan bereiken.

## Vrijgave, volgorde en terugkeer

- Pauzeer grote voorbereidingen bij nieuwe swap-out. Werklastmetingen moeten
  ruimte voor de tijdelijke dubbele opslag en geheugenpieken aantonen.
- Controleer de onafhankelijke kopie en bewaar ieder origineel, inclusief
  alle inactieve werkboomregistraties en beide lokale stashes. Bevestig oude
  en nieuwe manifesten buiten de bronpool. Geen live overdracht bij lokaal
  werk zonder bewezen teruglezing. Onzichtbare paden blijven geblokkeerd voor
  opruiming, ook nadat het releasepad is afgeschermd.
- Laat de eigenaar het handovervenster kiezen met de operator van alle
  bewaakte taken. Controleer dat geen taak bezig is en er geen dubbel
  schrijfpad ontstaat. Bij onvoldoende stille tijd of ontbrekende
  herstarttoestemming blijft de bestaande runtime actief.
- Pas na expliciet akkoord en een succesvolle privéproef volgt de
  [gefaseerde productprocedure](https://github.com/SponsGit/ssot-home-assistant/blob/2688689/ai/PRODUCTION_GIT_ISOLATION.md).
  Bewaar de instelling voor automatische herstart per rol. Het standaardpaar
  in het draaiboek geldt alleen voor een gecontroleerde no-policy. Voor een
  afwijkend profiel is een apart, vooraf beproefd start- en terugvalpaar nodig.
- Bij een fout vóór de omschakeling blijft de actieve rol ongewijzigd.
  Na een fout tijdens de omschakeling isoleert de eigenaar de vervangende
  instantie, bewaart de nieuwe toestand, herbevestigt het exclusieve slot
  en herneemt uitsluitend de vooraf veiliggestelde versie. Controleer dat
  de oude en nieuwe consumer nooit tegelijk schrijven. Activatie van reeds
  gestopte ontwikkelcontainers blijft uitgesloten.
- Controleer na de overdracht guard, oude paden, tijdzone, logs, locks,
  vijf gekoppelde autonome successen per taak 10, 12 en 13, bronklokken en
  werkelijke voortgang. Controleer HA-bereikbaarheid via bestaand bewijs.
  Taak 11 blijft uit. Bij drift of terugval zonder schrijfgrens blijft HOLD.

De keuze van een nieuw image, het wijzigen van rechten, de vervanging van
een container, wijziging van taakdefinities en productie-integratie zijn
afzonderlijk beschermde besluiten.
