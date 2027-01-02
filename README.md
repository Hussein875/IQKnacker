# IQKnacker – Video-Generator

> Beschreibt das alte Format mit einem Rätsel pro Video. Was für neue Folgen gilt, steht in `CLAUDE.md`.

Erzeugt aus einer Rätsel-Liste (`raetsel.json`) automatisch fertige Hochformat-Videos für TikTok, Reels und Shorts – ohne Stimme, mit Text, Grafik, Musik und Soundeffekten.

**Ablauf jedes Videos (1080 × 1920, 30 fps, H.264, ca. 15–28 Sekunden – im Schnitt 18 s leicht, 21 s mittel, 24 s schwer):**

| Abschnitt | Dauer | Inhalt |
|---|---|---|
| Lesen | je nach Textlänge | Das Rätsel ist **sofort** zu sehen und zoomt kurz heran, darüber ein Spruch passend zur Schwierigkeit („Die meisten liegen hier falsch 🤯“). Noch **kein Countdown** – erst in Ruhe lesen (ca. 14 Zeichen pro Sekunde, 1,5–10 s). |
| Denkzeit | 5 / 7 / 10 s | Der Ring-Countdown erscheint, Ticken und Beat setzen ein – **leicht 5 s, mittel 7 s, schwer 10 s**. Zwischendurch wechselt der Spruch („Nicht raten – denken! 🧠“) oder ein **Tipp** erscheint. |
| Schlussphase | letzte 2–3 s | Ring wird rot, Zahl wackelt, Druckwellen, roter Rand, Musik doppelt so schnell, Spruch „Jetzt wird's knapp! 😬“ |
| Zeit um! | 0,7 s | „⏱️ ZEIT UM!“ mit rotem Blitz, Einschlag und Gong |
| Kommentar-Pause | 2,1 s | „**Jetzt kommentieren!** Deine Antwort in die Kommentare 👇 – Auflösung in 3 · 2 · 1“ |
| Auflösung | 3,5–8 s | Grünes „AUFLÖSUNG“, die Lösung groß, darunter die Erklärung (so lange, dass man sie lesen kann). Bei Suchrätseln wird das gesuchte Zeichen eingekreist. |
| Abschluss | 2,2 s | „Hattest du's? Schreib ✅ oder ❌ in die Kommentare 👇 – Und bei welcher Sekunde? ⏱️“ – blendet dann in den ersten Frame über, damit das Video **nahtlos loopt** |

Es werden **keine Antworten vorgegeben**: Die Zuschauer sollen rätseln, nicht raten. Mit `--ohne-aufloesung` entstehen Videos ohne Lösung (stattdessen eine Endkarte mit der Kommentar-Frage) – praktisch, um beide Varianten zu vergleichen. **Seit 22.11. pausiert:** Rätsel ohne Auflösung erst wieder, wenn die Lösung automatisch kommt (z. B. „Lösung von gestern“ im nächsten Video) – nie etwas versprechen, das jemand von Hand erledigen müsste.

---

## Installation

