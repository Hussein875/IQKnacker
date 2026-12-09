#!/usr/bin/env python3
"""IQKnacker Video-Generator.

Beispiele:
    python generate.py                 # alle Rätsel mit Status "neu"
    python generate.py --id 5          # nur Rätsel 5 (egal welcher Status)
    python generate.py --id 3 7 9      # mehrere Rätsel
    python generate.py --alle          # alle Rätsel neu erzeugen
    python generate.py --vorschau      # nur Vorschaubilder (PNG), kein Video
    python generate.py --liste         # Rätsel mit Status anzeigen
    python generate.py --doppelte      # ähnliche Rätsel finden (gleiche Idee, Text, Lösungswort …)
    python generate.py --check         # Installation prüfen
    python generate.py --neu-emoji 5   # 5 neue Emoji-Gleichungen anlegen (Lösung rechnet das Skript)
    python generate.py --neu-finde 5   # 5 neue „Finde die 9“-Rätsel anlegen
    python generate.py --plan 7        # Posting-Plan für 7 Tage (3 Videos/Tag) in output/postingplan.txt
"""

import argparse
import array
import csv
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import datetime
import glob
import time
import wave

BASIS = os.path.dirname(os.path.abspath(__file__))
CONFIG_DATEI = os.path.join(BASIS, "config.json")
# Überschreibt einzelne Werte aus config.json (Tempo, Stimme) – wird committet, config.json nicht.
TEMPO_DATEI = os.path.join(BASIS, "tempo.json")
RAETSEL_DATEI = os.path.join(BASIS, "raetsel.json")
ARCHIV_DATEI = os.path.join(BASIS, "raetsel_archiv.json")
PFLICHTFELDER = ["id", "kategorie", "frage", "loesung", "erklaerung", "schwierigkeit", "status"]
GUELTIGE_STATUS = ["neu", "erstellt", "gepostet"]
MUSIK_ENDUNGEN = (".mp3", ".m4a", ".aac", ".wav", ".ogg")
STIMMEN_CACHE = os.path.join(BASIS, ".stimmen-cache")  # gesprochene Sätze, damit nichts doppelt bezahlt wird
KOMMENTAR_MAX = 150  # Zeichenlimit für TikTok-Kommentare


# ---------------------------------------------------------------- Umgebung prüfen

def pip_installieren():
    print("→ Installiere fehlende Python-Pakete aus requirements.txt ...")
    befehl = [sys.executable, "-m", "pip", "install", "-r", os.path.join(BASIS, "requirements.txt")]
    if subprocess.call(befehl) != 0:
        sys.exit("✗ Installation fehlgeschlagen. Bitte manuell ausführen:\n  " + " ".join(befehl))


def pakete_sicherstellen():
    try:
        import numpy  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        pip_installieren()


def ffmpeg_finden(installieren=True):
    pfad = shutil.which("ffmpeg")
    if pfad:
        return pfad
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    if installieren:
        pip_installieren()
        return ffmpeg_finden(installieren=False)
    sys.exit("✗ FFmpeg nicht gefunden. Installiere es z. B. mit\n"
             "  macOS:   brew install ffmpeg\n"
             "  Windows: winget install ffmpeg\n"
             "  Linux:   sudo apt install ffmpeg")


def check():
    print(f"Python:  {sys.version.split()[0]}", "✓" if sys.version_info >= (3, 8) else "✗ (mind. 3.8 nötig)")
    pakete_sicherstellen()
    import numpy
    import PIL
    print(f"Pillow:  {PIL.__version__} ✓")
    print(f"numpy:   {numpy.__version__} ✓")
    ffmpeg = ffmpeg_finden()
    version = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True).stdout.split("\n")[0]
    print(f"FFmpeg:  {version} ✓\n         ({ffmpeg})")
    cfg = lade_config()
    for name, pfad in cfg["schriften"].items():
        voll = os.path.join(BASIS, pfad)
        print(f"Schrift {name}: {pfad}", "✓" if os.path.exists(voll) else "✗ fehlt")
    musik = musik_dateien(cfg)
    modus = cfg["musik"].get("modus", "auto")
    if modus == "aus":
        info = "aus"
    elif musik and modus != "generiert":
        info = f"{len(musik)} Track(s) aus {cfg['musik']['ordner']}"
    elif modus in ("auto", "generiert"):
        info = "wird automatisch erzeugt (keine Dateien nötig)"
    else:
        info = f"keine Tracks in {cfg['musik']['ordner']} – Videos ohne Musik"
    print(f"Musik:   {info}")
    import stimme
    st = cfg.get("stimme", {})
    if not st.get("aktiv"):
        print("Stimme:  aus (config.json → stimme.aktiv)")
    elif stimme.verfuegbar(cfg):
        print(f"Stimme:  ✓ ElevenLabs-Schlüssel in {stimme.SCHLUESSEL_DATEI} (Voice-ID {st['voice_id']})")
    else:
        print(f"Stimme:  ✗ kein Schlüssel – Videos entstehen ohne Stimme. Einrichten: pbpaste > ~/.elevenlabs && chmod 600 ~/.elevenlabs")
    logo = os.path.join(BASIS, cfg["wasserzeichen"]["datei"])
    if cfg["ausgabe"].get("drive_ordner"):
        drive = drive_ordner(cfg)
        print(f"Drive:   {'✓ ' + drive if drive else '✗ Ordner „' + cfg['ausgabe']['drive_ordner'] + '“ nicht gefunden – Google Drive für Desktop installiert?'}")
    print(f"Logo:    {'✓ ' + cfg['wasserzeichen']['datei'] if os.path.exists(logo) else '– nicht gefunden, nutze Text-Wasserzeichen'}")


# ---------------------------------------------------------------- Google Drive

def drive_ordner(cfg):
    """Ordner in Google Drive für Desktop, in den fertige Videos kopiert werden – oder None.
    In config.json reicht der Ordnername ("IQKnacker Videos"); er wird in Mein Drive gesucht."""
    wert = cfg["ausgabe"].get("drive_ordner")
    if not wert:
        return None
    pfad = os.path.expanduser(wert)
    if os.path.isabs(pfad):
        return pfad if os.path.isdir(pfad) else None
    muster = [os.path.expanduser(f"~/Library/CloudStorage/GoogleDrive-*/*/{wert}"),  # macOS
              os.path.expanduser(f"~/Google Drive/{wert}"), os.path.expanduser(f"~/Google Drive/*/{wert}"),
              f"G:/*/{wert}"]  # Windows
    treffer = [t for m in muster for t in glob.glob(m) if os.path.isdir(t)]
    return treffer[0] if treffer else None


def nach_drive(video, ziel):
    """Kopiert ein Video in den Drive-Ordner, wenn es dort fehlt oder sich geändert hat."""
    kopie = os.path.join(ziel, os.path.basename(video))
    if os.path.exists(kopie) and os.path.getsize(kopie) == os.path.getsize(video) \
            and os.path.getmtime(kopie) >= os.path.getmtime(video):
        return False
    shutil.copy2(video, kopie)
    return True


# ---------------------------------------------------------------- Daten

