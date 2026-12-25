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
   Danach immer Standbilder aus dem FERTIGEN Video ansehen (beide Hälften). `page.html` muss mit `<meta charset="utf-8">` beginnen, sonst werden Umlaute zufällig kaputt gerendert (in 004 passiert und behoben).

## Feste Vorgaben
- 1080x1920, 30 fps, immer über 61 Sekunden (Ziel 62 bis 75). Haken in den ersten 2 Sekunden, Titelbild erst nach dem Haken, am Ende Cliffhanger und eine Frage für die Kommentare.
- Text zwischen y 230 und 700, rechts 120 px frei, unten 400 px frei. Echte Umlaute.
- Stimmen (werkzeug/sprich.py) nie wechseln: E Erika Erdbeere (dramatisch), B Bernd Banane (trocken, genervt), K Kevin Kiwi (nervös), U Unbekannter (sehr tief, langsam). G Günther Rosine (dieselbe Stimme wie U, aber zügiger, weil U zu viel Zeit frisst; Höhenanhebung in 002/audio.py mitnehmen, sonst ist er unverständlich), X Dietmar Drachenfrucht, bis 002 die Gestalt im Kühlschrank (Sprecher 1, freundlich-unheimlich), R Richterin Zitrone (Sprecher 0, streng), C die Trauben-Jury (Sprecher 4, dreifach geschichtet, siehe 004/audio.py). Neue Figuren bekommen eine eigene, noch freie Sprecher-Nr. 0 bis 9.
- Sichtbar lassen: „Stimmen: KI-generiert“ (Lizenzpflicht, lizenz/). Beim Posten KI-Label an.
- Nur eigene Figuren und selbst erzeugte Musik. Keine fremden Figuren, Marken, Songs, echten Personen.
- Jede Folge braucht eine eigene Idee, eigene Pointen, mindestens einen neuen Bildeinfall (Ort, Figur, Requisite, Animation) und einen anderen Aufbau. Keine Schablone mit ausgetauschtem Text.
- Sehr kurze Einwortsätze von Bernd werden leicht unverständlich: Pointen lieber mit 3 bis 5 Wörtern, Paukenschlag erst nach dem Wort.

