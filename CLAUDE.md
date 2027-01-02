# IQKnacker (@iqknacker)

Stand 02.01.2027. Diese Datei gilt vor allen anderen im Repo. Mit dem Inhaber auf Deutsch sprechen.

## Was gerade gilt

- **Quiz-Show mit acht Runden** und sichtbarem Punktestand. Die Zuschauer spielen gegen Anna und Ben: Ben fällt auf Denkfallen herein, Anna ist gut, aber nicht unfehlbar.
- Die erste Frage steht sofort im Bild. Ein Drittel leicht, ein Drittel mittel, der Rest schwer.
- Jede Folge hat ein Thema, das fast jeder kennt. Runden: Allgemeinwissen, Denkfallen, Wort-Rätsel, Fehlersuche. Höchstens eine Rechenaufgabe, nie am Anfang.
- Die letzte Frage bleibt offen und geht in die Kommentare.
- Länge: mindestens 65 Sekunden, Ziel 65 bis 90.
- Takt: ein Video pro Tag, 18:00 Uhr, TikTok und Instagram.
- **Nichts wird ohne Freigabe eingeplant oder veröffentlicht.**
- Fällt weg: Emoji-Rechnen, einzelne Mini-Rätsel, einzelne Anna-gegen-Ben-Fragen, Sätze wie „schafft fast keiner“.

## Inhalt

- Jede Lösung ist eindeutig und belegt. Rechnungen mit Python nachrechnen, Schreibweisen im Duden prüfen, keine Wörter mit zwei erlaubten Formen.
- Tabu: Politik, Kriege, Katastrophen, Kriminalität, Krankheiten, Religion als Streitthema, reale Personen als Gegenstand.
- Begleittext und erster Kommentar verraten die Lösung nicht.
- KI-Kennzeichnung auf TikTok und Instagram an.
- Keine Meilen-Themen hier, keine Rätsel bei Meilencontent.

## Team

Drei Agenten liegen in `.claude/agents/`. Reihenfolge für jede neue Folge:

1. `recherche` sucht Thema und Belege.
2. `skript` schreibt die Folge nur mit diesen Belegen.
3. `faktencheck` prüft unabhängig. Bei `NICHT BESTANDEN` geht das Skript mit den Punkten zurück an `skript` und danach noch einmal durch die Prüfung, höchstens zwei Runden. Danach den Inhaber fragen.

Ein bestandener Faktencheck ist keine Freigabe. Erst mit dem ausdrücklichen Ja des Inhabers zu genau diesem Video werden Stimmen aufgenommen, Credits ausgegeben oder Beiträge eingeplant.

## Dateien

- `IDEEN.md`: Ideen des Inhabers, zuerst lesen.
- `README.md`, `generate.py`, `raetsel.json`, `neue_raetsel.json`: altes Format mit einem Rätsel pro Video (15 bis 28 Sekunden, drei Videos am Tag). Für neue Folgen nicht verwenden. `raetsel.json` und `config.json` nicht von Hand committen.
- Die gemeinsame Trendliste liegt im Repo `dotchitv` in `TRENDS.md`.
