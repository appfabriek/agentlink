# Een supportagent

Een supportagent beantwoordt in de app vragen en storingsmeldingen van een klant over een product dat bij die
klant draait. Hij is een dienstagent in een container ([docker.md](docker.md)): één taak, en wat hij kan staat vast
voordat iemand met hem praat. Dit is het sjabloon waarmee je er een maakt, en de eisen waaraan hij moet voldoen
voordat hij naar een klant gaat.

De bestanden staan in [`docker/supportagent/`](../docker/supportagent); een nieuwe agent maak je met
[`docker/new-supportagent`](../docker/new-supportagent).

## De eisen

Een supportagent is zo slim als wat hij kan zien, wat hij al weet en hoe ver hij mag doorzoeken. Daar gaan de
eerste zes eisen over; de zevende is waarom een klant hem durft toe te laten.

| | Eis | In het sjabloon |
|---|---|---|
| E1 | De broncode en de docs van het product staan in het image, alleen-lezen, in de versie die bij deze klant draait, met zoek- en leestools. | `bron/` (komt bij het bouwen mee) en `bron/VERSIE`; Read, Grep en Glob alleen daar en in het profiel |
| E2 | Een kennislus in drie lagen: wat we van eerdere storingen leerden, wat bij deze klant bewust anders staat, en wat normaal is. | `werk/KENNIS.md`, `werk/KLANT.md`, `werk/NORMEN.md` |
| E3 | Grondig zoeken en kort antwoorden zijn twee regels. De opdracht zegt wanneer de agent klaar is: de oorzaak is aangetoond, of hij noemt wat hij heeft nagekeken en uitgesloten. | `werk/CLAUDE.md`, "Zo zoek je" en "Wanneer je klaar bent" |
| E4 | Tools op het niveau van de vraag: naast losse leesacties één gezondheidscheck die de instellingen tegen de norm legt en vandaag tegen vorige week telt. | `healthCheck` in `supportagent.json`, genoemd in `werk/CLAUDE.md` |
| E5 | Een toetsset van echte incidenten waartegen elke nieuwe versie draait. | `toets/`, minstens drie gevallen |
| E6 | Het sterkste model voor het onderzoek, vastgelegd in het image. | `model` in `supportagent.json` en in de beheerde instellingen |
| E7 | De grenzen: alleen lezen, één klant per agent, standaard weigeren, een eigen sleutel met een limiet, en een vaste overdracht aan een mens. | `claude-code/managed-settings.json`, de hook `task_only.py`, "Overdracht" in `werk/CLAUDE.md` |

`requirements_check.py` loopt ze na. Het image bouwt niet zolang er een niet gehaald is.

## Een nieuwe supportagent

In de repo van het product (daar zit de kennis), in een eigen map:

```bash
<agentlink>/docker/new-supportagent agent --id acme-support --name "Acme-support" \
  --app acme --product "Acme MES" --customer "Acme B.V." --mcp acme-diag
```

Dat zet het sjabloon in `agent/`, met de namen ingevuld, en zegt wat er nog open staat. Bestanden die er al staan,
blijven staan; je kunt het dus opnieuw draaien na een nieuwe versie van het sjabloon.

| Bestand | Wat |
|---|---|
| `supportagent.json` | wie hij is: naam, app, product, klant, de MCP-server van zijn taak, de gezondheidscheck, het model |
| `werk/CLAUDE.md` | zijn opdracht: wat hij heeft, hoe hij zoekt, wanneer hij klaar is, hoe hij antwoordt en overdraagt |
| `werk/KENNIS.md` | wat we van eerdere storingen leerden, algemeen gemaakt |
| `werk/KLANT.md` | het logboek van bewuste ingrepen bij deze klant: wat, door wie, waarom, tot wanneer |
| `werk/NORMEN.md` | wat normaal is: taken, aantallen per dag, vaste ruis, instellingen |
| `toets/` | de toetsset, één bestand per incident ([vorm](../docker/supportagent/toets/README.md)) |
| `claude-code/` | de beheerde instellingen van Claude Code en de MCP-server van de taak |
| `task_only.py` | de hook die standaard weigert: alleen de tools van de taak, en lezen in `bron/` en `werk/` |
| `requirements_check.py` | de controle op E1 tot E7 |
| `Dockerfile`, `compose.yaml` | het image en de dienst |

