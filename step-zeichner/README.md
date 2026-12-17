# STEP zu Zeichnung

Lädt eine STEP-Datei hoch und liefert ein ZIP mit PDF (A3, MBM-Zeichnungskopf) und DXF (1:1).

## GitHub
Alle Dateien (inkl. Ordner `templates`) in ein neues Repository hochladen.

## Render
New > Web Service > Repository wählen > Language: Docker > Deploy.

## Lokal
    docker build -t zeichner . && docker run -p 10000:10000 zeichner

## Grenzen
- Draufsicht, Seitenansicht, ein Querschnitt, Außenmaße, Liste der Rundbohrungen.
- Keine automatische Erkennung von Langlöchern, Fenstern, Gehrungen, keine Detailansichten.
- Keine Zugangskontrolle: die URL ist öffentlich.
