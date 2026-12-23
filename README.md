# Obstdrama – Folgen für TikTok @obstdrama.folgen
Alles liegt im Branch `videos`. Fertige Videos: `videos/obstdrama-NNN.mp4`, Quellen: `folgen/NNN/`.

**Zuerst auch STRATEGIE.md lesen und die Erkenntnisse in der neuen Folge umsetzen.**

## Neue Folge bauen
1. `werkzeug/setup.sh` (einmal pro Sitzung, lädt Sprachausgabe, ca. 3 Min.)
2. `cp -r folgen/VORIGE folgen/NNN`, darin `cache/` löschen, dann anpassen:
   - `audio.py`: Drehbuch `L` (Figur, Text, Pause danach, Kamera, Flags). `*Wort*` = gelb, `AAAAH` = Schrei. Musik und Effekte unten hängen an Szenennummern `S[...]`: für jede Folge neu zuordnen und variieren.
   - `page.html`: Zeichnung, Figuren, Orte, Kamera `CAM`, Folgennummer und Text auf Titel- und Endbild.
3. `werkzeug/ton.sh NNN` (ca. 5 Min., im Hintergrund starten oder mit langem Timeout), dann `cd folgen/NNN && python3 r.py p ZEIT ZEIT …` für Standbilder p00.jpg …
4. `werkzeug/video.sh NNN` rendert, mischt auf -14 LUFS und prüft Länge und Verständlichkeit.

## Feste Vorgaben
- 1080x1920, 30 fps, immer über 61 Sekunden (Ziel 62 bis 75). Haken in den ersten 2 Sekunden, Titelbild erst nach dem Haken, am Ende Cliffhanger und eine Frage für die Kommentare.
- Text zwischen y 230 und 700, rechts 120 px frei, unten 400 px frei. Echte Umlaute.
- Stimmen (werkzeug/sprich.py) nie wechseln: E Erika Erdbeere (dramatisch), B Bernd Banane (trocken, genervt), K Kevin Kiwi (nervös), U Unbekannter (sehr tief, langsam). Neue Figuren bekommen eine eigene, noch freie Sprecher-Nr. 0 bis 9.
- Sichtbar lassen: „Stimmen: KI-generiert“ (Lizenzpflicht, lizenz/). Beim Posten KI-Label an.
- Nur eigene Figuren und selbst erzeugte Musik. Keine fremden Figuren, Marken, Songs, echten Personen.
- Jede Folge braucht eine eigene Idee, eigene Pointen, mindestens einen neuen Bildeinfall (Ort, Figur, Requisite, Animation) und einen anderen Aufbau. Keine Schablone mit ausgetauschtem Text.

## Folgen (Seriengedächtnis)
| Nr | Titel | Handlung | Offen | Gags, schon benutzt |
|---|---|---|---|---|
| 001 | Wer hat mich angebissen? | Erika fehlt morgens um sieben ein Stück. Zahnabdruck. Kevin behauptet, er habe keine Zähne, hat aber welche („nur geliehen“). Licht geht aus, gelbe Augen: „Wer hat das Licht ausgemacht?“ „Von … mir.“ | Wer ist der Unbekannte mit den gelben Augen? Von wem hat Kevin die Zähne? Wer hat Erika angebissen? | Wir haben keine Beine; Kühlschrank kaputt; geliehene Zähne; alle schreien im Dunkeln |

## Posts und Ergebnisse
| Nr | Gepostet | Uhrzeit | Aufrufe (nach Tagen) | Lehre |
|---|---|---|---|---|
| 001 | 23.12.2026 | 18:00 | | |