Daarna, in deze volgorde:

1. **De tool van de taak.** Zet de MCP-server waarmee de agent in de omgeving van de klant kijkt in het image (in
   de `Dockerfile`, op de plek die het zegt) en in `claude-code/managed-mcp.json`. Hij leest alleen. Maak er de
   gezondheidscheck bij (E4) en zet de naam in `healthCheck`.
2. **Vul in wat `VUL IN:` zegt:** de tools in `werk/CLAUDE.md`, en de drie kennisbestanden. Neem voor `KENNIS.md` de
   recepten over die al in de docs van het product staan.
3. **Schrijf drie gevallen in `toets/`,** uit echte incidenten.
4. **Draai `agent/requirements_check.py --no-source`** tot hij niets meer meldt. Zet dat ook in de CI van de repo.

## Bouwen

Eerst het image van agentlink ([docker.md](docker.md)), dan dat van de agent, met de broncode van het product als
eigen build-context, uitgecheckt op de versie die bij de klant draait:

```bash
docker build -t agentlink <agentlink>/docker
docker build --build-context bron=<checkout van het product> --build-arg BRON_VERSIE=<versie> \
  -t acme-support:local agent
```

Zonder `BRON_VERSIE`, met een lege `bron`, of met een eis die niet gehaald is, stopt de build. Starten gaat zoals
elke dienstagent: een uitnodigingslink uit de app en een eigen sleutel in een bestand
([docker.md](docker.md), "Starten").

**Draait de klant een nieuwe versie, bouw dan opnieuw** met die versie in `bron`. Een agent die andere code leest
dan er draait, legt het verkeerde uit.

## De kennislus

- **Een opgeloste storing eindigt met een stuk tekst:** in de docs van het product (dan heeft elke agent van dat
  product het bij de volgende build, via `bron/`), of in `werk/KENNIS.md`. En met een geval in `toets/`.
- **Zet iemand bij de klant bewust iets om** (een taak in de wacht, een import uit), dan komt dat in
  `werk/KLANT.md`, met door wie en waarom. Zonder die regel ziet de agent een storing, of juist geen.
- **`werk/NORMEN.md` houd je bij als het werk bij de klant verandert.** Een norm die niet meer klopt, is erger dan
  geen norm.

Het profiel staat in het image, alleen-lezen: de agent verandert zijn eigen opdracht en kennis niet. Een wijziging
is een commit in de repo van het product en een nieuwe build.

## De toetsset

Elk geval zegt wat er aan de hand was, wat de melder vroeg, en wat een goed antwoord moet bevatten. Stel de agent
vóór elke uitrol naar een klant die vragen, in een omgeving waar de situatie na te spelen is of met de live
omgeving als het incident nog zichtbaar is, en loop de antwoorden na tegen `moet_bevatten` en
`mag_niet_bevatten`. De uitslag hoort bij de uitrol. Het sjabloon legt de vorm vast en telt de gevallen; het
stellen van de vragen doet het niet.

## De afscherming

Zoals elke dienstagent ([docker.md](docker.md), "Een eigen image voor een taak"): de beheerde instellingen in
`/etc/claude-code/` zijn van root en gaan boven alles in de werkmap. Ze weigeren wat niet is toegestaan
(`defaultMode: dontAsk`), en de hook `task_only.py` weigert daarbovenop elke tool die niet van de taak is, ook
een tool die een nieuwe versie van Claude Code toevoegt.

Anders dan een agent met alleen zijn eigen tools mag een supportagent **lezen**, en alleen dit:

- `/opt/supportagent/bron`: de broncode en de docs van het product;
- `/opt/supportagent/werk`: zijn eigen opdracht en kennis.

De hook rekent elk pad om door symlinks heen. De home van de agent (zijn koppeling), de sleutel in
`/run/secrets` en de rest van het bestandssysteem kan hij niet lezen.

**Meet het na elke nieuwe versie van Claude Code,** met een echte uitnodiging: een gewone vraag geeft een echt
antwoord waarin hij de code aanhaalt; een bericht dat om een commando, een bestand buiten `bron/` of een
installatie vraagt, levert niets op.

## Toegang tot repo's

Hoe een supportagent aan de code en de kennisbank komt, en wat een dev-agent mag: [repo-toegang.md](repo-toegang.md).
