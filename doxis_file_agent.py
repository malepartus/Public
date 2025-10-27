#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DOXIS File Agent - Automatische Dateiarchivierung
==================================================

Dieser Agent überwacht ein Verzeichnis (c:\Temp) und archiviert neue Dateien
automatisch in SER Doxis.

Autor: Claude
Datum: 2025-10-27
"""

import os
import sys
import time
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import hashlib


class DoxisFileAgent:
    """
    Agent für die automatische Archivierung von Dateien in DOXIS
    """

    def __init__(self, config_file: str = "agent_config.json"):
        """
        Initialisiert den DOXIS File Agent

        Args:
            config_file: Pfad zur Konfigurationsdatei
        """
        self.config = self._load_config(config_file)
        self._setup_logging()
        self.processed_files = set()
        self.file_hashes = {}
        self.running = False

        # Erstelle notwendige Verzeichnisse
        self._create_directories()

        self.logger.info("DOXIS File Agent initialisiert")
        self.logger.info(f"Überwachungsverzeichnis: {self.config['watch_directory']}")

    def _load_config(self, config_file: str) -> Dict:
        """
        Lädt die Konfiguration aus einer JSON-Datei

        Args:
            config_file: Pfad zur Konfigurationsdatei

        Returns:
            Dictionary mit Konfigurationswerten
        """
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                # Standardkonfiguration
                return {
                    "watch_directory": "c:\\Temp",
                    "archive_directory": "c:\\Temp\\archived",
                    "error_directory": "c:\\Temp\\errors",
                    "log_file": "doxis_agent.log",
                    "doxis_api_url": "http://localhost:8080/doxis/api",
                    "doxis_user": "admin",
                    "document_type": "IMPORT_DOC",
                    "scan_interval": 10,
                    "file_extensions": [".pdf", ".docx", ".xlsx", ".txt", ".jpg", ".png"],
                    "move_after_archive": True,
                    "delete_after_archive": False,
                    "process_subdirectories": False,
                    "min_file_size": 0,
                    "max_file_size": 104857600,
                    "wait_for_stable_file": True,
                    "stability_timeout": 5
                }
        except Exception as e:
            print(f"Fehler beim Laden der Konfiguration: {e}")
            sys.exit(1)

    def _setup_logging(self):
        """
        Konfiguriert das Logging-System
        """
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        log_file = self.config.get('log_file', 'doxis_agent.log')

        # Console Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(log_format)
        console_handler.setFormatter(console_formatter)

        # File Handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)

        # Logger Setup
        self.logger = logging.getLogger('DoxisFileAgent')
        self.logger.setLevel(logging.DEBUG)
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)

    def _create_directories(self):
        """
        Erstellt notwendige Verzeichnisse falls sie nicht existieren
        """
        directories = [
            self.config.get('watch_directory'),
            self.config.get('archive_directory'),
            self.config.get('error_directory')
        ]

        for directory in directories:
            if directory:
                Path(directory).mkdir(parents=True, exist_ok=True)
                self.logger.debug(f"Verzeichnis sichergestellt: {directory}")

    def _calculate_file_hash(self, file_path: str) -> str:
        """
        Berechnet den SHA256-Hash einer Datei

        Args:
            file_path: Pfad zur Datei

        Returns:
            SHA256-Hash als Hexstring
        """
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            self.logger.error(f"Fehler beim Hash-Berechnen für {file_path}: {e}")
            return ""

    def _is_file_stable(self, file_path: str) -> bool:
        """
        Prüft ob eine Datei stabil ist (nicht mehr geschrieben wird)

        Args:
            file_path: Pfad zur Datei

        Returns:
            True wenn Datei stabil ist, False sonst
        """
        if not self.config.get('wait_for_stable_file', True):
            return True

        try:
            # Prüfe ob Datei geöffnet/gesperrt ist
            initial_size = os.path.getsize(file_path)
            initial_mtime = os.path.getmtime(file_path)

            time.sleep(self.config.get('stability_timeout', 5))

            current_size = os.path.getsize(file_path)
            current_mtime = os.path.getmtime(file_path)

            return initial_size == current_size and initial_mtime == current_mtime

        except Exception as e:
            self.logger.warning(f"Fehler bei Stabilitätsprüfung für {file_path}: {e}")
            return False

    def _should_process_file(self, file_path: str) -> bool:
        """
        Prüft ob eine Datei verarbeitet werden soll

        Args:
            file_path: Pfad zur Datei

        Returns:
            True wenn Datei verarbeitet werden soll, False sonst
        """
        # Prüfe ob Datei existiert
        if not os.path.isfile(file_path):
            return False

        # Prüfe ob Datei bereits verarbeitet wurde
        if file_path in self.processed_files:
            return False

        # Prüfe Dateierweiterung
        file_ext = os.path.splitext(file_path)[1].lower()
        allowed_extensions = self.config.get('file_extensions', [])
        if allowed_extensions and file_ext not in allowed_extensions:
            self.logger.debug(f"Datei ignoriert (Erweiterung): {file_path}")
            return False

        # Prüfe Dateigröße
        try:
            file_size = os.path.getsize(file_path)
            min_size = self.config.get('min_file_size', 0)
            max_size = self.config.get('max_file_size', 104857600)

            if file_size < min_size:
                self.logger.debug(f"Datei zu klein: {file_path} ({file_size} Bytes)")
                return False

            if file_size > max_size:
                self.logger.warning(f"Datei zu groß: {file_path} ({file_size} Bytes)")
                return False

        except Exception as e:
            self.logger.error(f"Fehler beim Prüfen der Dateigröße: {e}")
            return False

        # Prüfe ob Datei stabil ist
        if not self._is_file_stable(file_path):
            self.logger.debug(f"Datei noch nicht stabil: {file_path}")
            return False

        return True

    def _archive_file_to_doxis(self, file_path: str) -> bool:
        """
        Archiviert eine Datei in DOXIS

        Args:
            file_path: Pfad zur zu archivierenden Datei

        Returns:
            True bei Erfolg, False bei Fehler
        """
        self.logger.info(f"Archiviere Datei: {file_path}")

        try:
            # Hier würde die tatsächliche DOXIS-API-Integration stattfinden
            # Dies ist ein Platzhalter für die API-Kommunikation

            # Option 1: REST-API Aufruf an DOXIS
            # import requests
            # api_url = self.config['doxis_api_url']
            # user = self.config['doxis_user']
            # doc_type = self.config['document_type']
            #
            # with open(file_path, 'rb') as f:
            #     files = {'file': f}
            #     data = {
            #         'user': user,
            #         'doc_type': doc_type,
            #         'filename': os.path.basename(file_path)
            #     }
            #     response = requests.post(f"{api_url}/archive", files=files, data=data)
            #
            # if response.status_code == 200:
            #     self.logger.info(f"Erfolgreich archiviert: {file_path}")
            #     return True
            # else:
            #     self.logger.error(f"DOXIS API Fehler: {response.status_code}")
            #     return False

            # Option 2: JPL-Script Aufruf (wenn D3 lokal verfügbar)
            # Hier könnte das JPL-Script über D3-CLI aufgerufen werden

            # Für Demo-Zwecke: Simuliere erfolgreiche Archivierung
            self.logger.info(f"[DEMO] Würde jetzt archivieren: {file_path}")
            self.logger.info(f"[DEMO] DOXIS-API: {self.config['doxis_api_url']}")
            self.logger.info(f"[DEMO] Dokumenttyp: {self.config['document_type']}")
            self.logger.info(f"[DEMO] Benutzer: {self.config['doxis_user']}")

            # Extrahiere Metadaten
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            file_hash = self._calculate_file_hash(file_path)
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))

            self.logger.debug(f"Dateiname: {file_name}")
            self.logger.debug(f"Größe: {file_size} Bytes")
            self.logger.debug(f"Hash: {file_hash}")
            self.logger.debug(f"Änderungsdatum: {file_mtime}")

            # Simuliere erfolgreiche Archivierung
            time.sleep(0.5)
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Archivieren von {file_path}: {e}")
            return False

    def _handle_archived_file(self, file_path: str, success: bool):
        """
        Behandelt eine Datei nach der Archivierung

        Args:
            file_path: Pfad zur Datei
            success: True wenn Archivierung erfolgreich war
        """
        try:
            if success:
                # Markiere Datei als verarbeitet
                self.processed_files.add(file_path)

                if self.config.get('delete_after_archive', False):
                    # Lösche Datei
                    os.remove(file_path)
                    self.logger.info(f"Datei gelöscht: {file_path}")

                elif self.config.get('move_after_archive', True):
                    # Verschiebe Datei ins Archiv-Verzeichnis
                    archive_dir = self.config['archive_directory']
                    file_name = os.path.basename(file_path)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    name, ext = os.path.splitext(file_name)
                    new_name = f"{name}_{timestamp}{ext}"
                    dest_path = os.path.join(archive_dir, new_name)

                    shutil.move(file_path, dest_path)
                    self.logger.info(f"Datei verschoben: {file_path} -> {dest_path}")

            else:
                # Verschiebe Datei ins Error-Verzeichnis
                error_dir = self.config['error_directory']
                file_name = os.path.basename(file_path)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                name, ext = os.path.splitext(file_name)
                new_name = f"{name}_{timestamp}_ERROR{ext}"
                dest_path = os.path.join(error_dir, new_name)

                shutil.move(file_path, dest_path)
                self.logger.warning(f"Datei ins Error-Verzeichnis verschoben: {dest_path}")

        except Exception as e:
            self.logger.error(f"Fehler bei Dateibehandlung nach Archivierung: {e}")

    def _scan_directory(self) -> List[str]:
        """
        Scannt das Überwachungsverzeichnis nach neuen Dateien

        Returns:
            Liste der zu verarbeitenden Dateipfade
        """
        watch_dir = self.config['watch_directory']
        process_subdirs = self.config.get('process_subdirectories', False)

        files_to_process = []

        try:
            if process_subdirs:
                # Rekursive Suche
                for root, dirs, files in os.walk(watch_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        if self._should_process_file(file_path):
                            files_to_process.append(file_path)
            else:
                # Nur Hauptverzeichnis
                for entry in os.listdir(watch_dir):
                    file_path = os.path.join(watch_dir, entry)
                    if self._should_process_file(file_path):
                        files_to_process.append(file_path)

        except Exception as e:
            self.logger.error(f"Fehler beim Scannen des Verzeichnisses: {e}")

        return files_to_process

    def run(self):
        """
        Startet den Agent im Überwachungsmodus
        """
        self.logger.info("=" * 60)
        self.logger.info("DOXIS File Agent gestartet")
        self.logger.info("=" * 60)
        self.logger.info(f"Überwachungsverzeichnis: {self.config['watch_directory']}")
        self.logger.info(f"Scan-Intervall: {self.config['scan_interval']} Sekunden")
        self.logger.info("Drücken Sie Ctrl+C zum Beenden")
        self.logger.info("=" * 60)

        self.running = True

        try:
            while self.running:
                # Scanne Verzeichnis
                files = self._scan_directory()

                if files:
                    self.logger.info(f"Gefunden: {len(files)} neue Datei(en)")

                    # Verarbeite jede Datei
                    for file_path in files:
                        success = self._archive_file_to_doxis(file_path)
                        self._handle_archived_file(file_path, success)

                # Warte bis zum nächsten Scan
                time.sleep(self.config['scan_interval'])

        except KeyboardInterrupt:
            self.logger.info("\nAgent wird beendet...")
            self.running = False

        except Exception as e:
            self.logger.error(f"Kritischer Fehler: {e}")
            self.running = False

        finally:
            self.logger.info("DOXIS File Agent beendet")

    def process_once(self):
        """
        Verarbeitet alle aktuell vorhandenen Dateien einmalig
        """
        self.logger.info("Einmaliger Verarbeitungslauf...")

        files = self._scan_directory()

        if not files:
            self.logger.info("Keine zu verarbeitenden Dateien gefunden")
            return

        self.logger.info(f"Verarbeite {len(files)} Datei(en)...")

        success_count = 0
        error_count = 0

        for file_path in files:
            success = self._archive_file_to_doxis(file_path)
            self._handle_archived_file(file_path, success)

            if success:
                success_count += 1
            else:
                error_count += 1

        self.logger.info(f"Verarbeitung abgeschlossen: {success_count} erfolgreich, {error_count} Fehler")


def main():
    """
    Hauptfunktion
    """
    import argparse

    parser = argparse.ArgumentParser(
        description='DOXIS File Agent - Automatische Dateiarchivierung'
    )
    parser.add_argument(
        '--config',
        default='agent_config.json',
        help='Pfad zur Konfigurationsdatei (Standard: agent_config.json)'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Verarbeite nur einmal und beende dann'
    )

    args = parser.parse_args()

    # Erstelle und starte Agent
    agent = DoxisFileAgent(config_file=args.config)

    if args.once:
        agent.process_once()
    else:
        agent.run()


if __name__ == '__main__':
    main()