def lade_json(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def _mischen(basis, oben):
    for k, v in oben.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(basis.get(k), dict):
            _mischen(basis[k], v)
        else:
            basis[k] = v
    return basis


def lade_config():
    """config.json, darüber tempo.json (falls vorhanden)."""
    cfg = lade_json(CONFIG_DATEI)
    if os.path.exists(TEMPO_DATEI):
        _mischen(cfg, lade_json(TEMPO_DATEI))
    import stimme
    stimme.TEMPO = float(cfg.get("stimme", {}).get("tempo", 1.0))
    return cfg


def speichere_raetsel(raetsel):
    tmp = RAETSEL_DATEI + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(raetsel, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, RAETSEL_DATEI)


GEPLANT_DATEI = os.path.join(BASIS, "geplant.json")
NEUE_DATEI = os.path.join(BASIS, "neue_raetsel.json")


def neue_raetsel_laden(raetsel, cfg):
    """neue_raetsel.json ({"themen": {…}, "raetsel": […]}) füllt die wöchentliche Cloud-Aufgabe mit Trend-Rätseln
    (IDs ab 1000). Themen kommen zur Config dazu, noch unbekannte Rätsel werden in raetsel.json übernommen."""
    if not os.path.exists(NEUE_DATEI):
        return 0
    daten = lade_json(NEUE_DATEI)
    cfg.setdefault("themen", {}).update(daten.get("themen", {}))
    bekannt = {r.get("id") for r in raetsel}
    neu = [dict(r) for r in daten.get("raetsel", []) if r.get("id") not in bekannt]
    raetsel.extend(neu)
    # „konzepte“: {"54": "handschlag-paare", …} – Denk-Idee älterer Rätsel für die Doppelt-Prüfung
    for r in raetsel:
        if not r.get("konzept") and str(r.get("id")) in daten.get("konzepte", {}):
            r["konzept"] = daten["konzepte"][str(r["id"])]
    # „gestrichen“: schwache oder doppelte Rätsel fliegen raus – aber nie schon geplante oder gepostete
    geplant = lade_json(GEPLANT_DATEI) if os.path.exists(GEPLANT_DATEI) else {}
    weg = {i for i in daten.get("gestrichen", [])
           if not any(r["id"] == i and (r.get("termin") or r.get("status") == "gepostet") for r in raetsel)
           and str(i) not in geplant}
    vorher = len(raetsel)
    raetsel[:] = [r for r in raetsel if r.get("id") not in weg]
    return len(neu) + vorher - len(raetsel)


def doppelte_finden(raetsel):
    """Sucht Rätsel, die sich zu sehr ähneln – gleiche Denk-Idee („konzept“), fast gleicher Text, gleiches
    Lösungswort, gleiche Emoji-Kombination oder gleiches Suchbild. Gemeldet wird nur, wo noch etwas zu ändern
    ist: Mindestens ein Rätsel der Gruppe ist weder geplant noch gepostet. Das Archiv zählt als „schon da“."""
    archiv = lade_json(ARCHIV_DATEI) if os.path.exists(ARCHIV_DATEI) else []
    alle = [(r, not r.get("termin") and r.get("status") != "gepostet") for r in raetsel] + [(r, False) for r in archiv]

    def woerter(r):
        return set(re.findall(r"\w+", str(r["frage"]).lower()))

    def emojis(r):
        return frozenset(z for z in r["frage"] if ord(z) > 0x2100 and z not in "–−×÷→…")

    gruppen = {}
    for r, offen in alle:
        schluessel = []
        if r.get("konzept"):
            schluessel.append(f"Idee „{r['konzept']}“")
        if r["kategorie"] == "wort":
            schluessel.append(f"Lösungswort „{str(r['loesung']).lower()}“")
        if r.get("typ") == "finde":
            schluessel.append(f"Suchbild {r.get('ziel')} zwischen {r.get('zeichen')}")
        elif r["kategorie"] == "emoji":
            schluessel.append(f"Emojis {''.join(sorted(emojis(r)))}")
        for s in schluessel:
            gruppen.setdefault(s, []).append((r["id"], offen))
    treffer = [(grund, [i for i, _ in liste]) for grund, liste in gruppen.items()
               if len(liste) > 1 and any(offen for _, offen in liste)]
    for a in range(len(alle)):
        for b in range(a + 1, len(alle)):
            (ra, oa), (rb, ob) = alle[a], alle[b]
            wa, wb = woerter(ra), woerter(rb)
            if "level" in (ra.get("typ"), rb.get("typ")):
                # Level-Videos haben ähnliche Titel – doppelt sind sie, wenn sie dieselben Fragen stellen
                fa, fb = ({str(e["frage"]) for e in x.get("level", [])} for x in (ra, rb))
                if (oa or ob) and len(fa & fb) >= 2:
                    treffer.append(("gleiche Level-Fragen", [ra["id"], rb["id"]]))
                continue
            if (oa or ob) and wa and len(wa & wb) / len(wa | wb) > 0.75 \
                    and ra["kategorie"] != "emoji" and ra.get("typ") != "finde":
                treffer.append(("fast gleicher Text", [ra["id"], rb["id"]]))
    return treffer


def geplante_termine_laden(raetsel):
    """geplant.json ({"81": "2026-10-24 21:00", …}) ist das Gedächtnis der wöchentlichen Cloud-Planung,
    die raetsel.json nicht anfasst. Termine von dort übernehmen, wo raetsel.json selbst keinen hat."""
    if not os.path.exists(GEPLANT_DATEI):
        return
    termine = lade_json(GEPLANT_DATEI)
    for r in raetsel:
        if str(r["id"]) in termine and not r.get("termin") and r["status"] != "gepostet":
            r["termin"] = termine[str(r["id"])]


def geplante_termine_speichern(raetsel):
    termine = {str(r["id"]): r["termin"] for r in raetsel if r.get("termin")}
    with open(GEPLANT_DATEI, "w", encoding="utf-8") as f:
        json.dump(termine, f, ensure_ascii=False, indent=2)
        f.write("\n")


def termine_abhaken(raetsel, jetzt=None):
    """Rätsel, deren geplanter Termin („termin“ aus --plan) vorbei ist, gelten als gepostet."""
    jetzt = jetzt or datetime.datetime.now()
    erledigt = [r for r in raetsel if r.get("termin") and r["status"] != "gepostet"
                and datetime.datetime.strptime(r["termin"], "%Y-%m-%d %H:%M") <= jetzt]
    for r in erledigt:
        r["status"] = "gepostet"
    return erledigt


def pruefe_raetsel(raetsel, cfg):
    """Bricht bei Fehlern ab; gibt True zurück, wenn etwas repariert wurde (dann speichern)."""
    fehler, ids, repariert = [], set(), False
    for i, r in enumerate(raetsel):
        fehlend = [f for f in PFLICHTFELDER if f not in r]
        if fehlend:
            fehler.append(f"Eintrag {i + 1}: Felder fehlen: {', '.join(fehlend)}")
            continue
        if r["id"] in ids:
            fehler.append(f"Rätsel-ID {r['id']} kommt doppelt vor")
        ids.add(r["id"])
        if r["status"] not in GUELTIGE_STATUS:
            fehler.append(f"Rätsel {r['id']}: unbekannter Status „{r['status']}“ (erlaubt: {', '.join(GUELTIGE_STATUS)})")
        if "termin" in r:
            try:
                datetime.datetime.strptime(r["termin"], "%Y-%m-%d %H:%M")
            except (TypeError, ValueError):
                # kaputter Termin ist kein Beinbruch – weg damit, der nächste --plan vergibt ihn neu
                print(f"⚠ Rätsel {r['id']}: Termin „{r['termin']}“ ist ungültig und wird entfernt.")
                del r["termin"]
                repariert = True
        if r.get("thema") and r["thema"] not in cfg.get("themen", {}):
            print(f"⚠ Rätsel {r['id']}: Thema „{r['thema']}“ ist nicht in config.json.")
        if r["kategorie"] not in cfg["kategorien"]:
            print(f"⚠ Rätsel {r['id']}: Kategorie „{r['kategorie']}“ ist nicht in config.json – nutze Standard-Design.")
        optionen = r.get("optionen")
        if optionen is not None:
            if not isinstance(optionen, list) or not 2 <= len(optionen) <= 4:
                fehler.append(f"Rätsel {r['id']}: „optionen“ braucht eine Liste mit 2 bis 4 Antworten")
            elif str(r["loesung"]) not in [str(o) for o in optionen]:
                print(f"⚠ Rätsel {r['id']}: Die Lösung „{r['loesung']}“ steht nicht wörtlich unter den Optionen.")
        if r.get("typ") == "duell":
            for seite in ("links", "rechts"):
                if not isinstance(r.get(seite), dict) or not r[seite].get("name") or "sagt" not in r[seite]:
                    fehler.append(f"Rätsel {r['id']}: Für „duell“ braucht „{seite}“ einen Namen („name“) und eine Antwort („sagt“)")
            if r.get("recht") not in ("links", "rechts", "beide", "keiner"):
                fehler.append(f"Rätsel {r['id']}: „recht“ muss links, rechts, beide oder keiner sein")
        if r.get("typ") == "fehler":
            zeilen = r.get("zeilen")
            if not isinstance(zeilen, list) or not 3 <= len(zeilen) <= 8:
                fehler.append(f"Rätsel {r['id']}: Für „fehler“ braucht „zeilen“ 3 bis 8 Zeilen")
            elif not isinstance(r.get("fehler_zeile"), int) or not 1 <= r["fehler_zeile"] <= len(zeilen):
                fehler.append(f"Rätsel {r['id']}: „fehler_zeile“ muss die Nummer der falschen Zeile sein (1 bis {len(zeilen)})")
        if r.get("typ") == "level":
            level = r.get("level")
            if not isinstance(level, list) or not 3 <= len(level) <= 6 or not all(
                    isinstance(e, dict) and e.get("frage") and "loesung" in e for e in level):
                fehler.append(f"Rätsel {r['id']}: Für „level“ braucht „level“ 3 bis 6 Einträge mit „frage“ und „loesung“")
        if r.get("typ") == "finde":
            fehlend = [f for f in ("zeichen", "ziel", "spalten", "zeilen", "position") if f not in r]
            if fehlend:
                fehler.append(f"Rätsel {r['id']}: Für „finde“ fehlen: {', '.join(fehlend)}")
            elif not (1 <= r["position"][0] <= r["zeilen"] and 1 <= r["position"][1] <= r["spalten"]):
                fehler.append(f"Rätsel {r['id']}: „position“ liegt außerhalb des Gitters")
    if fehler:
        sys.exit("✗ Fehler in raetsel.json:\n  " + "\n  ".join(fehler))
    return repariert


def dateiname(r):
    return f"{int(r['id']):03d}_{r['kategorie']}"


# ---------------------------------------------------------------- Texte (Caption, Kommentar)

def suchsatz(r):
    """Erste Caption-Zeile: das Rätsel selbst in Wörtern, nach denen man sucht („Welches Wort passt vor REIFEN,
    EINBRUCH und JACKE?“). Vorher kamen Pool-Sätze ohne Inhalt („Drei Begriffe, ein Wort“ 11-mal); die Suche
    fand die Videos so nur über Hashtags. Leer bei Emoji-Rätseln – ihre Gleichungen taugen nicht als Text."""
    if r.get("kategorie") == "emoji":
        return ""
    zeilen = [re.sub(r"\s+", " ", z.replace("*", "")).strip() for z in str(r.get("frage", "")).split("\n")]
    zeilen = [z for z in zeilen if z]
    if not zeilen:
        return ""
    luecken = [z.replace("_", "").strip(" -") for z in zeilen[1:] if "___" in z]
    if luecken and len(luecken) == len(zeilen) - 1:      # Wort-Dreier: Kopfzeile + Wörter mit Lücke
        kopf = re.sub(r"\s*alle(n)? drei\s*", " ", zeilen[0]).rstrip(" ?:")
        woerter = luecken[0] if len(luecken) == 1 else ", ".join(luecken[:-1]) + " und " + luecken[-1]
        return f"{kopf} {woerter}?"
    satz = zeilen[0]
    for z in zeilen[1:]:  # „3 + 3 = 18“ / „4 + 4 = 32“ → durch Komma getrennt, Sätze mit Leerzeichen
        satz += (" " if satz[-1] in ".?!:" or z[:1].islower() else ", ") + z
    return satz if len(satz) <= 150 else satz[:147].rsplit(" ", 1)[0] + " …"


def caption_text(r, cfg):
    from renderer import einstellungen
    kat = einstellungen(cfg, r)
    zufall = random.Random(f"{r['id']}-{r['kategorie']}")  # gleiche ID → gleiche Caption
    captions = kat.get("captions") or ["Kannst du das lösen? 🧠"]
    from renderer import countdown_fuer
    auswahl = zufall.choice(captions)  # immer ziehen: so bleiben die Hashtags eines Rätsels gleich
    satz = suchsatz(r)
    if satz and not r.get("caption"):  # Emoji vom Pool-Satz behalten, Text durch das Rätsel ersetzen
        zeichen = auswahl.split()[-1] if auswahl.split() and not auswahl.split()[-1][0].isalnum() else ""
        auswahl = f"{satz} {zeichen}".strip()
    caption = namen_einsetzen((r.get("caption") or auswahl).replace("{countdown}", str(round(countdown_fuer(cfg, r)))), r)

    allgemein = list(cfg.get("hashtags_allgemein", []))
    anzahl = max(3, min(5, cfg.get("hashtags_anzahl", 5)))  # Instagram erlaubt seit 12/2025 höchstens 5
    thema = [h for h in kat.get("thema_hashtags", []) if h not in allgemein][:3]  # Themen-Hashtags immer dabei
    eigene = [h for h in (r.get("hashtags") or kat.get("hashtags", [])) if h not in allgemein and h not in thema]
    zusatz = thema + zufall.sample(eigene, min(len(eigene), max(0, anzahl - len(allgemein) - len(thema))))
    hashtags = (allgemein[:1] + zusatz + allgemein[1:])[:anzahl]

    aufruf = kat.get("caption_aufruf") or cfg.get("caption_aufruf", "Schreib deine Antwort in die Kommentare 👇")
    from renderer import zeigt_aufloesung
    if zeigt_aufloesung(cfg, r):
        aufruf = kat.get("caption_aufruf_aufloesung") or cfg.get("caption_aufruf_aufloesung") or aufruf
    elif r.get("optionen"):
        from renderer import buchstaben_text
        aufruf = kat.get("caption_aufruf_optionen") or cfg.get("caption_aufruf_optionen") or aufruf
        aufruf = aufruf.replace("{buchstaben}", buchstaben_text(len(r["optionen"])))
    return f"{caption}\n{namen_einsetzen(aufruf, r)}\n\n{' '.join(hashtags)}\n"


def namen_einsetzen(text, r):
    """Ersetzt {links} und {rechts} durch die Namen der Duell-Figuren (z. B. „Team {links} oder Team {rechts}?“)."""
    for seite in ("links", "rechts"):
        if isinstance(r.get(seite), dict):
            text = text.replace("{" + seite + "}", str(r[seite].get("name", "")))
    return text


def kommentar_text(r, cfg):
    from renderer import einstellungen
    kat = einstellungen(cfg, r)
    werte = dict(r)
    for seite in ("links", "rechts"):
        if isinstance(r.get(seite), dict):
            werte[seite] = r[seite].get("name", "")
    optionen = [str(o) for o in r.get("optionen") or []]
    if str(r["loesung"]) in optionen:  # bei A/B/C den Buchstaben mit angeben
        werte["loesung"] = f"{'ABCD'[optionen.index(str(r['loesung']))]} – {r['loesung']}"
    vorlage = kat.get("kommentar_vorlage") or cfg["kommentar_vorlage"]
    from renderer import zeigt_aufloesung
    if zeigt_aufloesung(cfg, r):  # Lösung steht schon im Video → Kommentar fragt nach ✅/❌
        vorlage = kat.get("kommentar_vorlage_aufloesung") or cfg.get("kommentar_vorlage_aufloesung") or vorlage
    return vorlage.format(**werte).strip() + "\n"


# ---------------------------------------------------------------- Musik & Rendering

def musik_dateien(cfg):
    ordner = os.path.join(BASIS, cfg["musik"]["ordner"])
    if not os.path.isdir(ordner):
        return []
    return sorted(os.path.join(ordner, f) for f in os.listdir(ordner)
                  if f.lower().endswith(MUSIK_ENDUNGEN) and not f.startswith("."))


def soundeffekte_schreiben(renderer, ziel, rate=44100):
    """Erzeugt Countdown-Ticks und einen Gong bei „Zeit um!“ als WAV – ganz ohne Sound-Dateien."""
    puffer = array.array("f", bytes(4 * round(renderer.dauer * rate)))

    def ton(start, dauer, frequenzen, lautstaerke, abklingen):
        s0 = round(start * rate)
        for i in range(round(dauer * rate)):
            if s0 + i >= len(puffer):
                break
            t = i / rate
            huelle = math.exp(-t * abklingen) * min(1.0, t * 2000)  # kurzes Einschwingen gegen Knacken
            puffer[s0 + i] += lautstaerke * huelle * sum(math.sin(2 * math.pi * f * t) * g for f, g in frequenzen)

    for zeit, kritisch in renderer.ticks():
        if kritisch:  # höher, lauter und doppelt („Tick-Tack“) in den letzten Sekunden
            ton(zeit, 0.08, [(1760, 1.0), (3520, 0.3)], 0.45, 55)
            ton(zeit + 0.5, 0.05, [(1320, 1.0)], 0.2, 70)
        else:
            ton(zeit, 0.06, [(1200, 1.0), (2400, 0.25)], 0.28, 70)
    for zeit in renderer.pause_ticks():  # leises Ticken bei „Auflösung in 3 · 2 · 1“
        ton(zeit, 0.06, [(990, 1.0)], 0.2, 60)
    if renderer.aufloesung_zeitpunkt() is not None:  # heller Dur-Klang, wenn die Lösung erscheint
        ton(renderer.aufloesung_zeitpunkt(), 1.2, [(1046.5, 1.0), (1318.5, 0.7), (1568, 0.5)], 0.25, 4)
    if renderer.tipp_zeitpunkt() is not None:  # helles „Pling“, wenn der Tipp erscheint
        ton(renderer.tipp_zeitpunkt(), 0.6, [(1568, 1.0), (2349, 0.45)], 0.22, 8)
    if renderer.t_zeit_um > 0:
        ton(renderer.zeit_um_zeitpunkt(), 1.4, [(523.25, 1.0), (784, 0.6), (1046.5, 0.35)], 0.35, 3.2)
    for zeit, dauer, frequenzen, lautstaerke, abklingen in getattr(renderer, "extra_toene", lambda: [])():
        ton(zeit, dauer, frequenzen, lautstaerke, abklingen)  # z. B. der aufsteigende Klang pro gelöstem Level

    daten = array.array("h", (max(-32767, min(32767, round(x * 32767))) for x in puffer))
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(daten.tobytes())


def musik_waehlen(cfg, ohne_musik):
    """Rückgabe (Pfad, generiert?): eigene Tracks haben Vorrang, sonst erzeugt das Skript die Musik selbst."""
    modus = cfg["musik"].get("modus", "auto")
    if ohne_musik or modus == "aus":
        return None, False
    dateien = musik_dateien(cfg) if modus in ("auto", "dateien") else []
    if dateien:
        return random.choice(dateien), False
    return (None, True) if modus in ("auto", "generiert") else (None, False)


def musik_absenken(cfg, fenster):
    """Lautstärke-Ausdruck für ffmpeg: Musik während der Stimme leiser (weich ein- und ausgeblendet)."""
    if not fenster:
        return ""
    tief = cfg.get("stimme", {}).get("musik_unter_stimme", 0.35)
    rampe = 0.15
    # pro Fenster ein Faktor 0..1 (1 = Stimme läuft), weich über `rampe` Sekunden; in '…' brauchen Kommas kein Escape
    teile = [f"clip(min((t-{a - rampe:.3f})/{rampe},({b + rampe:.3f}-t)/{rampe}),0,1)" for a, b in fenster]
    return f",volume='1-{1 - tief:.3f}*min(1,{'+'.join(teile)})':eval=frame"


def ffmpeg_befehl(ffmpeg, renderer, ziel, cfg, musik, effekte, musik_generiert=False, sprache=None, fenster=()):
    v = cfg["video"]
    dauer = renderer.dauer
    absenken = musik_absenken(cfg, fenster)
    befehl = [ffmpeg, "-y", "-loglevel", "error",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{renderer.breite}x{renderer.hoehe}",
              "-r", str(renderer.fps), "-i", "-"]
    filter_teile, spuren, eingang = [], [], 1
    if musik and musik_generiert:
        # Erzeugte Musik hat genau Videolänge und blendet selbst passend zum Loop aus
        befehl += ["-i", musik]
        filter_teile.append(f"[{eingang}:a]volume={cfg['musik']['lautstaerke']}{absenken}[musik]")
        spuren.append("[musik]")
        eingang += 1
    elif musik:
        m = cfg["musik"]
        aus = min(m["ausblenden"], dauer)
        befehl += ["-stream_loop", "-1", "-i", musik]
        filter_teile.append(f"[{eingang}:a]atrim=0:{dauer:.3f},asetpts=N/SR/TB,"
                            f"afade=t=in:st=0:d={m['einblenden']},"
                            f"afade=t=out:st={dauer - aus:.3f}:d={aus},"
                            f"volume={m['lautstaerke']}{absenken}[musik]")
        spuren.append("[musik]")
        eingang += 1
    if effekte:
        befehl += ["-i", effekte]
        filter_teile.append(f"[{eingang}:a]volume={cfg['soundeffekte']['lautstaerke']},"
                            f"aformat=channel_layouts=stereo,apad[sfx]")
        spuren.append("[sfx]")
        eingang += 1
    if sprache:
        befehl += ["-i", sprache]
        filter_teile.append(f"[{eingang}:a]volume={cfg['stimme'].get('lautstaerke', 1.0)},"
                            f"aformat=channel_layouts=stereo,apad[stimme]")
        spuren.append("[stimme]")
        eingang += 1
    if spuren:
        if len(spuren) >= 2:
            # Die erste Spur bestimmt die Länge; Musik/Effekte/Stimme sind ohnehin genau so lang wie das Video
            filter_teile.append(f"{''.join(spuren)}amix=inputs={len(spuren)}:duration=first:normalize=0[a]")
        else:
            filter_teile.append(f"{spuren[0]}anull[a]")
        ausgang = "[a]"
        lufs = cfg.get("audio", {}).get("lautheit_lufs")
        if lufs is not None:  # auf übliche Social-Media-Lautheit bringen
            filter_teile.append(f"[a]loudnorm=I={lufs}:TP=-1.5:LRA=11[laut]")
            ausgang = "[laut]"
        befehl += ["-filter_complex", ";".join(filter_teile), "-map", "0:v", "-map", ausgang]
    else:
        # Stille Tonspur, damit sich das Video überall problemlos weiterbearbeiten lässt
        befehl += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v", "-map", "1:a"]
    befehl += ["-t", f"{dauer:.3f}",
               "-c:v", "libx264", "-preset", v["preset"], "-crf", str(v["qualitaet_crf"]),
               "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(renderer.fps),
               "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
               "-movflags", "+faststart", ziel]
    return befehl


def stimme_vorbereiten(r, cfg, ffmpeg):
    """Frage und Lösung sprechen lassen. Rückgabe (Rätsel mit angepassten Zeiten, [(Rolle, Samples)]).
    Ohne Schlüssel oder bei Fehlern: unverändertes Rätsel und leere Liste – das Video entsteht ohne Stimme."""
    import stimme
    if not stimme.verfuegbar(cfg):
        return r, []
    if r.get("typ") == "level":  # jede Frage und jede Lösung einzeln; die Level werden so lang wie nötig
        teile, zeiten = [], []
        for i, eintrag in enumerate(r["level"]):
            paar = []
            for satz in (stimme.level_frage_text(eintrag), stimme.level_loesung_text(eintrag)):
                mp3 = stimme.sprich(satz, cfg, STIMMEN_CACHE)
                samples = stimme.als_samples(ffmpeg, mp3) if mp3 else None
                if samples is None:
                    return r, []
                paar.append(_stille_kappen(samples, cfg["stimme"].get("stille_kappen", 0)))
            teile += [(("frage", i), paar[0]), (("loesung", i), paar[1])]
            zeiten.append((math.ceil(stimme.dauer(paar[0]) + cfg["stimme"].get("level_denkzeit", 1.3)),
                           math.ceil((stimme.dauer(paar[1]) + 0.45) * 2) / 2))
        r = dict(r)
        r["_level_zeiten"] = zeiten
        satz = stimme.abschluss_text(r, cfg, random.Random(f"stimme-{r['id']}"))
        mp3 = stimme.sprich(satz, cfg, STIMMEN_CACHE) if satz else None
        samples = stimme.als_samples(ffmpeg, mp3) if mp3 else None
        if samples is not None:  # „Welches Level hast du geschafft?“ – gesprochen am Ende
            teile.append(("abschluss", samples))
            r["_abschluss_min"] = stimme.dauer(samples) + cfg["stimme"].get("nach_abschluss", 0.4)
        return r, teile
    st = cfg["stimme"]
    zufall = random.Random(f"stimme-{r['id']}")
    luecke = st.get("luecke_sprecher", 0.25)

    def kette(saetze):
        """[(voice_id, Satz)] → (Samples hintereinander mit kurzen Pausen, Startzeit jedes Satzes) oder None."""
        gesamt, starts = array.array("h"), []
        for i, (stimm_id, satz) in enumerate(saetze):
            mp3 = stimme.sprich(satz, cfg, STIMMEN_CACHE, stimm_id) if satz else None
            samples = stimme.als_samples(ffmpeg, mp3) if mp3 else None
            if samples is None:
                return None
            samples = _stille_kappen(samples, st.get("stille_kappen", 0))
            if i:
                gesamt.extend(array.array("h", [0]) * round(luecke * stimme.SR))
            starts.append(len(gesamt) / stimme.SR)
            gesamt.extend(samples)
        return gesamt, starts

    original, r = r, dict(r)
    from renderer import zeigt_aufloesung
    mit_aufloesung = zeigt_aufloesung(cfg, r)
    if stimme.duell_mit_figuren(r, cfg):  # Anna und Ben sprechen ihre Antworten selbst
        frage = kette(stimme.duell_frage_teile(r, cfg))
        loesung = kette(stimme.duell_jubel(r, cfg, zufall) + [(None, stimme.loesung_text(r, cfg))]) \
            if mit_aufloesung else None
        if frage:  # Sprechblasen erscheinen genau dann, wenn die Figur spricht
            beginn = st.get("start_frage", 0.1)
            r["_blasen_zeiten"] = [beginn + frage[1][1], beginn + frage[1][2]]
    else:
        frage = kette([(None, stimme.frage_text(r, cfg))])
        loesung = kette([(None, stimme.loesung_text(r, cfg))]) if mit_aufloesung else None
    if not frage or (mit_aufloesung and not loesung):
        return original, []  # lieber ganz ohne Stimme als nur halb
    teile = [("frage", frage[0])]
    r["lesezeit"] = max(1.5, stimme.dauer(frage[0]) + st.get("nach_frage", 0.3))
    if mit_aufloesung:
        teile.append(("loesung", loesung[0]))
        r["_aufloesung_min"] = stimme.dauer(loesung[0]) + st.get("nach_loesung", 1.6)
    # gesprochener Kommentar-Aufruf am Ende (nach der Auflösung bzw. auf der Endkarte)
    satz = stimme.abschluss_text(r, cfg, zufall, mit_aufloesung)
    ende = kette([(None, satz)]) if satz else None
    if ende:
        teile.append(("abschluss", ende[0]))
        r["_abschluss_min"] = stimme.dauer(ende[0]) + st.get("nach_abschluss", 0.4)
    return r, teile


def _stille_kappen(samples, rest):
    """Stille am Anfang und Ende eines gesprochenen Satzes bis auf `rest` Sekunden kürzen (0 = aus)."""
    if not rest:
        return samples
    import stimme
    schwelle, n = 600, len(samples)
    a = next((i for i in range(n) if abs(samples[i]) > schwelle), 0)
    b = next((i for i in range(n - 1, -1, -1) if abs(samples[i]) > schwelle), n - 1)
    pad = round(rest * stimme.SR)
    return samples[max(0, a - pad):min(n, b + 1 + pad)]


def stimme_schreiben(renderer, teile, cfg, ziel, rate=44100):
    """Legt die gesprochenen Sätze an ihre Stellen im Video. Rückgabe: Zeitfenster, in denen gesprochen wird."""
    import stimme
    puffer = array.array("h", bytes(2 * round(renderer.dauer * rate)))
    fenster = []
    for rolle, samples in teile:
        start = renderer.stimme_start(rolle)
        s0 = round(start * rate)
        stueck = samples[: max(0, len(puffer) - s0)]
        puffer[s0:s0 + len(stueck)] = stueck
        fenster.append((start, start + stimme.dauer(samples)))
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(puffer.tobytes())
    return fenster


def erzeuge(r, cfg, ffmpeg, nur_vorschau=False, ohne_musik=False, ohne_effekte=False, ohne_stimme=False):
    from renderer import RaetselRenderer

    ausgabe = os.path.join(BASIS, cfg["ausgabe"]["ordner"])
    os.makedirs(ausgabe, exist_ok=True)
    name = dateiname(r)
    teile = []
    if not nur_vorschau and not ohne_stimme:
        try:
            r, teile = stimme_vorbereiten(r, cfg, ffmpeg)
        except Exception as fehler:  # die Stimme ist ein Extra – sie darf nie ein Video verhindern
            print(f"  ⚠ Keine Stimme ({fehler}) – Video ohne Stimme")
            teile = []
    if r.get("typ") == "level":
        from level import LevelRenderer
        renderer = LevelRenderer(cfg, r, BASIS)
    else:
        renderer = RaetselRenderer(cfg, r, BASIS)

    vorschau = os.path.join(ausgabe, f"{name}.png")
    renderer.frame(renderer.vorschau_zeitpunkt()).save(vorschau)
    if renderer.mit_aufloesung:
        renderer.frame(renderer.aufloesung_vorschau_zeitpunkt()).save(os.path.join(ausgabe, f"{name}_aufloesung.png"))

    if nur_vorschau:
        print(f"  ✓ Vorschau: {os.path.relpath(vorschau, BASIS)} (Schriftgröße {renderer.raetsel_schriftgroesse})")
        return

    musik, musik_generiert = musik_waehlen(cfg, ohne_musik)
    if musik_generiert:
        from musik import erzeuge_musik
        musik = os.path.join(ausgabe, f".{name}.musik.wav")
        erzeuge_musik(renderer, musik, saat=f"{r['id']}-{r['kategorie']}")
    video = os.path.join(ausgabe, f"{name}.mp4")
    tmp = os.path.join(ausgabe, f".{name}.tmp.mp4")
    effekte = None
    if cfg.get("soundeffekte", {}).get("aktiv") and not ohne_effekte:
        effekte = os.path.join(ausgabe, f".{name}.sfx.wav")
        soundeffekte_schreiben(renderer, effekte)
    sprache, fenster = None, []
    if teile:
        sprache = os.path.join(ausgabe, f".{name}.stimme.wav")
        fenster = stimme_schreiben(renderer, teile, cfg, sprache)

    start = time.time()
    try:
        prozess = subprocess.Popen(ffmpeg_befehl(ffmpeg, renderer, tmp, cfg, musik, effekte, musik_generiert,
                                                 sprache, fenster),
                                   stdin=subprocess.PIPE)
        try:
            for i in range(renderer.frame_anzahl):
                prozess.stdin.write(renderer.frame(i / renderer.fps).tobytes())
            prozess.stdin.close()
        except BrokenPipeError:
            pass
        if prozess.wait() != 0:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise RuntimeError("FFmpeg ist mit einem Fehler abgebrochen (siehe Meldung oben).")
    finally:
        for hilfsdatei in (effekte, sprache, musik if musik_generiert else None):
            if hilfsdatei and os.path.exists(hilfsdatei):
                os.remove(hilfsdatei)
    os.replace(tmp, video)
    drive = drive_ordner(cfg)
    if drive:
        nach_drive(video, drive)

    with open(os.path.join(ausgabe, f"{name}_caption.txt"), "w", encoding="utf-8") as f:
        f.write(caption_text(r, cfg))
    kommentar = kommentar_text(r, cfg)
    with open(os.path.join(ausgabe, f"{name}_kommentar.txt"), "w", encoding="utf-8") as f:
        f.write(kommentar)

    musik_info = "erzeugte Musik" if musik_generiert else os.path.basename(musik) if musik else "ohne Musik"
    musik_info += ", mit Soundeffekten" if effekte else ""
    musik_info += ", mit Stimme" if sprache else ""
    print(f"  ✓ {os.path.relpath(video, BASIS)}  ({renderer.dauer:.1f} s, {musik_info}, "
          f"Schriftgröße {renderer.raetsel_schriftgroesse}, {time.time() - start:.1f} s Renderzeit"
          f"{', in Google Drive kopiert' if drive else ''})")
    laenge = len(kommentar.strip().encode("utf-16-le")) // 2  # Emojis zählen hier doppelt – wie bei TikTok
    if laenge > KOMMENTAR_MAX:
        print(f"  ⚠ Auflösungs-Kommentar hat {laenge} Zeichen – TikTok erlaubt {KOMMENTAR_MAX}. Erklärung kürzen!")
    return bool(sprache)


# ---------------------------------------------------------------- Posting-Plan

WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def youtube_titel(caption):
    """Erste Caption-Zeile + #shorts – YouTube erlaubt höchstens 100 Zeichen und kein < oder >."""
    titel = caption.strip().split("\n")[0].replace("<", "").replace(">", "").strip()
    return titel + " #shorts" if len(titel) + 8 < 100 else titel[:99]


def zeitraum_ende(zeitraum, datum):
    """Letzter Tag eines Themen-Zeitraums wie ["10-01", "10-31"], von `datum` aus gesehen (auch über Neujahr)."""
    monat, tag = map(int, zeitraum[1].split("-"))
    ende = datetime.date(datum.year, monat, tag)
    return ende if ende >= datum else datetime.date(datum.year + 1, monat, tag)


def saison_zieltage(fertig, themen, start):
    """Verteilt die Rätsel jedes Saison-Themas gleichmäßig über den (Rest-)Zeitraum – z. B. 5 Halloween-Rätsel
    ab dem 24.10. auf 24., 26., 28., 29. und 31.10. statt alle gleich am Anfang."""
    ziele = {}
    for thema in {r["thema"] for r in fertig if themen.get(r.get("thema") or "", {}).get("zeitraum")}:
        zeitraum = themen[thema]["zeitraum"]
        ende = zeitraum_ende(zeitraum, start)
        monat, tag = map(int, zeitraum[0].split("-"))
        anfang = datetime.date(ende.year, monat, tag)
        if anfang > ende:  # Zeitraum über Neujahr
            anfang = datetime.date(ende.year - 1, monat, tag)
        anfang = max(anfang, start)
        tage = (ende - anfang).days + 1
        anzahl = sum(1 for r in fertig if r.get("thema") == thema)
        ziele[thema] = [anfang + datetime.timedelta(days=int((k + 0.5) * tage / anzahl)) for k in range(anzahl)]
    return ziele


# Spalten exakt wie in Metricools Vorlage (Kalender → ⋮ → CSV importieren → Vorlage herunterladen)
METRICOOL_SPALTEN = (
    "Text,Date,Time,Draft,Facebook,Twitter/X,LinkedIn,GBP,Instagram,Pinterest,TikTok,Youtube,Threads,Bluesky,"
    + ",".join(f"Picture Url {n}" for n in range(1, 11)) + ","
    + ",".join(f"Alt text picture {n}" for n in range(1, 11)) + ","
    "Document title,Shortener,Video Thumbnail Url,Video Cover Frame,Twitter/X Can reply,Twitter/X Type,"
    "Twitter/X Poll Duration minutes,Twitter/X Poll Option 1,Twitter/X Poll Option 2,Twitter/X Poll Option 3,"
    "Twitter/X Poll Option 4,Pinterest Board,Pinterest Pin Title,Pinterest Pin Link,Pinterest Pin New Format,"
    "Instagram Post Type,Instagram Show Reel On Feed,Instagram Trial Reel Share Automatically,Youtube Video Title,"
    "Youtube Video Type,Youtube Video Privacy,Youtube video for kids,Youtube AI generated content,"
    "Youtube notify subscribers,Youtube Video Category,Youtube Video Tags,Youtube playlist,GBP Post Type,"
    "Facebook Post Type,Facebook Title,First Comment Text,TikTok Title,TikTok disable comments,TikTok disable duet,"
    "TikTok disable stitch,TikTok Post Privacy,TikTok Branded Content,TikTok Your Brand,TikTok Auto Add Music,"
    "TikTok Photo Cover Index,TikTok musicId,TikTok music title,TikTok music author,TikTok music previewUrl,"
    "TikTok music thumbnailUrl,TikTok music soundVolume,TikTok music originalVolume,TikTok music startMillis,"
    "TikTok music endMillis,TikTok Ai generated content,LinkedIn Type,LinkedIn Poll Question,LinkedIn Poll Option 1,"
    "LinkedIn Poll Option 2,LinkedIn Poll Option 3,LinkedIn Poll Option 4,LinkedIn Poll Duration,"
    "LinkedIn Show link preview,LinkedIn Images as Carousel,Threads Reply Control,Threads Is Spoiler,"
    "Threads Post Type,Brand name").split(",")
METRICOOL_MAX = 50  # Metricool empfiehlt höchstens 50 Beiträge pro Datei


def drive_link(cfg, r):
    """Öffentlicher Google-Drive-Link zum Video. Die Datei-ID liest Google Drive für Desktop (macOS) als
    Dateiattribut aus; alternativ steht sie in drive_links.json ({"034_emoji.mp4": "<ID>", …})."""
    datei = dateiname(r) + ".mp4"
    datei_id = None
    drive = drive_ordner(cfg)
    if drive and os.path.exists(os.path.join(drive, datei)) and shutil.which("xattr"):
        try:
            datei_id = subprocess.run(["xattr", "-p", "com.google.drivefs.item-id#S", os.path.join(drive, datei)],
                                      capture_output=True, text=True, timeout=10).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            pass
    if not datei_id:
        links = os.path.join(BASIS, "drive_links.json")
        datei_id = lade_json(links).get(datei) if os.path.exists(links) else None
    return f"https://drive.google.com/file/d/{datei_id}/view?usp=sharing" if datei_id else None


def plan_als_metricool(ausgabe, cfg, posts, von, bis):
    """Schreibt die Posts als CSV für Metricools Import (Instagram-Reel, TikTok, YouTube-Short).
    Gibt die geschriebenen Dateien und die Videos ohne Drive-Link zurück."""
    mc = cfg.get("metricool", {})
    zeilen, ohne_link = [], []
    for r, datum, uhrzeit, caption in posts:
        # KI-Stimme kennzeichnen: am Mac merkt sich raetsel.json, welches Video eine Stimme hat – in der Cloud
        # fehlt diese Angabe, dort gilt: alle Rätsel ab `stimme.ab_id` wurden mit Stimme gerendert
        mit_stimme = r.get("ki_stimme") or r.get("id", 0) >= cfg.get("stimme", {}).get("ab_id", 10 ** 9)
        ki = "true" if mc.get("ki_stimme") and mit_stimme else "false"
        link = drive_link(cfg, r)
        if not link:
            ohne_link.append(dateiname(r) + ".mp4")
            continue
        werte = dict.fromkeys(METRICOOL_SPALTEN, "")
        werte.update({
            "Text": caption, "Date": datum.isoformat(), "Time": f"{uhrzeit}:00", "Draft": "false",
            "Facebook": "false", "Twitter/X": "false", "LinkedIn": "false", "GBP": "false", "Pinterest": "false",
            "Threads": "false", "Bluesky": "false", "Shortener": "false",
            "Instagram": "true", "TikTok": "true", "Youtube": "true", "Picture Url 1": link,
            "Instagram Post Type": "REEL", "Instagram Show Reel On Feed": "true",
            "Youtube Video Title": youtube_titel(caption), "Youtube Video Type": "SHORT",
            "Youtube Video Privacy": "PUBLIC", "Youtube video for kids": "false",
            "Youtube AI generated content": ki, "Youtube notify subscribers": "true",
            "Youtube Video Category": mc.get("youtube_kategorie", "EDUCATION"),
            "Youtube Video Tags": ",".join(mc.get("youtube_tags", [])),
            "TikTok disable comments": "false", "TikTok disable duet": "false", "TikTok disable stitch": "false",
            "TikTok Post Privacy": "PUBLIC_TO_EVERYONE", "TikTok Branded Content": "false",
            "TikTok Your Brand": "false", "TikTok Auto Add Music": "false", "TikTok Ai generated content": ki,
            "Brand name": mc.get("marke", ""),
        })
        zeilen.append([werte[s] for s in METRICOOL_SPALTEN])
    for alt in glob.glob(os.path.join(ausgabe, "metricool*.csv")):
        os.remove(alt)
    dateien = []
    for teil in range(0, len(zeilen), METRICOOL_MAX):
        nummer = f"_{teil // METRICOOL_MAX + 1}" if len(zeilen) > METRICOOL_MAX else ""
        pfad = os.path.join(ausgabe, f"metricool_{von:%d.%m}-{bis:%d.%m}{nummer}.csv")
        with open(pfad, "w", encoding="utf-8-sig", newline="") as f:  # mit BOM wie Metricools Vorlage
            schreiber = csv.writer(f)
            schreiber.writerow(METRICOOL_SPALTEN)
            schreiber.writerows(zeilen[teil:teil + METRICOOL_MAX])
        dateien.append(pfad)
    return dateien, ohne_link


def erster_kommentar(r):
    """Erster Kommentar des Kanals unter dem Post (Wunsch 04.12.2026: mehr Kommentare). Ein leerer
    Kommentarbereich schreckt ab – ein Kommentar mit kleiner Herausforderung lädt zum Antworten ein.
    Verrät nie die Lösung (wer die Kommentare liest, soll trotzdem bis zum Ende rätseln).
    Steht im Rätsel `kommentar`, gilt der."""
    if r.get("kommentar"):
        return r["kommentar"].strip()
    typ = r.get("typ")
    if typ == "duell":
        links = r["links"].get("name", "") if isinstance(r.get("links"), dict) else "Anna"
        rechts = r["rechts"].get("name", "") if isinstance(r.get("rechts"), dict) else "Ben"
        return f"Ich hab mich entschieden 😏 Team {links} oder Team {rechts}? Schreib's 👇"
    if typ == "level":
        return "Ich bin bis Level 4 gekommen 😅 Schaffst du alle 5? Schreib dein Level 👇"
    if typ == "fehler":
        return "Ich hab den Fehler nach 3 Sekunden gesehen 👀 Du schneller? Schreib die Zeile 👇"
    if r.get("kategorie") == "wort":
        return "Ich hatte das Wort sofort 😏 Du auch? Schreib es unten 👇"
    return "Ich hatte es vor dem Countdown 😏 Du auch? Schreib deine Lösung 👇"


def metricool_posts(raetsel, cfg, von, bis, netzwerke=("instagram", "tiktok", "youtube")):
    """Die geplanten Posts vom Tag `von` bis `bis` (je einschließlich, JJJJ-MM-TT) als Daten für Metricools API
    (createScheduledPost der Marke „iqknacker“) – mit denselben Einstellungen wie die CSV. Gibt pro Post eine
    JSON-Zeile aus: id, termin, date (mit Zeitzone) und info (fertiger JSON-Text für das Feld `info`).
    Über die API verlangt TikTok einen Titel: Dort steht die Caption, wie bei einem normalen TikTok-Video.
    `netzwerke`: nur die, die bei der Marke in Metricool verbunden sind (sonst lehnt Metricool den Post ab)."""
    from zoneinfo import ZoneInfo
    mc = cfg.get("metricool", {})
    zone = ZoneInfo("Europe/Berlin")
    posts = sorted((r for r in raetsel if r.get("termin") and r["status"] != "gepostet"
                    and von <= r["termin"][:10] <= bis), key=lambda r: r["termin"])
    for r in posts:
        link = drive_link(cfg, r)
        if not link:
            print(f"⚠ Kein Drive-Link für {dateiname(r)}.mp4 – Post übersprungen", file=sys.stderr)
            continue
        mit_stimme = r.get("ki_stimme") or r.get("id", 0) >= cfg.get("stimme", {}).get("ab_id", 10 ** 9)
        ki = bool(mc.get("ki_stimme") and mit_stimme)
        zeit = datetime.datetime.strptime(r["termin"], "%Y-%m-%d %H:%M").replace(tzinfo=zone)
        caption = caption_text(r, cfg).strip()
        info = {
            "autoPublish": True, "draft": False, "descendants": [], "firstCommentText": erster_kommentar(r),
            "hasNotReadNotes": False, "media": [link], "mediaAltText": [],
            "providers": [{"network": n} for n in netzwerke],
            "publicationDate": {"dateTime": f"{zeit:%Y-%m-%dT%H:%M:%S}", "timezone": "Europe/Berlin"},
            "shortener": False, "smartLinkData": {"ids": []}, "text": caption,
            "instagramData": {"type": "REEL", "showReelOnFeed": True},
            "tiktokData": {"title": caption, "disableComment": False, "disableDuet": False, "disableStitch": False,
                           "privacyOption": "PUBLIC_TO_EVERYONE", "commercialContentThirdParty": False,
                           "commercialContentOwnBrand": False, "autoAddMusic": False, "isAigc": ki},
            "youtubeData": {"title": youtube_titel(caption), "type": "short", "privacy": "public",
                            "tags": mc.get("youtube_tags", []), "category": mc.get("youtube_kategorie", "EDUCATION"),
                            "madeForKids": False, "isAiGeneratedContent": ki, "notifySubscribers": True},
        }
        for netz, feld in (("instagram", "instagramData"), ("tiktok", "tiktokData"), ("youtube", "youtubeData")):
            if netz not in netzwerke:
                del info[feld]
        print(json.dumps({"id": r["id"], "termin": r["termin"], "date": zeit.isoformat(),
                          "info": json.dumps(info, ensure_ascii=False)}, ensure_ascii=False))


def plan_als_excel(pfad, zeilen):
    try:
        import openpyxl
    except ImportError:
        pip_installieren()
        import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    mappe = openpyxl.Workbook()
    blatt = mappe.active
    blatt.title = "Posting-Plan"
    spalten = [("Datum", 12), ("Tag", 5), ("Uhrzeit", 8), ("Video", 22), ("Schwierigkeit", 13),
               ("Thema", 12), ("YouTube-Titel", 45), ("Caption", 70), ("Lösung", 18), ("Eingeplant ✓", 13)]
    blatt.append([name for name, _ in spalten])
    for i, (_, breite) in enumerate(spalten, start=1):
        blatt.column_dimensions[openpyxl.utils.get_column_letter(i)].width = breite
    for zelle in blatt[1]:
        zelle.font = Font(bold=True, color="FFFFFF")
        zelle.fill = PatternFill("solid", fgColor="2D1B2E")
    for zeile in zeilen:
        blatt.append(zeile)
    for zeile in blatt.iter_rows(min_row=2):
        zeile[0].number_format = "DD.MM.YYYY"
        for zelle in zeile:
            zelle.alignment = Alignment(vertical="top", wrap_text=True)
    blatt.freeze_panes = "A2"
    blatt.auto_filter.ref = blatt.dimensions
    mappe.save(pfad)


def raetselart(r):
    """Format eines Rätsels für die Abwechslung im Plan: Typ (Duell, Level, Fehler …), sonst die Kategorie."""
    return r.get("typ") or r.get("kategorie")


def plan_tage_begrenzen(tage, start, cfg, heute=None):
    """Nie weiter als plan.max_tage_voraus (Standard 14) Tage im Voraus planen – so kommen Verbesserungen
    schnell in die Videos statt erst nach Wochen. Gibt die erlaubte Zahl Tage zurück (0 = nichts zu tun)."""
    heute = heute or datetime.date.today()
    max_tage = cfg.get("plan", {}).get("max_tage_voraus", 14)
    grenze = heute + datetime.timedelta(days=max_tage)
    erlaubt = min(tage, (grenze - start).days + 1)
    if erlaubt <= 0:
        print(f"✓ Nichts zu planen: Der {start:%d.%m.} liegt mehr als {max_tage} Tage in der Zukunft "
              f"(Plan höchstens bis {grenze:%d.%m.}, config.json → plan.max_tage_voraus). Keine CSV nötig.")
        return 0
    if erlaubt < tage:
        print(f"ℹ Nur {erlaubt} statt {tage} Tage geplant: höchstens {max_tage} Tage im Voraus "
              f"(bis {grenze:%d.%m.}, config.json → plan.max_tage_voraus).")
    return erlaubt


def posting_plan(raetsel, cfg, tage, uhrzeiten, start, nur_drive=False):
    """Verteilt fertige, noch nicht gepostete Videos auf Tage und Uhrzeiten – als Vorlage zum Einplanen.
    Jedes Rätsel bekommt seinen Termin; ist der vorbei, zählt es automatisch als gepostet."""
    ausgabe = os.path.join(BASIS, cfg["ausgabe"]["ordner"])
    from renderer import im_zeitraum
    os.makedirs(ausgabe, exist_ok=True)
    links_datei = os.path.join(BASIS, "drive_links.json")
    drive_links = lade_json(links_datei) if nur_drive and os.path.exists(links_datei) else {}
    # Termine ab dem Starttag werden neu vergeben – so kann man denselben Plan gefahrlos neu erzeugen
    for r in raetsel:  # (nicht in der Cloud: was dort verplant ist, ist schon in Metricool importiert)
        if not nur_drive and r.get("termin") and r["status"] != "gepostet" and r["termin"][:10] >= start.isoformat():
            del r["termin"]
    fertig = [r for r in raetsel if r["status"] != "gepostet" and not r.get("termin")
              and (dateiname(r) + ".mp4" in drive_links if nur_drive
                   else os.path.exists(os.path.join(ausgabe, dateiname(r) + ".mp4")))]
    themen = cfg.get("themen", {})
    jetzt, vorbei, gesetzt = datetime.datetime.now(), 0, {}
    zieltage = saison_zieltage(fertig, themen, start)
    # Nie zwei gleiche Rätselarten direkt hintereinander – auch nicht über die Tagesgrenze und den letzten
    # schon geplanten Post hinweg (am 27./28.11. liefen sonst vier Emoji-Gleichungen in Folge)
    davor = sorted((r for r in raetsel if r.get("termin") and r["termin"][:10] < start.isoformat()),
                   key=lambda r: r["termin"])
    letzte_art = raetselart(davor[-1]) if davor else None
    zeilen = [f"POSTING-PLAN IQKnacker – {len(uhrzeiten)} Videos pro Tag", "=" * 44, ""]
    tabelle, posts = [], []
    i = 0
    for tag in range(tage):
        datum = start + datetime.timedelta(days=tag)
        for nr, uhrzeit in enumerate(uhrzeiten):
            if f"{datum.isoformat()} {uhrzeit}" <= f"{jetzt:%Y-%m-%d %H:%M}":
                vorbei += 1
                continue  # schon vorbei – heute nur noch die restlichen Uhrzeiten
            erlaubt = [r for r in fertig if im_zeitraum(cfg, r, datum)]
            if not erlaubt:
                break
            # Saison-Rätsel nur an ihren Zieltagen, lieber abends (vorletzte Uhrzeit) als mittags
            faellig = []
            for thema, daten in zieltage.items():
                offen = sum(1 for d in daten if d <= datum) - gesetzt.get(thema, 0)
                if offen > 0 and len(uhrzeiten) - nr <= offen + 1 and any(x.get("thema") == thema for x in erlaubt):
                    faellig.append((daten[-1], thema))
            normal = [x for x in erlaubt if not themen.get(x.get("thema") or "", {}).get("zeitraum")]
            if faellig or not normal:
                thema = min(faellig)[1] if faellig else erlaubt[0].get("thema")
                r = next(x for x in erlaubt if x.get("thema") == thema)
                gesetzt[thema] = gesetzt.get(thema, 0) + 1
            else:
                r = next((x for x in normal if raetselart(x) != letzte_art), normal[0])
            fertig.remove(r)
            letzte_art = raetselart(r)
            r["termin"] = f"{datum.isoformat()} {uhrzeit}"
            caption = caption_text(r, cfg).strip()
            posts.append((r, datum, uhrzeit, caption))
            tabelle.append([datum, WOCHENTAGE[datum.weekday()], uhrzeit, f"{dateiname(r)}.mp4", r["schwierigkeit"],
                            r.get("thema") or "", youtube_titel(caption), caption, str(r["loesung"]), ""])
            i += 1
            zeilen += [f"{WOCHENTAGE[datum.weekday()]}, {datum:%d.%m.} um {uhrzeit} Uhr  →  {dateiname(r)}.mp4"
                       f"  ({r['schwierigkeit']}{', ' + r['thema'] if r.get('thema') else ''})",
                       "", "Caption:", caption, "", "YouTube-Titel:", youtube_titel(caption), "",
                       "Kommentar zum Anpinnen:", kommentar_text(r, cfg).strip(), "", "-" * 44, ""]
    if i < tage * len(uhrzeiten) - vorbei:
        zeilen.append(f"Hinweis: Nur {i} fertige Videos vorhanden – vorher python generate.py ausführen.")
    pfad = os.path.join(ausgabe, "postingplan.txt")
    with open(pfad, "w", encoding="utf-8") as f:
        f.write("\n".join(zeilen) + "\n")
    excel = os.path.join(ausgabe, "postingplan.xlsx")
    plan_als_excel(excel, tabelle)
    speichere_raetsel(raetsel)
    print(f"✓ {os.path.relpath(pfad, BASIS)} und {os.path.basename(excel)}: "
          f"{i} Videos auf {tage} Tage verteilt ({', '.join(uhrzeiten)} Uhr)")
    if nur_drive:
        geplante_termine_speichern(raetsel)
    dateien, ohne_link = plan_als_metricool(ausgabe, cfg, posts, start, start + datetime.timedelta(days=tage - 1))
    for d in dateien:
        print(f"✓ {os.path.relpath(d, BASIS)} – in Metricool: Kalender → ⋮ → CSV importieren")
    if ohne_link:
        print(f"⚠ Kein Google-Drive-Link für {len(ohne_link)} Video(s), fehlen in der CSV: {', '.join(ohne_link)}\n"
              "  → erst python generate.py --drive, warten bis Google Drive hochgeladen hat, dann --plan erneut.")


# ---------------------------------------------------------------- Kommandozeile

def main():
    parser = argparse.ArgumentParser(description="IQKnacker: erzeugt Rätsel-Videos aus raetsel.json")
    parser.add_argument("--id", type=int, nargs="+", help="nur diese Rätsel-ID(s) erzeugen (egal welcher Status)")
    parser.add_argument("--alle", action="store_true", help="alle Rätsel erzeugen, egal welcher Status")
    parser.add_argument("--vorschau", action="store_true", help="nur Vorschaubilder, kein Video, Status bleibt")
    parser.add_argument("--ohne-musik", action="store_true", help="Video ohne Musik erzeugen")
    parser.add_argument("--ohne-effekte", action="store_true", help="ohne Ticken und Gong")
    parser.add_argument("--ohne-stimme", action="store_true", help="ohne Sprecherstimme (ElevenLabs)")
    parser.add_argument("--ohne-aufloesung", action="store_true",
                        help="Lösung nicht im Video zeigen (Endkarte wie früher, z. B. zum Vergleichen)")
    parser.add_argument("--liste", action="store_true", help="alle Rätsel mit Status anzeigen")
    parser.add_argument("--drive", action="store_true",
                        help="alle fertigen Videos in den Google-Drive-Ordner kopieren")
    parser.add_argument("--doppelte", action="store_true",
                        help="ähnliche Rätsel anzeigen (gleiche Idee, Text, Lösungswort, Emojis)")
    parser.add_argument("--gepostet", type=int, nargs="+", metavar="ID",
                        help="diese Rätsel-ID(s) als gepostet markieren")
    parser.add_argument("--check", action="store_true", help="Installation prüfen")
    parser.add_argument("--neu-emoji", type=int, metavar="ANZAHL", help="neue Emoji-Gleichungen anlegen")
    parser.add_argument("--neu-finde", type=int, metavar="ANZAHL", help="neue „Finde die 9“-Rätsel anlegen")
    parser.add_argument("--plan", type=int, metavar="TAGE", help="Posting-Plan für so viele Tage erstellen")
    parser.add_argument("--uhrzeiten", default="12:30,18:30,21:00",
                        help="Uhrzeiten für --plan, Komma-getrennt (Standard: 12:30,18:30,21:00)")
    parser.add_argument("--nur-drive", action="store_true",
                        help="für --plan ohne lokale Videos (Cloud): fertig ist, was in drive_links.json steht; "
                             "Termine landen in geplant.json")
    parser.add_argument("--start", help="erster Tag für --plan als JJJJ-MM-TT (Standard: heute, vergangene Uhrzeiten werden übersprungen)")
    parser.add_argument("--metricool-posts", nargs=2, metavar=("VON", "BIS"),
                        help="geplante Posts dieser Tage (JJJJ-MM-TT) als JSON-Zeilen für Metricools API")
    parser.add_argument("--netzwerke", default="instagram,tiktok,youtube",
                        help="für --metricool-posts: in Metricool verbundene Netzwerke, z. B. instagram,tiktok")
    parser.add_argument("--in-neue", action="store_true",
                        help="für --neu-emoji/--neu-finde (Cloud): in neue_raetsel.json statt raetsel.json, IDs ab 1000")
    parser.add_argument("--schwierigkeit", choices=["leicht", "mittel", "schwer"],
                        help="für --neu-emoji/--neu-finde: nur diese Stufe (sonst gemischt)")
    args = parser.parse_args()

    if args.check:
        check()
        return

    cfg = lade_config()
    if args.ohne_aufloesung:
        cfg.setdefault("aufloesung", {})["zeigen"] = False
        cfg["aufloesung"]["_aus"] = True
    raetsel = lade_json(RAETSEL_DATEI)
    uebernommen = neue_raetsel_laden(raetsel, cfg)
    repariert = pruefe_raetsel(raetsel, cfg)
    geplante_termine_laden(raetsel)
    if uebernommen:
        print(f"+ {uebernommen} Änderung(en) aus {os.path.basename(NEUE_DATEI)} übernommen")
    doppelte = doppelte_finden(raetsel)
    if args.doppelte:
        for grund, ids in doppelte:
            print(f"⚠ doppelt ({grund}): Rätsel {', '.join(map(str, ids))}")
        if doppelte:
            sys.exit(1)
        print("✓ Keine doppelten Rätsel")
        return
    if doppelte:
        print(f"⚠ {len(doppelte)} mögliche Doppelte – Details: python3 generate.py --doppelte")
    if termine_abhaken(raetsel) or repariert or uebernommen:
        speichere_raetsel(raetsel)

    if args.neu_emoji or args.neu_finde:
        import automatik
        neu = []
        if args.neu_emoji:
            neu += automatik.erzeuge("emoji", args.neu_emoji, raetsel, args.schwierigkeit, cloud=args.in_neue)
        if args.neu_finde:
            neu += automatik.erzeuge("finde", args.neu_finde, raetsel, args.schwierigkeit, cloud=args.in_neue)
        if args.in_neue:  # Cloud: nur neue_raetsel.json anfassen, raetsel.json gehört dem Mac
            daten = lade_json(NEUE_DATEI) if os.path.exists(NEUE_DATEI) else {"themen": {}, "raetsel": []}
            daten.setdefault("raetsel", []).extend(neu)
            with open(NEUE_DATEI, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=2)
                f.write("\n")
        else:
            speichere_raetsel(raetsel)
        for r in neu:
            frage = r["frage"].replace("\n", "  |  ").replace("*", "")
            print(f"+ {r['id']:>3} {r['kategorie']:<6} {r['schwierigkeit']:<7} {frage}  →  {r['loesung']}")
        print(f"{len(neu)} Rätsel angelegt. Videos erzeugen mit: python generate.py")
        return

    if args.drive:
        drive = drive_ordner(cfg)
        if not drive:
            sys.exit(f"✗ Drive-Ordner „{cfg['ausgabe'].get('drive_ordner')}“ nicht gefunden. "
                     "Ist Google Drive für Desktop installiert und angemeldet?")
        ausgabe = os.path.join(BASIS, cfg["ausgabe"]["ordner"])
        # nur Videos aktueller Rätsel – alte aus dem Archiv bleiben draußen
        videos = [v for v in (os.path.join(ausgabe, dateiname(r) + ".mp4") for r in raetsel) if os.path.exists(v)]
        neu = sum(nach_drive(v, drive) for v in videos)
        print(f"✓ {neu} von {len(videos)} Videos nach {drive} kopiert"
              f"{' (der Rest war schon aktuell)' if neu < len(videos) else ''}")
        return

    if args.gepostet:
        treffer = [r for r in raetsel if r["id"] in args.gepostet]
        fehlend = set(args.gepostet) - {r["id"] for r in treffer}
        if fehlend:
            sys.exit(f"✗ Rätsel-ID(s) nicht gefunden: {', '.join(map(str, sorted(fehlend)))}")
        for r in treffer:
            r["status"] = "gepostet"
            r["termin"] = min(r.get("termin") or "9999", f"{datetime.datetime.now():%Y-%m-%d %H:%M}")
        speichere_raetsel(raetsel)
        print(f"✓ Als gepostet markiert: {', '.join(str(r['id']) for r in treffer)}")
        return

    if args.metricool_posts:
        try:
            von, bis = (f"{datetime.date.fromisoformat(d)}" for d in args.metricool_posts)
        except ValueError:
            sys.exit("✗ --metricool-posts bitte so angeben: 2026-12-12 2026-12-18")
        netzwerke = [n.strip() for n in args.netzwerke.split(",") if n.strip()]
        if not netzwerke or set(netzwerke) - {"instagram", "tiktok", "youtube"}:
            sys.exit("✗ --netzwerke: nur instagram, tiktok, youtube (Komma-getrennt)")
        metricool_posts(raetsel, cfg, von, bis, netzwerke)
        return

    if args.plan:
        start = datetime.date.fromisoformat(args.start) if args.start else datetime.date.today()
        if args.nur_drive and not args.start:
            # Cloud: nahtlos nach dem letzten verplanten Tag weitermachen, frühestens morgen
            letzter = max((r["termin"][:10] for r in raetsel if r.get("termin")), default="")
            start = max(datetime.date.today() + datetime.timedelta(days=1),
                        datetime.date.fromisoformat(letzter) + datetime.timedelta(days=1) if letzter else start)
        try:
            uhrzeiten = [f"{datetime.datetime.strptime(u.strip(), '%H:%M'):%H:%M}"
                         for u in args.uhrzeiten.split(",") if u.strip()]
        except ValueError:
            sys.exit("✗ --uhrzeiten bitte so angeben: 12:30,18:30,21:00")
        tage = plan_tage_begrenzen(args.plan, start, cfg)
        if tage:
            posting_plan(raetsel, cfg, tage, sorted(uhrzeiten), start, nur_drive=args.nur_drive)
        return

    if args.liste:
        for r in raetsel:
            frage = r["frage"].replace("\n", " ").replace("*", "")
            thema = f"[{r['thema']}] " if r.get("thema") else ""
            termin = f"({r['termin']}) " if r.get("termin") and r["status"] != "gepostet" else ""
            print(f"{r['id']:>4}  {r['status']:<9} {r['kategorie']:<7} {termin}{thema}{frage[:60]}")
        return

    if args.id:
        auswahl = [r for r in raetsel if r["id"] in args.id]
        fehlend = set(args.id) - {r["id"] for r in auswahl}
        if fehlend:
            sys.exit(f"✗ Rätsel-ID(s) nicht gefunden: {', '.join(map(str, sorted(fehlend)))}")
    elif args.alle:
        auswahl = raetsel
    else:
        auswahl = [r for r in raetsel if r["status"] == "neu"]

    if not auswahl:
        print("Keine neuen Rätsel. Neue Einträge mit \"status\": \"neu\" in raetsel.json anlegen "
              "oder --id / --alle nutzen.")
        return

    pakete_sicherstellen()
    ffmpeg = None if args.vorschau else ffmpeg_finden()

    print(f"Erzeuge {len(auswahl)} {'Vorschau(en)' if args.vorschau else 'Video(s)'} ...")
    fehler = 0
    for r in auswahl:
        print(f"• Rätsel {r['id']} ({r['kategorie']})")
        try:
            mit_stimme = erzeuge(r, cfg, ffmpeg, nur_vorschau=args.vorschau, ohne_musik=args.ohne_musik,
                                 ohne_effekte=args.ohne_effekte, ohne_stimme=args.ohne_stimme)
        except Exception as e:
            fehler += 1
            print(f"  ✗ Fehler: {e}")
            continue
        if not args.vorschau:
            if mit_stimme:
                r["ki_stimme"] = True  # für das KI-Label in Metricool (TikTok/YouTube)
            else:
                r.pop("ki_stimme", None)
        if not args.vorschau and r["status"] == "neu":
            r["status"] = "erstellt"
            speichere_raetsel(raetsel)  # nach jedem Video speichern, damit nichts verloren geht

    print("Fertig." if not fehler else f"Fertig mit {fehler} Fehler(n).")
    if fehler:
        sys.exit(1)


if __name__ == "__main__":
    main()
