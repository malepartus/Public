# DOXIS File Agent - Automatische Dateiarchivierung

Ein automatisierter Agent für SER Doxis, der Dateien aus einem Verzeichnis überwacht und in DOXIS archiviert.

## Übersicht

Der DOXIS File Agent besteht aus zwei Komponenten:

1. **Python-Agent** (`doxis_file_agent.py`) - Überwacht ein Verzeichnis und orchestriert die Archivierung
2. **JPL-Script** (`jpl-snippets/archivierung.jpl`) - Führt die eigentliche Archivierung in DOXIS durch

## Features

- Automatische Überwachung eines konfigurierbaren Verzeichnisses
- Unterstützung verschiedener Dateitypen (PDF, DOCX, XLSX, Bilder, etc.)
- Intelligente Dateierkennung (wartet bis Dateien vollständig geschrieben sind)
- Flexible Nachbehandlung (Verschieben oder Löschen nach Archivierung)
- Umfangreiches Logging und Fehlerbehandlung
- Konfigurierbare Metadaten-Extraktion
- Batch-Verarbeitung mehrerer Dateien
- Error-Recovery mit automatischer Fehlerbehandlung

## Voraussetzungen

### System
- Windows-System (für c:\Temp Zugriff)
- Python 3.7 oder höher
- SER Doxis Installation mit API-Zugriff

### Python-Pakete
Keine externen Pakete erforderlich - verwendet nur Python Standard-Bibliothek:
- `os`, `sys`, `time`, `json`, `logging`
- `shutil`, `pathlib`, `datetime`
- `hashlib`

## Installation

### 1. Dateien kopieren

Kopieren Sie die folgenden Dateien in Ihr System:

```
doxis_file_agent.py       -> Beliebiges Verzeichnis
agent_config.json         -> Gleiches Verzeichnis wie doxis_file_agent.py
jpl-snippets/archivierung.jpl -> DOXIS JPL-Verzeichnis
```

### 2. JPL-Script in DOXIS registrieren

Das JPL-Script muss in DOXIS registriert werden:

1. Öffnen Sie die DOXIS Administration
2. Navigieren Sie zu "Scripts" oder "Hooks"
3. Importieren Sie `archivierung.jpl`
4. Aktivieren Sie die benötigten Funktionen

### 3. Konfiguration anpassen

Bearbeiten Sie `agent_config.json` und passen Sie die Einstellungen an:

```json
{
    "watch_directory": "c:\\Temp",
    "doxis_api_url": "http://ihr-doxis-server:8080/doxis/api",
    "doxis_user": "ihr-benutzername",
    "document_type": "IMPORT_DOC"
}
```

### 4. Verzeichnisse erstellen

Der Agent erstellt die notwendigen Verzeichnisse automatisch, aber Sie können sie auch manuell erstellen:

```
c:\Temp                  (Überwachungsverzeichnis)
c:\Temp\archived         (Erfolgreich archivierte Dateien)
c:\Temp\errors           (Fehlerhafte Dateien)
```

## Verwendung

### Kontinuierlicher Betrieb (Daemon-Modus)

Starten Sie den Agent im Überwachungsmodus:

```bash
python doxis_file_agent.py
```

Der Agent läuft nun kontinuierlich und überwacht das konfigurierte Verzeichnis.

### Einmalige Verarbeitung

Verarbeiten Sie alle vorhandenen Dateien einmalig:

```bash
python doxis_file_agent.py --once
```

### Alternative Konfigurationsdatei

Verwenden Sie eine andere Konfigurationsdatei:

```bash
python doxis_file_agent.py --config /pfad/zur/config.json
```

### Als Windows-Dienst

Für den produktiven Einsatz empfiehlt sich die Installation als Windows-Dienst mit NSSM:

```bash
# NSSM herunterladen von https://nssm.cc/

# Dienst installieren
nssm install DoxisFileAgent "C:\Python39\python.exe" "C:\path\to\doxis_file_agent.py"

# Dienst starten
nssm start DoxisFileAgent

# Dienst-Status prüfen
nssm status DoxisFileAgent
```

## Konfiguration

### Wichtige Einstellungen

| Parameter | Beschreibung | Standard |
|-----------|--------------|----------|
| `watch_directory` | Zu überwachendes Verzeichnis | `c:\Temp` |
| `scan_interval` | Scan-Intervall in Sekunden | `10` |
| `doxis_api_url` | URL der DOXIS REST-API | `http://localhost:8080/doxis/api` |
| `doxis_user` | DOXIS Benutzername | `admin` |
| `document_type` | Standard-Dokumenttyp | `IMPORT_DOC` |
| `file_extensions` | Zu verarbeitende Dateitypen | `[".pdf", ".docx", ...]` |
| `move_after_archive` | Dateien nach Archivierung verschieben | `true` |
| `delete_after_archive` | Dateien nach Archivierung löschen | `false` |
| `wait_for_stable_file` | Auf stabile Dateien warten | `true` |
| `stability_timeout` | Wartezeit für Stabilität (Sek.) | `5` |

