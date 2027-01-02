# TransCora 1.3 · Entwicklungsstand

[Programmordner, Dokumentation und Prüfablauf](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#programmordner-und-projektstruktur)

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.17](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md). Er enthält die Regeln für Ausgabeprofile, Abstände, Bedienhilfen, Vorschau und Fensterstart. Die folgenden Nachweise sind versionsgebunden.

## Geltungsbereich und Nachweise

- [Startgeschwindigkeit und Bedienbarkeit](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#startgeschwindigkeit-und-bedienbarkeit) gelten für die Paketprüfung. Fassung 0.17 regelt die getrennte [Eingabe und Ausgabe](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#eingabe-und-ausgabe) und [ExifTool und Bildmetadaten](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#exiftool-und-bildmetadaten). Fassung 0.16 legt die beiden Varianten für [Status und Fortschritt](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#status-und-fortschritt) fest. Fassung 0.15 ergänzt die [Rückmeldung direkt am Auslöser](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#rückmeldung-direkt-am-auslöser). Weiterhin gelten die Regeln für den [sichtbaren Tastaturfokus](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#sichtbarer-tastaturfokus) und die [Sicherheitsabfrage beim Zurücksetzen](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md#sicherheitsabfrage-beim-zurücksetzen). Der Tk-Baustein 0.15 verwendet die gemeinsame Zeichenroutine für Auswahlzeichen.

- Die [lokale Normfassung 0.17](docs/standards/Gestaltungs-und-Bedienstandard_0.17.md) entspricht dem [festen Stand in StereoFine](https://github.com/muelli1975/StereoFine/blob/b10b129e27bacd354520ff089af300351a285d30/docs/standards/Gestaltungs-und-Bedienstandard_0.17.md). Die Git-Dateikennung lautet `84aef565d4021b87aeab3b402563f0c77a0116e4`. Der Abgleich funktioniert ohne Netzwerk.
- Die Konstante `STANDARD` in [`ui_standard.py`](src/transcora/gui/ui_standard.py) nennt die Fassung des gemeinsamen Tk-Bausteins. Für Kopfzeilen und das Anwendungsfenster ist der jeweilige Aufrufer zuständig.
- Die Windows-Messung 0.5 prüft in der Messfassung zusätzliche interne Zustände. Die reguläre Fassung wird von außen auf Fensterstart, Bedienung und Schließen geprüft. Maßgeblich sind die tatsächlich ausgeführten Fälle mit Archivprüfsumme. Eine bestandene Quellprüfung lässt noch keine Aussage über den Paketstart zu.
- `python tests/test_ui_actions.py` prüft Normkopie, Baustein, Pflichtaktionen und Gegenproben. Bei einer neuen Fassung Referenz, lokale Kopie und Prüfwerte gemeinsam aktualisieren. Vor dem Austausch die unten aufgeführten Besonderheiten am Programm nachprüfen.

## Besonderheiten und Prüffälle

Beide Reiter müssen genügend Platz für die Werkzeugleiste und die Zielbildrate bieten. Die Tabellen bleiben sortierbar. Der Test der Quelldarstellung benötigt das Verzeichnis tests im Python-Suchpfad.

## Zuständigkeiten bei der Bedienung

Die Anwendung bestimmt Beschriftung, Aktion und Sperren. Das lokale Theme legt für Standardschaltflächen den Innenabstand von 9 × 5 fest. Beim Einblenden zeichnet `ui_standard.py` die Rollen. `Standard04Keys` behandelt Leertaste, Eingabe und Eingabe am Nummernblock vor der Klassenbindung. Gedrückthalten darf die Aktion nur einmal auslösen.

| Element | Aufruf | Besonderheit |
| --- | --- | --- |
| Start oder Pause | `start_or_pause` in beiden Reitern | Gleiche Taste für die jeweilige Phase. Die Anwendung bestimmt den Text |
| Testen | `check(False)` für Video und `run(False)` für Bilder | Primäre Taste, startet keinen regulären Export |
| Abbrechen | `abort` im aktiven Reiter | Eigene Taste mit Rolle Gefahr, vor dem Auftrag gesperrt |
| Speichern oder Schließen | Dialogaktion, Escape im Dialog | Beendet keinen Auftrag. Eigenständige Dialoge ohne installierten Adapter behalten die lokale Bedienung |
| L/R tauschen und Unterordner | Kästchen und Text in `window.py` und `images_panel.py` | Optionen nach Verfahren und Betriebszustand sperren |

Die Kästchen haben regulär 24 × 24 logische Pixel. Das lokale Theme verbindet Kästchen und Beschriftung zu einem Tabziel. Die Leertaste schaltet den Wert. Tab und Umschalt+Tab müssen verborgene und gesperrte Optionen überspringen. `tests/checkbox_controls.py` prüft Klick, Fokus, Haken, gesperrte Werte, Maße und Sichtbarkeit in einer scrollbaren Liste bei drei Skalierungen. Die kompakte Größe im Test ist ein zusätzlicher Prüffall.

## Prüfung der Dialoge und Pakete

Vor dem Einblenden müssen Dialogtasten dieselben Maße anfordern wie im sichtbaren Fenster. Die Tasten der Hauptanwendung verwenden die gemeinsame Tastatursteuerung. Eigenständig geöffnete Dialoge behalten die lokale Steuerung.

Für den Vergleich der Reaktionszeiten und des Speicherbedarfs unter Windows gilt `[response-test] LAUFNUMMER SHA256`. Die Prüfsumme gehört zur ZIP-Datei der regulären Fassung. Die Prüfung vergleicht die beiden Programme auf demselben Desktop.

Beim erneuten Öffnen eines Dialogs darf eine weitere Taste den bereits eingerichteten Stil im selben Tk-Thema nicht neu konfigurieren. Die Maße, die Schriften und die sichtbaren Zustände müssen sich mit denen der ersten Taste decken.

Unter Windows werden Bildbibliothek und sRGB-Profil erst für die Bildverarbeitung benötigt. Auf X11 bleibt der Zugriff für das Fenstersymbol erhalten. Die Startprüfung vergleicht mit `[pair-start] LAUF1 SHA256 LAUF2 SHA256` zwei reguläre Pakete in wechselnder Reihenfolge bei drei Skalierungen. Für eine weitere Dialogtaste im selben Tk-Thema darf der bereits eingerichtete Stil nicht erneut geschrieben werden.

## Wartung

Die lokalen Module [ui_standard.py](src/transcora/gui/ui_standard.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