## Folgen (Seriengedächtnis)
| Nr | Titel | Handlung | Offen | Gags, schon benutzt |
|---|---|---|---|---|
| 001 | Wer hat mich angebissen? | Erika fehlt morgens um sieben ein Stück. Zahnabdruck. Kevin behauptet, er habe keine Zähne, hat aber welche („nur geliehen“). Licht geht aus, gelbe Augen: „Wer hat das Licht ausgemacht?“ „Von … mir.“ | Wer ist der Unbekannte mit den gelben Augen? Von wem hat Kevin die Zähne? Wer hat Erika angebissen? | Wir haben keine Beine; Kühlschrank kaputt; geliehene Zähne; alle schreien im Dunkeln |
| 002 | Der Zeuge ist eine Rosine | Heiligabend, verschneiter Morgen. Die gelben Augen sind eine Lichterkette, gehalten von Günther, einer winzigen Rosine mit tiefer Stimme (sitzt seitdem auf Kevins Kopf). Kevins Zähne sind Omas Gebiss aus dem Glas im Bad. Zahn-Test am Lebkuchenherz: Omas Gebiss hat keine Lücke, der Abdruck auf Erika schon, also ist Kevin unschuldig (und jetzt zahnlos). Günther: Der Täter kommt aus dem Kühlschrank. Die Tür geht auf: schwarze, stachelige Gestalt mit roten Augen und Zahnlücke. | Wer wohnt im Kühlschrank? Wie kam er hinein, wenn seit Montag niemand reinging? Hat er Erika wirklich gebissen? Was macht Kevin ohne Zähne, und merkt Oma etwas? | Gelbe Augen = Lichterkette; Strom ist teuer; früher mal Traube; „Jemand mit Zähnen“/„Fall gelöst“; Omas Gebiss hüpft und beißt; Pfeifen ohne Zähne; „Rein nicht. Aber raus.“; Schild AUSSER BETRIEB; „Gibt es noch Nachtisch?“ |
| 003 | Der Drache im Kühlschrank | 1. Weihnachtstag, morgens. Die Gestalt ist Dietmar Drachenfrucht (Stimme X, pink mit grünen Zacken, Zahnlücke, rote Augen). Er wohnt seit Ostern hinter dem Senf im Kühlschrank, deshalb musste niemand hinein. Rote Augen, weil das Licht im Kühlschrank nie ausgeht. Er gibt zu: Er hat Erika gebissen (dachte, sie sei Nachtisch), aber nur EINMAL. Günther zählt drei Bisse. Bernd hat die ganze Folge über einen roten Marmeladenfleck am Mund: „Nur … ein bisschen Erdbeere.“ | Hat Bernd Erika angebissen? Es sind drei Bisse, einer von Dietmar: Wer war Nummer 2 und 3? Was macht Kevin ohne Zähne, und merkt Oma etwas? Dietmar steht jetzt links vor dem offenen Kühlschrank. | Geht das Licht im Kühlschrank wirklich aus/nie aus; Drache oder Drachenfrucht; Feuer speien = Eiswürfel „für Limo“; seit Ostern hinter dem Senf (Kalender-Zeitraffer mit Verkleidung); Nachtisch/Hauptspeise; „nur einmal“/Eins-zwei-drei; versteckter Fleck, Marmelade, welche Sorte |
| 004 | Das Obstgericht | 2. Weihnachtstag, neuer Ort: Gerichtssaal auf dem Küchentisch. Bernd ist angeklagt und sitzt im Toaster, der ein Lügendetektor ist (Zeiger WAHR/LÜGE; bei jeder Lüge fliegt Bernd raus). Richterin Zitrone mit Sahneperücke, Jury aus Trauben (Günthers Enkel). GELÖST: Bernds Fleck ist Erdbeermarmelade auf Toast, im Glas war Erikas Tante Gerda. Bernd sagt die Wahrheit: Er hat Erika nicht gebissen. Aber „Mag er sie?“ „Überhaupt nicht.“ → LÜGE, er fliegt bis zur Decke, mit Herz. Erika: „Ich weiß von gar nichts!“ → der Toaster schlägt auf LÜGE aus. | Was verschweigt Erika, hat sie sich selbst gebissen? Wer war Biss 2 und 3? Mag Bernd Erika wirklich? Was macht Kevin ohne Zähne, und merkt Oma etwas? | Nur auf Toast; Zitrone ist sauer; Obst-Gericht = zwei Portionen; Schuldig, bevor es anfängt; Trauben = Enkel; Tante Gerda im Marmeladenglas „mit ganzen Früchten“, „sehr süß“; Toaster-Lügendetektor; „Hier oben lügt keiner“; „Der Toaster ist kaputt“ + Rauswurf |

## Posts und Ergebnisse
| Nr | Gepostet | Uhrzeit | Aufrufe (nach Tagen) | Lehre |
|---|---|---|---|---|
| 001 | 23.12.2026 | 18:00 | am 23.12. (3 Std. nach Post) meldet Metricool noch keine Daten | laut Metricool veröffentlicht; am 24.12. abends weiterhin keine Videodaten in Metricool; am 25.12. abends ebenso |
| 002 | 24.12.2026 | 10:00 (Bestwert laut Metricool 1471; zweitbeste Stunde 18 Uhr) | am 24.12. (11 Std. nach Post) noch keine Daten; am 25.12. abends ebenso | laut Metricool veröffentlicht. Haken: Stimme und gelbe Augen im Dunkeln; Länge 75 s |
| 003 | 25.12.2026 | 10:00 (Bestwert laut Metricool 1379; zweitbeste Stunde 12 Uhr mit 1251) | am 25.12. (11 Std. nach Post) noch keine Daten | laut Metricool veröffentlicht. Haken: Alltagsfrage „Geht das Licht im Kühlschrank wirklich aus?“ mit dunkler Gestalt; Hauptfigur Dietmar; Suchspiel (Fleck an Bernds Mund) als Kommentarfrage; Länge 70 s |
| 004 | 26.12.2026 | 12:00 (geplant, Test der zweitbesten Stunde: 815; Bestwert 10 Uhr mit 852) | | Haken: Anklage „Hast du Erika gegessen?“ „Nur auf Toast.“; Hauptfigur Bernd; Ort Gerichtssaal; Liebes-Andeutung als Kommentaranreiz; Cliffhanger: Lügt Erika?; Länge 67 s |
