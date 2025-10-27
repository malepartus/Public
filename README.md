# Public

## Zweck des Ganzen

Dieses Repository enthält Automatisierungsskripte und Integrationen für SER Doxis (D3) Dokumentenmanagement-System.

## Was ist zu finden

### DOXIS File Agent
Ein automatisierter Agent zur Überwachung und Archivierung von Dateien in DOXIS.

**Komponenten:**
- `doxis_file_agent.py` - Python-Agent für Dateiüberwachung
- `jpl-snippets/archivierung.jpl` - JPL-Script für DOXIS-Integration
- `agent_config.json` - Konfigurationsdatei
- `DOXIS_AGENT_README.md` - Ausführliche Dokumentation

**Features:**
- Automatische Überwachung von c:\Temp
- Intelligente Dateierkennung und Validierung
- Flexible Nachbehandlung (Verschieben/Löschen)
- Umfangreiches Logging und Fehlerbehandlung
- Batch-Verarbeitung

**Verwendung:**
```bash
# Kontinuierlicher Betrieb
python doxis_file_agent.py

# Einmalige Verarbeitung
python doxis_file_agent.py --once
```

Siehe [DOXIS_AGENT_README.md](DOXIS_AGENT_README.md) für Details.

### JPL-Snippets

Verzeichnis mit JPL-Scripts für D3-Integration:
- `insert.jpl` - Dokumentenimport-Hook
- `update.jpl` - Attribut-Update-Funktion
- `archivierung.jpl` - Archivierungs-Agent

## Installation

1. Repository klonen
2. Konfiguration anpassen (`agent_config.json`)
3. Agent starten: `python doxis_file_agent.py`

Siehe Dokumentation in `DOXIS_AGENT_README.md` für Details.
