# Toegang van agents tot repo's

Besluit van Geert, 7 december 2026. Dit is het ontwerp; de twee GitHub Apps bestaan nog niet. Tot die tijd leest
de uitrol met de toegang die rzdm3 al heeft.

Uitgangspunt: een agent krijgt nooit een blijvende GitHub-sleutel in zijn container. De uitrol op rzdm3 houdt de
toegang vast en geeft de agent alleen wat zijn rol nodig heeft.

| | Supportagent | Dev-agent |
|---|---|---|
| Code | alleen lezen | lezen en schrijven |
| Kennisbank | lezen en schrijven, via een voorstel | n.v.t. |
| Een PR samenvoegen | nee | nee |

## Supportagent

- **Code, alleen lezen.** De agent heeft geen toegang tot GitHub. De uitrol checkt de repo's uit in de versie van de
  klant en zet de code alleen-lezen in het image (`bron/`, eis E1 in [supportagent.md](supportagent.md)). Een repo
  erbij is een regel in de configuratie van de agent, geen sleutel.
- **Kennisbank, lezen en schrijven.** De kennis staat in een eigen repo per klant (`<klant>-kennis`), los van de
  code. De agent schrijft in een map in zijn container; de uitrol zet dat als pull request in die repo. Een mens
  keurt het voorstel goed. Zo kan één verkeerd gesprek de kennisbank niet vervuilen. Na de merge komt de kennis bij
  de volgende uitrol in het image.

## Dev-agent

- **Code, lezen en schrijven.** De uitrol vraagt per taak een token aan dat een uur geldig is en alleen voor de
  gekozen repo's werkt. De agent pusht branches en opent pull requests.
- **Niet samenvoegen.** Een token dat mag schrijven, mag bij GitHub ook samenvoegen. Het verbod staat daarom op de
  repo: een regel op `main` die een pull request en een goedkeuring van een mens eist, zonder uitzondering voor de
  App. Zijn eigen pull request kan de agent niet goedkeuren.
- **Niet:** het recht op workflows (de CI aanpassen) en beheerrechten (de regel uitzetten).
- **De regel op `main` staat aan voordat de agent start.** De controle van het sjabloon weigert anders.

## Twee GitHub Apps

De rechten van een GitHub App gelden voor de hele App. Daarom twee:

| App | Recht | Voor |
|---|---|---|
| Appfabriek Support | code lezen; pull requests in de kennisrepo | de uitrol van een supportagent |
| Appfabriek Dev | code schrijven, pull requests | de dev-agent |

De klant installeert de App zelf op de repo's die hij kiest en trekt hem zelf weer in. Wie alleen support afneemt,
geeft nooit schrijfrechten op code. De privésleutel van elke App staat bij `ops` op rzdm3, niet in een container.