### Erweiterte Einstellungen

```json
{
    "advanced": {
        "max_retries": 3,              // Maximale Wiederholungsversuche
        "retry_delay": 5,              // Wartezeit zwischen Versuchen
        "parallel_processing": false,  // Parallele Verarbeitung
        "max_parallel_files": 5,       // Max. parallele Dateien
        "checksum_verification": true  // Hash-Prüfung aktivieren
    }
}
```

## JPL-Funktionen

Das `archivierung.jpl` Script stellt folgende Funktionen bereit:

### 1. archiviere_datei()
```jpl
function archiviere_datei(datei_pfad, dokument_typ, benutzer, metadaten)
```
Archiviert eine einzelne Datei in DOXIS.

**Parameter:**
- `datei_pfad`: Vollständiger Pfad zur Datei
- `dokument_typ`: DOXIS-Dokumenttyp (z.B. "IMPORT_DOC")
- `benutzer`: DOXIS-Benutzername
- `metadaten`: Optionale Metadaten als String

**Rückgabe:**
- `0` bei Erfolg
- Fehlercode bei Fehler

### 2. ArchivierungHook_10()
```jpl
proc ArchivierungHook_10(datei_pfad, dokument_typ, benutzer)
```
Hook-Procedure für automatische Archivierung (wird von DOXIS aufgerufen).

### 3. archiviere_batch()
```jpl
function archiviere_batch(datei_liste, dokument_typ, benutzer)
```
Batch-Archivierung mehrerer Dateien.

### 4. archiviere_und_verschiebe()
```jpl
function archiviere_und_verschiebe(datei_pfad, ziel_pfad, dokument_typ, benutzer)
```
Archiviert eine Datei und verschiebt sie nach erfolgreicher Archivierung.

## Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                    DOXIS File Agent                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────┐
            │  Scanne c:\Temp alle      │
            │  10 Sekunden              │
            └───────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────┐
            │  Neue Datei gefunden?     │
            └───────────────────────────┘
                            │
                   Ja       │
                            ▼
            ┌───────────────────────────┐
            │  Prüfe Dateityp,          │
            │  Größe, Stabilität        │
            └───────────────────────────┘
                            │
                   OK       │
                            ▼
            ┌───────────────────────────┐
            │  Berechne Hash,           │
            │  Extrahiere Metadaten     │
            └───────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────┐
            │  Rufe DOXIS-API auf       │
            │  (oder JPL-Script)        │
            └───────────────────────────┘
                            │
                            ▼
            ┌───────────────────────────┐
            │  Archivierung in DOXIS    │
            └───────────────────────────┘
                            │
              ┌─────────────┴─────────────┐
              │                           │
         Erfolg                       Fehler
              │                           │
              ▼                           ▼
    ┌─────────────────┐         ┌─────────────────┐
    │ Verschiebe nach │         │ Verschiebe nach │
    │ c:\Temp\archived│         │ c:\Temp\errors  │
    └─────────────────┘         └─────────────────┘
              │                           │
              └─────────────┬─────────────┘
                            │
                            ▼
                    Logge Ergebnis
```

## Logging

Der Agent erstellt eine detaillierte Log-Datei (`doxis_agent.log`):

```
2025-10-27 10:15:23 - DoxisFileAgent - INFO - DOXIS File Agent gestartet
2025-10-27 10:15:23 - DoxisFileAgent - INFO - Überwachungsverzeichnis: c:\Temp
2025-10-27 10:15:33 - DoxisFileAgent - INFO - Gefunden: 1 neue Datei(en)
2025-10-27 10:15:33 - DoxisFileAgent - INFO - Archiviere Datei: c:\Temp\dokument.pdf
2025-10-27 10:15:34 - DoxisFileAgent - INFO - Erfolgreich archiviert: c:\Temp\dokument.pdf
2025-10-27 10:15:34 - DoxisFileAgent - INFO - Datei verschoben: c:\Temp\dokument.pdf -> c:\Temp\archived\dokument_20251027_101534.pdf
```

## Fehlerbehandlung

### Häufige Probleme

**Problem: "Verzeichnis nicht gefunden"**
```
Lösung: Stellen Sie sicher, dass c:\Temp existiert oder passen Sie
        watch_directory in der Konfiguration an.
