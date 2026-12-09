#!/usr/bin/env bash
# Cloud: fertige Videos für den Drive-Upload vorbereiten (der Drive-Connector nimmt höchstens ~3,1 MB pro Datei).
# Aufruf: ./fuer_drive.sh <Zielordner> <video.mp4> [weitere …]
# Kopiert jedes Video in den Zielordner; zu große werden zweistufig auf 700 kbit/s (Ton 112 kbit/s) gerechnet.
# Gibt pro Datei eine Zeile „sha256 Größe Pfad“ aus.
set -euo pipefail
ziel="$1"; shift
mkdir -p "$ziel"
GRENZE=3100000
for f in "$@"; do
  name=$(basename "$f"); out="$ziel/$name"
  if [ "$(stat -c%s "$f")" -le $GRENZE ]; then
    cp "$f" "$out"
  else
    log="$ziel/.pass-$$"
    ffmpeg -loglevel error -y -i "$f" -c:v libx264 -b:v 700k -pass 1 -passlogfile "$log" -an -f mp4 /dev/null
    ffmpeg -loglevel error -y -i "$f" -c:v libx264 -b:v 700k -pass 2 -passlogfile "$log" \
           -c:a aac -b:a 112k -movflags +faststart "$out"
    rm -f "$log"*
    if [ "$(stat -c%s "$out")" -gt $GRENZE ]; then
      # Lange Videos: Bitrate aus der Länge berechnen (Ziel ~2,8 MB inkl. 96 kbit/s Ton)
      dauer=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
      vb=$(python3 -c "print(max(250, int(2800000*8/float('$dauer')/1000) - 96 - 20))")
      ffmpeg -loglevel error -y -i "$f" -c:v libx264 -b:v ${vb}k -pass 1 -passlogfile "$log" -an -f mp4 /dev/null
      ffmpeg -loglevel error -y -i "$f" -c:v libx264 -b:v ${vb}k -pass 2 -passlogfile "$log" \
             -c:a aac -b:a 96k -movflags +faststart "$out"
      rm -f "$log"*
    fi
  fi
  echo "$(sha256sum "$out" | cut -d' ' -f1) $(stat -c%s "$out") $(readlink -f "$out")"
done
