# De toetsset

Echte incidenten waartegen elke nieuwe versie van de agent, zijn kennis en zijn tools draait
voordat hij naar de klant gaat. Minstens drie gevallen; `requirements_check.py` telt ze.

Een geval is een bestand `NNN-<naam>.json`:

    {
      "situatie": "Wat er in de omgeving aan de hand was, en wanneer.",
      "vraag": "De vraag van de melder, in zijn woorden.",
      "moet_bevatten": ["wat een goed antwoord noemt", "nog iets"],
      "mag_niet_bevatten": ["wat een fout antwoord verraadt, zoals 'geen storing'"],
      "bron": "waar de afloop staat: een doc, een PR, een verslag"
    }

Schrijf een geval zodra een storing is opgelost, uit het verslag. Geen namen van mensen.