```

**Problem: "DOXIS API nicht erreichbar"**
```
Lösung: Prüfen Sie die doxis_api_url in der Konfiguration und
        stellen Sie sicher, dass DOXIS läuft.
```

**Problem: "Datei kann nicht verschoben werden"**
```
Lösung: Prüfen Sie die Berechtigungen für die Verzeichnisse
        archive_directory und error_directory.
```

**Problem: "Datei wird nicht verarbeitet"**
```
Lösung:
- Prüfen Sie, ob die Dateierweiterung in file_extensions enthalten ist
- Prüfen Sie die Dateigröße (min_file_size / max_file_size)
- Stellen Sie sicher, dass die Datei nicht mehr geöffnet/gesperrt ist
```

## Integration mit DOXIS API

### REST-API Integration

Der Python-Agent kann direkt mit der DOXIS REST-API kommunizieren.
Aktivieren Sie dazu den auskommentierten Code in `_archive_file_to_doxis()`:

```python
import requests

api_url = self.config['doxis_api_url']
with open(file_path, 'rb') as f:
    files = {'file': f}
    data = {
        'user': user,
        'doc_type': doc_type,
        'filename': os.path.basename(file_path)
    }
    response = requests.post(f"{api_url}/archive", files=files, data=data)
```

### JPL-Script Integration

Alternativ kann das JPL-Script über die D3-CLI aufgerufen werden:

```python
import subprocess

result = subprocess.run([
    'd3', 'exec',
    '-f', 'archivierung.jpl',
    '-p', f'datei_pfad={file_path}',
    '-p', f'dokument_typ={doc_type}',
    '-p', f'benutzer={user}'
], capture_output=True)
```

## Sicherheit

- Der Agent läuft mit den Berechtigungen des ausführenden Benutzers
- DOXIS-Credentials sollten sicher gespeichert werden (nicht in Git committen!)
- Verwenden Sie einen dedizierten DOXIS-Benutzer mit minimalen Rechten
- Logs können sensible Informationen enthalten - entsprechend schützen
- Aktivieren Sie `checksum_verification` für zusätzliche Integrität

## Performance-Optimierung

### Für kleine Dateimengen (< 10 Dateien/Tag)
```json
{
    "scan_interval": 60,
    "wait_for_stable_file": true,
    "parallel_processing": false
}
```

### Für mittlere Dateimengen (10-100 Dateien/Tag)
```json
{
    "scan_interval": 30,
    "wait_for_stable_file": true,
    "parallel_processing": false
}
```

### Für große Dateimengen (> 100 Dateien/Tag)
```json
{
    "scan_interval": 10,
    "wait_for_stable_file": true,
    "parallel_processing": true,
    "max_parallel_files": 5
}
```

## Monitoring

### Status prüfen
```bash
# Log-Datei in Echtzeit verfolgen
tail -f doxis_agent.log

# Windows equivalent
powershell Get-Content doxis_agent.log -Wait -Tail 50
```

### Metriken
Der Agent loggt wichtige Metriken:
- Anzahl verarbeiteter Dateien
- Erfolgsrate
- Fehlerrate
- Verarbeitungszeit pro Datei

## Weiterentwicklung

### Geplante Features
- [ ] E-Mail-Benachrichtigungen bei Fehlern
- [ ] Web-Dashboard für Monitoring
- [ ] Barcode/QR-Code Erkennung für Metadaten
- [ ] OCR-Integration für Text-Extraktion
- [ ] Multi-Verzeichnis-Überwachung
- [ ] Webhook-Integration

### Anpassungen

Für projektspezifische Anpassungen bearbeiten Sie:
- `doxis_file_agent.py` - Hauptlogik des Agents
- `archivierung.jpl` - DOXIS-Integration
- `agent_config.json` - Konfigurationseinstellungen

## Support

Bei Fragen oder Problemen:
1. Prüfen Sie die Log-Datei auf Fehler
2. Konsultieren Sie diese Dokumentation
3. Prüfen Sie die DOXIS-Dokumentation
4. Erstellen Sie ein Issue im Repository

## Lizenz

Dieses Projekt ist für den internen Gebrauch mit SER Doxis bestimmt.

## Changelog

### Version 1.0.0 (2025-10-27)
- Initiale Version
- Python-Agent für File-Monitoring
- JPL-Script für DOXIS-Integration
- Konfigurationsdatei mit umfangreichen Optionen
- Vollständige Dokumentation

---

Erstellt mit Claude Code - 2025-10-27