Voraussetzung: **Python 3.8 oder neuer** ([python.org](https://www.python.org/downloads/)).

```bash
pip install -r requirements.txt
python generate.py --check
```

`--check` zeigt, ob Python, Pillow, numpy, FFmpeg, Schriften, Musik und Logo gefunden werden. Fehlende Python-Pakete installiert das Skript beim ersten Start auch selbst.

**FFmpeg:** Ist FFmpeg auf dem Rechner installiert, wird es benutzt. Sonst nimmt das Skript automatisch die FFmpeg-Version aus dem Paket `imageio-ffmpeg` (wird über `requirements.txt` mitinstalliert) – du musst also nichts extra installieren.

---

## Benutzung

```bash
python generate.py                # alle Rätsel mit Status "neu"
python generate.py --id 5         # nur Rätsel 5 (egal welcher Status)
python generate.py --id 3 7 9     # mehrere bestimmte Rätsel
python generate.py --alle         # alle Rätsel erzeugen
python generate.py --vorschau     # nur Vorschaubilder, schnell zum Kontrollieren
python generate.py --ohne-musik   # Videos ohne Musik (z. B. für Trend-Sounds in der App)
python generate.py --ohne-effekte # ohne Ticken, Tipp-Pling und Gong
python generate.py --ohne-aufloesung # Lösung nicht im Video zeigen (Vergleichs-Variante)
python generate.py --liste        # Übersicht aller Rätsel mit Status
python generate.py --doppelte     # ähnliche Rätsel finden (gleiche Idee, Text, Lösungswort …)
python generate.py --plan 7       # Posting-Plan für eine Woche (siehe unten)
```

### Rätsel automatisch erzeugen lassen

Zwei Rätselarten kann das Skript selbst bauen – die Lösung rechnet es dabei selbst aus, sie stimmt also garantiert:

```bash
python generate.py --neu-emoji 5                       # 5 Emoji-Gleichungen (gemischte Schwierigkeit)
python generate.py --neu-finde 5                       # 5 „Finde die 9“-Suchrätsel
python generate.py --neu-emoji 3 --schwierigkeit schwer
```

- **Emoji-Gleichungen** (`🍎 + 🍎 = 4 …`): Bei *mittel* wird multipliziert, bei *schwer* muss man in den Hinweisen teilen und in der Frage an Punkt vor Strich denken – wer stur von links rechnet, liegt falsch. Das sorgt für Diskussionen in den Kommentaren.
- **Finde die 9:** Ein Gitter aus gleichen Zeichen mit genau einem abweichenden (je schwerer, desto größer das Gitter und desto ähnlicher die Zeichen). Reihen und Spalten sind nummeriert; in der Auflösung wird das Zeichen eingekreist.

Die neuen Rätsel landen mit Status `neu` in `raetsel.json`. Danach wie gewohnt `python generate.py`.

### Was im Ordner `output/` entsteht (Beispiel Rätsel 5)

| Datei | Inhalt |
|---|---|
| `005_iq.mp4` | das fertige Video |
| `005_iq.png` | Vorschaubild des Rätsels (auch als TikTok-Titelbild geeignet) |
| `005_iq_aufloesung.png` | Vorschaubild der Auflösung – zum Kontrollieren von Lösung und Erklärung |
| `005_iq_caption.txt` | Caption + 5 Hashtags zum Reinkopieren |
| `005_iq_kommentar.txt` | Kommentar zum Anpinnen („Hattest du's? ✅ oder ❌ …“ mit der Lösung) |

Nach einem erfolgreichen Video wird der Status in `raetsel.json` von `neu` auf `erstellt` gesetzt. Auf `gepostet` springt er **automatisch**: `--plan` (siehe unten) trägt bei jedem Rätsel seinen Termin ein (`"termin": "2026-10-25 18:30"`), und sobald der vorbei ist, zählt das Rätsel beim nächsten Aufruf von `generate.py` als gepostet. Du musst also nichts abhaken – nur die Videos so einplanen, wie es im Plan steht.

Nur wenn du ein Video **außerhalb des Plans** postest, markierst du es selbst:

```bash
python generate.py --gepostet 36          # ein Rätsel
python generate.py --gepostet 36 53 81    # mehrere auf einmal
python generate.py --liste                # Status (und geplante Termine) kontrollieren
```

**Reihenfolge:** `python generate.py` arbeitet die Rätsel in der Reihenfolge der Datei ab. Sie ist so sortiert, dass sich leicht, mittel und schwer abwechseln und nie zwei gleiche Kategorien hintereinander kommen – am besten in dieser Reihenfolge posten.

### Wöchentliche Planung in der Cloud

Jeden Sonntagmorgen plant eine Claude-Aufgabe automatisch die nächste Woche (Mo–So) und trägt die Posts seit 29.11.2026 direkt in Metricool ein (Marke „iqknacker“, Instagram und TikTok), seit 04.12.2026 mit einem ersten Kommentar des Kanals, der zum Antworten einlädt, aber nie die Lösung verrät (optional pro Rätsel: Feld `kommentar`). Nur wenn Metricool nicht erreichbar ist, legt sie die `metricool_….csv` in den Drive-Ordner `IQKnacker Videos` zum Importieren. Dafür braucht sie keine lokalen Videos:

```bash
python generate.py --plan 7 --nur-drive
python generate.py --metricool-posts 2026-12-12 2026-12-18 --netzwerke instagram,tiktok   # Posts als JSON für Metricools API
```

- `--nur-drive` macht nahtlos nach dem letzten verplanten Tag weiter (frühestens morgen) und nimmt nur Rätsel, deren Video in `drive_links.json` steht (Dateiname → Google-Drive-Datei-ID).
- **Höchstens 14 Tage im Voraus** (`config.json` → `plan.max_tage_voraus`): Reicht der Plan schon so weit, plant `--plan` nichts („Nichts zu planen“) oder nur die Tage bis zur Grenze. So kommen Verbesserungen spätestens nach zwei Wochen in den Videos an – vorher waren es bis zu drei.
- Die vergebenen Termine landen in `geplant.json` – das Gedächtnis der Cloud-Planung. `raetsel.json` bleibt unberührt; lokal werden die Termine beim nächsten Aufruf automatisch übernommen.
- **Seit 09.12.2026 rendert die Sonntags-Aufgabe fehlende Videos selbst in der Cloud** (Rätsel aus `neue_raetsel.json` ohne Drive-Link, Erzählerin Laura mit `eleven_v4` – nur lokal in config.json gesetzt), verkleinert sie mit `fuer_drive.sh` auf höchstens 3,1 MB und lädt sie in den Drive-Ordner. Der Mac wird nicht mehr gebraucht.

### Neue Rätsel aus der Cloud (Trend-Themen)

Jeden Freitag schreibt eine Claude-Aufgabe die Rätsel für die nächste Planungswoche in `neue_raetsel.json` (IDs ab 1000, damit nichts mit lokal angelegten Rätseln kollidiert): Trend-Rätsel zu aktuellen Anlässen (Sport, Feiertage, Wissenschaft, Kino/Games …) mit eigenem Thema (Label, Farbe, Hashtags, Zeitraum = die Woche, in der sie laufen sollen) und einem „Wusstest du?“-Fakt in der Erklärung, dazu zeitlose Logik-Rätsel. Politik, Kriege, Katastrophen und echte Personen bleiben außen vor; die Lösung kommt immer aus Logik, nicht aus Wissen.

Am Mac danach nur:

```bash
git pull
python generate.py    # übernimmt neue Rätsel aus neue_raetsel.json, rendert sie, kopiert sie nach Drive
```

Für die Cloud gibt es dazu `--in-neue`: `python generate.py --neu-emoji 5 --in-neue` legt Emoji-Gleichungen direkt in `neue_raetsel.json` an.

`neue_raetsel.json` kann außerdem vorhandene Rätsel verbessern, ohne `raetsel.json` anzufassen (die gehört dem Mac):

- `"gestrichen": [72, 76]` – schwache oder doppelte Rätsel fliegen beim nächsten Lauf raus. Schon geplante oder gepostete bleiben.
- `"konzepte": {"54": "handschlag-paare"}` – die Denk-Idee älterer Rätsel für die Doppelt-Prüfung (neue Rätsel tragen `konzept` selbst).

### Google Drive

Mit **Google Drive für Desktop** landet jedes fertige Video automatisch zusätzlich im Drive-Ordner `IQKnacker Videos` (einstellbar in `config.json` → `ausgabe.drive_ordner`, Name in „Meine Ablage“ oder kompletter Pfad; leer lassen schaltet es ab). Von dort holt sich Metricool die Videos beim CSV-Import.

```bash
python generate.py --drive    # schon vorhandene Videos einmalig nach Drive kopieren
python generate.py --check    # zeigt, ob der Drive-Ordner gefunden wird
```

### Posting-Plan

```bash
python generate.py --plan 7                          # ab heute 7 Tage, 3 Videos pro Tag (12:30, 18:30, 21:00)
python generate.py --plan 2                          # Rest von heute + morgen
python generate.py --plan 7 --uhrzeiten 12:30,19:00  # eigene Uhrzeiten
python generate.py --plan 7 --start 2026-11-02       # ab einem bestimmten Tag
```

Verteilt alle fertigen, noch nicht geposteten Videos (in der Reihenfolge der Datei) auf Tage und Uhrzeiten. Der Plan beginnt heute; Uhrzeiten, die heute schon vorbei sind, werden übersprungen.

- `output/postingplan.txt` – Caption, YouTube-Titel und Kommentar pro Video
- `output/postingplan.xlsx` – dasselbe als Tabelle (Excel oder Numbers), mit Spalte „Eingeplant ✓“ zum Abhaken
- `raetsel.json` – merkt sich die Termine. Ein neuer Plan macht dort weiter, wo der letzte aufhört. Erzeugst du einen Plan für denselben Zeitraum noch einmal (z. B. mit anderen Uhrzeiten), werden die Termine ab dem Starttag neu vergeben – nichts geht doppelt raus.

- `output/metricool_TT.MM-TT.MM.csv` – **Import-Datei für Metricool**: Caption, Datum, Uhrzeit, Video-Link aus Google Drive, Instagram als Reel (auch im Feed), TikTok öffentlich mit Kommentaren/Duett/Stitch, YouTube als öffentlicher Short mit Titel, Kategorie und Tags (einstellbar unter `metricool` in `config.json`). Ab 50 Beiträgen wird sie aufgeteilt (`…_1.csv`, `…_2.csv`).

**Einplanen:** Metricool → Kalender → ⋮ → **CSV importieren** → die CSV aus `output` auswählen → Vorschau prüfen → importieren. Die Video-Links funktionieren nur, wenn die Videos schon in Google Drive liegen (siehe oben) und der Drive-Ordner per Link freigegeben ist („Jeder mit dem Link“). Die Datei-ID liest der Generator über Google Drive für Desktop aus; klappt das nicht, kann man sie in `drive_links.json` eintragen (`{"034_emoji.mp4": "<Datei-ID>"}`).

---

## Kommentare anheizen (freiwillig – nichts davon ist Pflicht)

Das Video fordert zweimal zum Kommentieren auf: **vor der Auflösung** („Jetzt kommentieren!“ – wer sich vorher festlegt, will danach wissen, ob er recht hatte) und **danach** („Hattest du's? ✅ oder ❌ – und bei welcher Sekunde?“). Ein ✅ ist der einfachste Kommentar überhaupt, und mit der Sekunde können die Leute angeben. Bei Fallen-Rätseln diskutieren sie außerdem, ob die Lösung stimmt („Warum 11 und nicht 16?“).

1. **Direkt nach dem Posten:** den Text aus `xxx_kommentar.txt` als eigenen Kommentar posten und **anpinnen**.
2. **Erste Stunde:** auf Kommentare antworten – jede Antwort von dir zählt als weiterer Kommentar:
   - auf ✅ mit Sekunde: „Krass schnell 🔥“ · „Respekt! 🧠“
   - auf ❌: „Nächstes Mal klappt's 💪“ · „Die war auch fies 😅“
   - auf Diskussionen über die Lösung: kurz den Rechenweg erklären – und die Diskussion laufen lassen
3. **Falls die Vergleichs-Variante ohne Auflösung läuft** (`--ohne-aufloesung`): nach 3–6 Stunden die früheste richtige Antwort anpinnen (im Posteingang unter „Kommentare“ nach Zeit sortiert) und mit der Lösung antworten. Betrifft nur noch #1132 (27.11.), #1134 (29.11.) und #1133 (1.12.) – deren Caption verspricht das Anpinnen noch. Neue Videos versprechen es nicht mehr.

> Das Skript warnt, wenn ein Kommentar länger als 150 Zeichen ist (TikTok-Limit, Emojis zählen doppelt).

---

## Neue Rätsel von Hand hinzufügen

Öffne `raetsel.json` und hänge einen Eintrag an (Komma zwischen den Einträgen nicht vergessen):

```json
{
  "id": 100,
  "kategorie": "iq",
  "frage": "Eine Uhr schlägt um 6 Uhr sechsmal – das dauert 5 Sekunden. Wie lange dauern 12 Schläge um 12 Uhr?",
  "loesung": "11 Sekunden",
  "erklaerung": "6 Schläge = 5 Pausen à 1 s. 12 Schläge = 11 Pausen = 11 Sekunden.",
  "schwierigkeit": "mittel",
  "status": "neu"
}
```

| Feld | Bedeutung |
|---|---|
| `id` | eindeutige Nummer, bestimmt den Dateinamen (`100_iq.mp4`) |
| `kategorie` | `iq`, `wissen`, `mathe`, `wort`, `emoji`, `finde`, `bild` – oder eine neue (siehe unten) |
| `frage` | Rätseltext. Wird automatisch umbrochen und in der Größe angepasst |
| `loesung` | kommt nur in die Kommentar-Datei, nie ins Video |
| `erklaerung` | kurze Begründung für den Kommentar |
| `schwierigkeit` | `leicht`, `mittel`, `schwer` – bestimmt die Zeit (5 / 7 / 10 s) und welcher Spruch oben erscheint |
| `status` | `neu` → `erstellt` → `gepostet` |
| `countdown` *(optional)* | eigene Zeit in Sekunden für genau dieses Rätsel, z. B. `6` |
| `tipp` *(optional)* | erscheint in der zweiten Hälfte des Countdowns als „💡 Tipp: …“ mit hellem Pling – nur für sehr harte Rätsel verwenden |
| `konzept` *(empfohlen)* | die Denk-Idee in Kurzform, z. B. `zaunpfahl`, `handschlag-paare`, `prozent-falle` – zwei Rätsel mit gleicher Idee gelten als doppelt, auch wenn sie anders verpackt sind |
| `thema` *(optional)* | z. B. `halloween`, `weihnachten`, `gaming` – siehe „Themen & Trends“ |
| `optionen` *(optional, derzeit nicht genutzt)* | 2–4 Antwortvorgaben A/B/C. Bewusst abgeschaltet, weil Vorgaben zum Raten verleiten – die Funktion bleibt für spätere Tests erhalten |
| `hook` *(optional)* | eigener Spruch oben statt dem zufälligen aus `config.json` |
| `bild` *(optional)* | Pfad zu einem Bild, z. B. `"assets/bilder/100.png"` – wird über dem Text angezeigt (für Bildrätsel) |

**Tipps für den Rätseltext:**

- `*Sternchen*` um Wörter setzen → erscheinen in der Akzentfarbe: `"Wie viele *Dreiecke* siehst du?"`
- `\n` erzwingt einen Zeilenumbruch: `"Welche Zahl kommt als Nächstes?\n2 – 6 – 12 – ?"`
- Damit eine Zahlenreihe nicht mitten drin umbricht, statt normaler Leerzeichen geschützte Leerzeichen verwenden (` `), wie in Rätsel 12. Zahl und Einheit („20 €“, „60 km/h“, „25 %“) hält der Generator automatisch zusammen, ebenso kurze Rechnungen („4 × 4 = 16“, „(a − b)“) – keine Zeile beginnt mit einem Rechenzeichen oder Gedankenstrich. In der Erklärung bleibt außerdem kein einzelnes Restwort in der letzten Zeile stehen, und Emoji-Gleichungen brechen nie mitten in der Gleichung um (die Schrift wird dann etwas kleiner).
- Emojis funktionieren überall (Rätsel, Sprüche, Optionen). Am besten einfache Emojis ohne Hautfarben oder Kombinationen.
- Kürzere Texte werden größer dargestellt. Ideal sind 1–3 kurze Sätze.

**Was ein gutes Rätsel ausmacht:** eine eindeutige Lösung, die man durch Nachdenken herausfinden kann (kein Wissen, kein Schätzen), möglichst mit einer Falle, in die man schnell tappt.

### Qualität: nur Rätsel, die wir selbst gern schauen

Jedes Rätsel muss mindestens eins davon haben – sonst fliegt es raus:

- **Aha-Moment:** Die schnelle Antwort ist falsch, die richtige überrascht (Schläger & Ball, Seerosen, Zug im Tunnel).
- **Kommentar-Streit:** Leute sind sich sicher und liegen trotzdem daneben (Durchschnittstempo, Prozent rauf und runter).
- **Mehrwert:** ein Trick, den man danach kann (99 × 99, durch ½ teilen) oder ein „Wusstest du?“-Fakt.

**Schnell statt schwer (TikTok-Auswertung Oktober/November):** Am besten laufen Rätsel, die man in 3 Sekunden versteht und in der Countdown-Zeit im Kopf schafft – Wort-Dreier und Kopfrechen-Tricks. Lieber ein leichtes Rätsel mit Aha als ein schweres, bei dem die Leute aufgeben und weiterwischen. Wort-Dreier sind das Hauptformat (mindestens eins pro Tag).

**Nicht mehr:** reines Ausrechnen ohne Falle („3 Hühner und 2 Hunde – wie viele Beine?“), Allgemeinwissen, Schulbuch-Fragen („Wie viele Kanten hat ein Würfel?“), Rätsel, die man nur mit Stift lösen kann.

**Foto-Karussells (TikTok/Instagram):** `python3 karussell.py --name wort_best_of --titel "5 Wort-Rätsel" 64 66 68 67 65` – Titelfolie, ein Rätsel pro Folie, Lösungen auf der letzten Folie („Wie viele hattest du?“). Für Rätsel, die schon als Video gelaufen sind. Geplante Karussells stehen in `karussells.json`.

**Nichts doppelt:** `python generate.py --doppelte` vergleicht alle Rätsel inklusive Archiv – gleiche Idee (`konzept`), fast gleicher Text, gleiches Lösungswort, gleiche Emoji-Kombination, gleiches Suchbild-Paar. Gemeldet wird nur, wo noch etwas zu ändern ist (mindestens ein Rätsel ist weder geplant noch gepostet). Die Auto-Rätsel (`--neu-emoji`, `--neu-finde`) nehmen von sich aus keine schon benutzten Kombinationen.

Danach `python generate.py --vorschau` ausführen und die PNGs in `output/` anschauen.

### Besondere Formate: Duell, Finde den Fehler, Level (seit 16.11.2026)

Drei Formate, bei denen die Zuschauer **Partei ergreifen** oder **mitspielen** – gedacht für Kommentare
(„Team Anna!“, „Level 4 geschafft“). Sie stehen wie alle Cloud-Rätsel in `neue_raetsel.json` und haben
zusätzlich das Feld `typ`. Label, Sprüche, Captions und Hashtags je Format stehen in `config.json` unter `typen`.

**Leicht halten.** Die ersten Versionen (Beweis „1 = 2“, fehlender Euro, 37 × 27, Ziegenproblem) waren dem Kanal
„zu schwer“ (Rückmeldung vom 16.11.2026) und sind gestrichen. Maßstab seitdem: Man versteht die Aufgabe in
3 Sekunden, und ein normaler Zuschauer löst sie ohne Stift – keine Algebra mit Buchstaben, keine Scheinbeweise,
keine Paradoxien, kein Malnehmen zweier zweistelliger Zahlen. Der Reiz kommt vom Mitmachen und Rechthaben,
nicht von der Schwierigkeit. Beispiele im richtigen Maß: #1097, #1098, #1105 bis #1110.

**Leicht heißt nicht banal (Rückmeldung vom 09.12.2026: „das dünnste, was du je gemacht hast – langweilig“).**
Ein Duell braucht eine echte **Falle**: Die schnelle Bauchantwort muss falsch sein, und die Auflösung soll einen
kleinen „Ach so!“-Moment oder ein Schmunzeln auslösen. Zu dünn – nie wieder: reine Zahlenvergleiche ohne Trick
(„0,5 oder 0,45?“), Bruch-Grundwissen („halbe Pizza oder 4 Achtel?“, „Drittel oder Viertel?“), Umrechnungen
(„1 h 30 min = 1,5 h?“). Im richtigen Maß: #1145 (Ziegel = 1 kg + halber Ziegel), #1146 (3 Tabletten alle
30 Minuten), #1147 (Überlebende begraben), #1168 (10 von 100 abziehen), #1166 (Stockwerke).
Test vor jedem Duell: „Würden sich in den Kommentaren Leute streiten?“ Wenn nein → verwerfen.

**Tempo (seit 09.12.2026, `tempo.json`).** Videos dauern 12–20 s (Level etwa 25–30 s). `tempo.json` überschreibt
Stimme und Zeiten aus `config.json` und wird committet: Stimme 1,1-fach, Stille gekappt, Countdown 3 s, Blasen
erscheinen erst, wenn die Figur spricht. Nach jedem Rendern einen Kontaktbogen ansehen
(`ffmpeg -i video.mp4 -vf "fps=1,scale=150:267,tile=10x3" -frames:v 1 bogen.png`): Länger als 3 Sekunden darf
sich nichts im Bild ändern, sonst nachbessern.

**`"typ": "duell"` – Wer hat recht?** Zwei gezeichnete Figuren (Anna und Ben, Aussehen unter `figuren` in
`config.json`) antworten unterschiedlich; bei der Auflösung jubelt, wer recht hat. Ideal für **Streit-Rätsel**,
bei denen zwei Antworten naheliegen (Punkt vor Strich, Klammern, „Ist die 0 eine gerade Zahl?“).

```json
{"id": 1097, "kategorie": "mathe", "typ": "duell", "frage": "*2 + 2 × 2* = ?",
 "links": {"name": "Anna", "sagt": "8"}, "rechts": {"name": "Ben", "sagt": "6"}, "recht": "rechts",
 "loesung": "6 – Ben hat recht", "erklaerung": "*Punkt vor Strich:* erst 2 × 2 = 4, dann 2 + 4 = 6.",
 "sprich": "Zwei plus zwei mal zwei. Anna sagt acht. Ben sagt sechs. Wer hat recht?",
 "sprich_loesung": "Ben hat recht! Punkt vor Strich.",
 "schwierigkeit": "leicht", "status": "neu", "konzept": "punkt-vor-strich-duell"}
```

`recht`: `links`, `rechts`, `beide` oder `keiner`. Die Antworten (`sagt`) kurz halten (eine Zahl, ein Wort).
Abwechseln, wer recht hat – sonst wählt jeder immer dieselbe Figur. Die Erklärung hat höchstens ~115 Zeichen.

**`"typ": "fehler"` – Finde den Fehler.** Nummerierte Zeilen (`zeilen`, 3–8 Stück, jede höchstens ~32 Zeichen),
genau eine ist falsch (`fehler_zeile`, ab 1 gezählt). Die Zeilen bauen sich nacheinander auf; bei der Auflösung
wird die falsche rot. `loesung` ist „Zeile 5“, die `erklaerung` sagt, was dort schiefgeht.

```json
{"id": 1107, "kategorie": "mathe", "typ": "fehler", "frage": "Eine Rechnung ist *falsch*. Welche?",
 "zeilen": ["7 + 8 = 15", "9 × 6 = 54", "32 − 15 = 17", "8 × 7 = 54", "45 + 15 = 60"],
 "fehler_zeile": 4, "loesung": "Zeile 4",
 "erklaerung": "8 × 7 = *56*, nicht 54. Die 54 gehört zu 9 × 6 in Zeile 2!",
 "sprich": "Eine dieser Rechnungen ist falsch. Findest du sie?",
 "sprich_loesung": "Zeile vier! Acht mal sieben ist sechsundfünfzig.",
 "schwierigkeit": "leicht", "status": "neu", "konzept": "fehler-einmaleins-1"}
```

Gut geeignet: einfache Rechnungen (eine stimmt nicht), Rechtschreibung (ein Wort ist falsch geschrieben, siehe
#1108 – Schreibweise im Duden prüfen, keine Wörter mit zwei erlaubten Formen), Kassenzettel, Reihenfolgen.

**`"typ": "level"` – Level 1 bis 5 in einem Video** (`level.py`). Fünf sehr kurze Rätsel, jedes schwerer, mit
Fortschrittsanzeige; die Farbe wandert von Grün nach Rot, der Lösungs-Ton wird von Level zu Level höher. Am Ende:
„Wie weit bist du gekommen? Schreib dein Level“. Denkzeit je Level: 3, 4, 5, 6, 7 Sekunden (`level.sekunden` in
`config.json`, pro Level mit `sekunden` änderbar; mit Stimme wird ein Level automatisch so lang wie nötig).

```json
{"id": 1109, "kategorie": "mathe", "typ": "level", "frage": "5 Level Kopfrechnen – wie weit kommst du?",
 "level": [{"frage": "*8 + 7*", "loesung": "15"}, {"frage": "*6 × 7*", "loesung": "42"},
           {"frage": "*100 − 37*", "loesung": "63"}, {"frage": "*14 × 5*", "loesung": "70"},
           {"frage": "*25 × 12*", "loesung": "300"}],
 "loesung": "15 · 42 · 63 · 70 · 300", "erklaerung": "Tricks: 14 × 5 ist die Hälfte von 140 · 25 × 12 = 100 × 3.",
 "schwierigkeit": "leicht", "status": "neu", "konzept": "level-kopfrechnen-1"}
```

Jede Level-Frage muss **ohne Text auskommen** (Rechnung, Zahlenreihe, ein Wort) und in der Denkzeit im Kopf lösbar
sein; Level 1 und 2 schafft jeder, Level 5 ist höchstens so schwer wie „25 × 12“ oder „1 – 4 – 9 – 16 – ?“ – die
meisten sollen bis Level 4 kommen und stolz ihr Level kommentieren. Kurze Fragen bleiben automatisch in einer
Zeile. `frage`, `loesung` und `erklaerung` des Eintrags braucht es
weiterhin (Titel, alle Lösungen für den Kommentar). Pro Level optional `sprich` / `sprich_loesung` für die Stimme –
bei Zahlenreihen z. B. „Welche Zahl kommt als Nächstes?“, danach nur noch „Level drei.“ (sonst liest sie jede Zahl vor).

Für alle drei: `sprich` und `sprich_loesung` angeben, wenn die Frage Rechenzeichen, Klammern oder Hochzahlen enthält –
die Stimme soll „Klammer auf“ und „hoch zwei“ sagen, nicht raten. Eigene Caption pro Rätsel: Feld `caption`. Eigene Hashtags pro Rätsel (statt der des Formats): Feld `hashtags`, z. B. bei einem Rechtschreib-Rätsel `["#rechtschreibung", "#deutsch"]`.

### Themen & Trends

Ein Rätsel kann ein `thema` bekommen, z. B. `"thema": "halloween"`. Dann trägt es die Plakette, Farbe, Sprüche und Hashtags des Themas (in `config.json` unter `themen`). Vorhanden: `halloween`, `herbst`, `weihnachten`, `silvester`, `gaming` – dazu Trend-Themen aus `neue_raetsel.json` (z. B. `trend_2026_11_gta6`). Welche Trends anstehen, steht in der gemeinsamen Trendliste `TRENDS.md` im Repo `dotchitv`.

- **Zeitraum:** Themen können einen `zeitraum` haben (z. B. `["10-01", "10-31"]`). Der Posting-Plan setzt solche Rätsel nur in diesem Zeitraum ein und verteilt sie gleichmäßig bis zu dessen Ende – bei 5 Halloween-Rätseln ab dem 24.10. also am 24., 26., 28., 29. und 31.10., bevorzugt abends. Was nicht mehr passt, bleibt bis zum nächsten Jahr liegen.
- **Neues Thema:** einfach einen Block unter `themen` ergänzen (`label`, optional `akzent`, `zeitraum`, `hashtags`, `captions`, `texte.hook`).
- **Faustregeln für Trend-Rätsel:** Das Thema ist nur die Verpackung, die Lösung muss sich logisch herleiten lassen. Keine echten Preise, Termine oder Zahlen aus den News ins Rätsel (die ändern sich und lösen Diskussionen über Fakten statt über die Lösung aus) – lieber „Eine Konsole kostet 500 € …“. Politik und echte Promis meiden.

### Archiv

`raetsel_archiv.json` enthält zurückgestellte Rätsel – die Wissensfragen und die sehr schweren bzw. sehr textlastigen Rätsel. Zum Wiederverwenden einen Eintrag einfach zurück in `raetsel.json` kopieren.

### Neue Kategorie anlegen

In `config.json` unter `kategorien` einen Block ergänzen:

```json
"geschichte": {
  "label": "GESCHICHTE",
  "akzent": "#EB5757",
  "hashtags": ["#geschichte", "#quiz", "#wissen", "#allgemeinwissen", "#history"],
  "captions": ["Weißt du's? 🤔", "Geschichts-Check! 🧠"],
  "texte": { "hook": ["Nur echte Geschichtsprofis wissen das 📜"] }
}
```

- `label` – Text der kleinen Plakette oben im Video
- `akzent` *(optional)* – eigene Akzentfarbe für diese Kategorie; ohne Angabe gilt das IQKnacker-Gelb
- `hashtags` – Pool, aus dem pro Video passend ausgewählt wird (zusätzlich zu `hashtags_allgemein`)
- `captions` – Caption-Sätze, pro Rätsel wird einer ausgewählt (immer derselbe für dieselbe ID). `{countdown}` wird durch die Countdown-Länge ersetzt.
- `texte` *(optional)* – überschreibt einzelne Sprüche nur für diese Kategorie (gleiche Schlüssel wie unter `texte`, siehe unten)
- `caption_aufruf` *(optional)* – eigene Aufforderung in der Caption, z. B. „Schreib Reihe & Spalte in die Kommentare 👇“
- `zeilenabstand`, `raetsel_max` *(optional)* – eigener Zeilenabstand bzw. maximale Schriftgröße (die Emoji-Gleichungen nutzen das)

---

## Sprüche ändern

Alle Sprüche stehen in `config.json` unter `texte`. Jeder Eintrag darf ein einzelner Text, eine **Liste** (pro Rätsel wird zufällig einer gewählt – immer derselbe für dieselbe ID) oder eine Liste **je Schwierigkeit** sein:

| Schlüssel | Wann er erscheint |
|---|---|
| `hook` | ab dem ersten Frame über dem Rätsel – je `leicht` / `mittel` / `schwer`, `standard` als Ersatz |
| `spruch_mitte` | 6 Sekunden vor Schluss bzw. frühestens 2,5 s nach Start (nur ohne `tipp`, bei sehr kurzen Countdowns entfällt er) |
| `spruch_kritisch` | in der Schlussphase (letzte 2–3 Sekunden), in Rot (nur ohne `tipp` und nur bei `countdown.ruhig: false`) |
| `spruch_pause` | beim ruhigen Countdown in den letzten Sekunden: „Zu knapp? Einfach pausieren ⏸“ (nur ohne `tipp`) |
| `tipp_prefix` | Text vor jedem Tipp, Standard „💡 *Tipp:* “ |
| `zeit_um` | große Einblendung, wenn die Zeit abgelaufen ist |
| `pause_1` – `pause_3` | Kommentar-Pause vor der Auflösung („*Jetzt* kommentieren!“ …) |
| `aufloesung_label` | Text der grünen Plakette („AUFLÖSUNG“) |
| `abschluss_1` – `abschluss_3` | Abschluss nach der Auflösung („Hattest du's?“ …) |
| `endkarte_1`, `endkarte_2` | Endkarte – nur bei Videos ohne Auflösung (`--ohne-aufloesung`) |

Platzhalter: `{countdown}` → Countdown-Sekunden, `{buchstaben}` → „A, B oder C“. `*Sternchen*` heben Wörter farbig hervor.

---

## Design ändern

Alles steht zentral in **`config.json`**:

| Bereich | Was du dort einstellst |
|---|---|
| `farben` | Hintergrund, Text, Akzent (`#F2C94C`), Warnfarbe für die Schlussphase (`warnung`), Label-Schrift, Ring-Hintergrund, Antwort-Kästen (`option_hintergrund`, `option_rand`) |
| `schriften` | Pfade zu den Schriftdateien (`.ttf`) |
| `groessen` | Schriftgrößen für Spruch (`banner`), Label, Rätsel (max/min), Antwort-Kästen, Suchrätsel-Frage, Countdown-Zahl und -Ring (`countdown_ring_klein` mit Antworten oder Gitter), „Zeit um“, Endkarte |
| `zeiten` | **Lesezeit** (`zeichen_pro_sekunde`, `min`, `max` – oder eine feste Zahl), **Denkzeit je Schwierigkeit** (`countdown`: leicht 8, mittel 12, schwer 15 s; `countdown_zuschlag`: Extra-Sekunden je Kategorie, z. B. Emoji +3), „Zeit um“, Abschluss, Endkarte, Übergänge, `loop` (Überblendung zum Anfang, `0` = aus). Einzelne Rätsel können `lesezeit` und `countdown` selbst festlegen. |
| `aufloesung` | `zeigen` (Lösung im Video an/aus), Länge der Kommentar-Pause, Lesetempo und Mindest-/Höchstdauer der Auflösung |
| `animation` | Start-Zoom, langsamer Zoom, Spruch-Wechsel, wann Tipp und Sprüche kommen, Puls der Countdown-Zahl, ab wann es rot wird (`kritisch_ab`), Leuchten (`glow_deckkraft`), roter Rand (`vignette_deckkraft`), Anzahl der Lichtpunkte im Hintergrund (`partikel`, `0` = aus) |
| `countdown.stil` | `"ring"` (Kreis mit Zahl), `"zahlen"`, `"balken"` oder `"beides"` (Zahl + Balken) |
| `countdown.ruhig` | `true` (Standard): entspannter Countdown ohne rote Schlussphase, ohne Wackeln und Tick-Druck – statt „Schnell!“ kommt am Ende ein Pausier-Hinweis (`texte.spruch_pause`, ab `animation.pause_hinweis_ab` Sekunden vor Schluss). `false` = alter, hektischer Countdown |
| `wasserzeichen` | Logo-Datei, Position (`oben_links`, `oben_rechts`, `unten_links`, `unten_rechts`), Höhe, Deckkraft |
| `safe_zone` | freie Ränder für die TikTok-Oberfläche (oben 150, unten 400, rechts 150 px) |
| `musik` | `modus`, Ordner, Lautstärke, Ein-/Ausblenden (siehe unten) |
| `soundeffekte` | Ticken, Tipp-Pling und Gong an/aus (`aktiv`), Lautstärke |
| `audio.lautheit_lufs` | Gesamtlautheit des Tons (Standard −14 LUFS, üblich für Social Media) |
| `hashtags_allgemein`, `hashtags_anzahl` | immer verwendete Hashtags, Anzahl insgesamt (3–5; Instagram erlaubt seit Dezember 2025 höchstens 5) |
| `caption_aufruf_aufloesung`, `caption_aufruf` | Aufforderung in der Caption – mit bzw. ohne Auflösung im Video |
| `kommentar_vorlage_aufloesung`, `kommentar_vorlage` | Text der Kommentar-Datei – mit bzw. ohne Auflösung im Video (`{loesung}`, `{erklaerung}`, …) |

**Andere Schrift:** `.ttf` von [Google Fonts](https://fonts.google.com) herunterladen (z. B. *Anton*), in `assets/fonts/` legen und in `config.json` unter `schriften.fett` eintragen.

**Tipp:** Nach jeder Design-Änderung `python generate.py --id 15 --vorschau` – das dauert nur eine Sekunde.

---

## Musik, Soundeffekte & Logo

- **Musik (`musik.modus`):**
  - `"auto"` *(Standard)*: Liegen MP3s (auch M4A/WAV/OGG) in `assets/music/`, wird pro Video zufällig einer gewählt, auf Videolänge geschnitten und ausgeblendet. **Ohne Dateien erzeugt das Skript die Musik selbst** – ruhig während der Lesezeit, ab dem Countdown mit Beat im Takt der Ticks, in der Schlussphase doppelt so schnell, Einschlag bei „Zeit um!“, Herzschlag bei „3 · 2 · 1“, ein heller Dur-Klang zur Auflösung und ein ruhiger Ausklang bis zum Loop. Jedes Rätsel bekommt eine eigene Tonart und Akkordfolge. Keine Lizenzfragen.
  - `"generiert"`: immer die selbst erzeugte Musik, auch wenn Dateien da sind
  - `"dateien"`: nur deine Tracks (ohne Dateien keine Musik)
  - `"aus"`: keine Musik
- **Soundeffekte:** Ticken pro Countdown-Sekunde (in der Schlussphase höher und doppelt), ein helles Pling beim Tipp, ein Gong bei „Zeit um!“, leises Ticken bei „3 · 2 · 1“ und ein heller Klang, wenn die Lösung erscheint – alles vom Skript erzeugt.
- **Sprecherstimme (ElevenLabs, seit 13.11.2026):** Die Stimme liest am Anfang die Frage vor (bei Wort-Dreiern: „Welches Wort passt hinter alle drei? Glüh. Rot. Weiß.“) und sagt bei der Auflösung die Lösung. Der Countdown startet erst, wenn die Frage gesprochen ist; die Musik wird unter der Stimme leiser. Einstellungen unter `stimme` in `config.json` (`aktiv`, `voice_id` – dieselbe Stimme wie bei Dotchi –, Modell, Lautstärke). Schlüssel wie bei Dotchi in `~/.elevenlabs`. Gesprochene Sätze landen in `.stimmen-cache/`, damit nichts doppelt bezahlt wird (~100 Zeichen pro Video). **Fehlt der Schlüssel oder antwortet ElevenLabs nicht, entsteht das Video ohne Stimme** – der Wochenlauf bricht nie ab. Eigener Text pro Rätsel: `"sprich": "…"` (Frage) bzw. `"sprich_loesung": "…"`. Sätze, die außer Zahlen nur Rechenwörter enthalten („15!“, „8 plus 7?“ – typisch für Level-Videos), schreibt der Generator automatisch in deutsche Zahlwörter um („Fünfzehn!“), sonst liest die mehrsprachige Stimme sie auf Englisch vor. Ohne Stimme rendern: `--ohne-stimme`. Videos mit Stimme bekommen in der Metricool-CSV automatisch das KI-Label für TikTok und YouTube (am Mac merkt sich `raetsel.json`, welches Video eine Stimme hat; in der Cloud gilt: alle Rätsel ab `stimme.ab_id`). In der Cloud (kein Schlüssel in der Datei nötig, der Zugang wird vom Netzwerk eingesetzt): `echo proxy-injected > ~/.elevenlabs`.
- **Mehr Interaktion (seit 20.11.2026):**
  - *Gesprochener Kommentar-Aufruf am Ende:* Nach der Auflösung sagt die Stimme z. B. „Hattest du das Wort? Schreib's in die Kommentare!“, bei Duellen „Team Anna oder Team Ben?“, bei Level-Videos „Welches Level hast du geschafft?“. Sätze je Format/Kategorie unter `stimme.abschluss` (`standard`, `wort`, `duell`, `fehler`, `level`); leer lassen schaltet es ab. Die Abschluss-Szene wird automatisch so lang wie der Satz.
  - *Anna und Ben mit eigenen Stimmen:* Steht unter `figuren.anna.stimme` und `figuren.ben.stimme` je eine ElevenLabs-Voice-ID, liest die Erzählerin nur die Frage, Anna und Ben sagen ihre Antworten selbst („Vier!“ – „Acht!“), und bei der Auflösung jubelt, wer recht hat (`stimme.jubel`). Leer = wie bisher alles mit der Erzählstimme. Eigene Aussprache einer Antwort: `"links": {"name": "Anna", "sagt": "75 min", "sprich": "Fünfundsiebzig Minuten!"}`. Nur die Frage für die Erzählerin: `sprich_frage` (sonst wird `sprich` vor „Anna sagt …“ abgeschnitten). `animation.duell_blasen_mit_stimme: true` lässt die Sprechblasen erst erscheinen, wenn die Figur spricht (Standard: sofort, damit das erste Bild schon alles zeigt).
  - *Ohne Auflösung im Video (seit 20.11.2026):* `"aufloesung": false` am Rätsel (oder `typen.<typ>.aufloesung` bzw. global `aufloesung.zeigen`) – das Video endet nach dem Countdown mit „Schreib deine Lösung in die Kommentare“, die Stimme fragt nach der Antwort (`stimme.abschluss_ohne_aufloesung`). Die Lösung kommt als angepinnter Kommentar (Text steht in der Kommentar-Datei unter „Kommentar zum Anpinnen“). Dafür ein kurzer, herausfordernder `sprich`-Satz statt die ganze Frage vorzulesen (z. B. „Fast alle sagen zehn. Schau genau hin!“) – dann sind die Videos ~17 Sekunden lang. Beispiele: #1132–#1134.
  - *Kürzere Denkzeit:* leicht 6 / mittel 9 / schwer 12 Sekunden, Emoji +2 (vorher 8 / 12 / 15, +3). Der ruhige Countdown ohne Stress-Phase bleibt; wer mehr Zeit braucht, pausiert. Zurückstellen in `zeiten.countdown`.
- **Wort-Aufbau:** Bei Wort-Dreiern steht die Frage ab dem ersten Frame, die drei Wörter springen in der ersten Sekunde nacheinander herein (`animation.reihen_aufbau`, `reihen_start`, `reihen_abstand`) – damit sich gleich am Anfang etwas bewegt.
- **Trend-Sound in der App:** Videos mit `--ohne-musik` erzeugen (Ticken bleibt) oder mit `--ohne-musik --ohne-effekte` ganz ohne Ton.
- **Logo:** `assets/logo/logo_symbol.png` (nur Symbol) und `assets/logo/logo_komplett.png` (mit Schriftzug), PNG mit transparentem Hintergrund. Wird klein als Wasserzeichen oben links eingeblendet. Solange keine Datei da ist, steht dort `@iqknacker` als Text. `assets/logo/profilbild.png` ist das Profilbild für den Account.

---

## Ordnerstruktur

```
IQKnacker/
├── generate.py        # Kommandozeile, Daten, Captions, Ton, FFmpeg
├── renderer.py        # Frames & Animationen (Pillow)
├── musik.py           # erzeugt die Hintergrundmusik passend zum Countdown
├── automatik.py       # baut Emoji-Gleichungen und Suchrätsel samt Lösung
├── config.json        # Design, Zeiten, Sprüche, Kategorien
├── raetsel.json       # deine Rätsel
├── raetsel_archiv.json # zurückgestellte Rätsel (Wissensfragen, sehr schwere)
├── requirements.txt
├── assets/
│   ├── fonts/         # Montserrat ExtraBold/Bold + Noto Color Emoji
│   ├── logo/          # dein Logo + Profilbild
│   └── music/         # optional: eigene Tracks
└── output/            # fertige Videos, Vorschaubilder, Texte
```

Schriften: Montserrat und Noto Color Emoji stehen unter der SIL Open Font License 1.1 (siehe `assets/fonts/LIZENZ.txt`).
