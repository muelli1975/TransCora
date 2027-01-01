# TransCora 1.2

[Bedienungsanleitung](docs/portable/README_DE.md)

[Downloads und SHA-256](https://github.com/muelli1975/TransCora/releases/tag/v1.2) · [English](README.md)

TransCora ist ein lokales Desktopprogramm zum Umwandeln stereoskopischer Videos und Bilder. Es unterstützt SBS, Over/Under, Kreuzblick, Anaglyphen und zeilenverschachtelte Ausgaben für Polfilter-Monitore. Unter Windows erstellt es außerdem Blu-ray-3D-ISOs und AVC/MVC-M2TS. MPO-Dateien lassen sich ohne JPEG-Neukodierung in ihre beiden Halbbilder aufteilen. Videos und Bilder haben eigene Stapellisten, Einstellungen und Kontrollbilder.

Alles läuft lokal, ohne Account, Cloud oder Tracking. Die Oberfläche lässt sich zwischen Deutsch und Englisch umschalten.

![Screenshot aus TransCora 1.0: Videostapel und Ausgabeeinstellungen](docs/TransCora-1.0.png)

Zeilenverschachtelte Bild-/Videoeingaben und **Frame sequential** bei Videos lassen
sich in die vorhandenen Stereo- und Mono-Ziele umwandeln. L/R tauschen bestimmt
die Zuordnung des ersten Halbbilds. Frame sequential bildet vor der Bildratenwandlung
vollständige Paare: 120 Einzelbilder/s entsprechen 60 Stereobildpaaren/s. Ein
ungepaartes Schlussbild wird ausgelassen. Dafür ein Ausgabe-Layout wählen.

**HEIC/HEIF** wird in TransCora 1.2 als SDR-Bildeingabe gelesen,
einschließlich gekennzeichneter Stereo-HEIC und Spatial Photos. Die Stereo-Gruppe
bestimmt die L/R-Zuordnung; Tiefenkarten und Gainmaps werden nicht als zweites
Halbbild verwendet. Orientierung und Farbprofile werden berücksichtigt. Die
vorhandenen Bildziele und das Kontrollbild stehen auch dafür zur Verfügung.
MV-HEVC bleibt eine Eingabe zum Dekodieren; Version 1.2 enthält keinen zusätzlichen MV-HEVC-Encoder. HDR-Tonwertwandlung und HEIC-Ausgabe gehören nicht zum Umfang.

## Schnellstart

1. **Videos** oder **Bilder** öffnen und Dateien oder einen Ordner hinzufügen. Bei Bedarf **Unterordner mitverarbeiten** aktivieren.
2. Die gewünschten Dateien markieren. Änderungen gelten für die markierten Einträge; ohne Auswahl bilden sie die Vorgabe für neue Dateien.
3. Quelllayout und Ziel wählen. **L/R tauschen** korrigiert eine vertauschte Halbbildreihenfolge.
4. Größe und Ausgabeordner wählen. **Kontrollbild** zeigt das Ergebnis vor der Kodierung, wahlweise ans Fenster angepasst oder in einer verschiebbaren 1:1-Pixelansicht.
5. **Testen** prüft den Stapel; **Start** verarbeitet ihn. Fortschritt, Dauer und Quellbildrate erscheinen im Fenster.

Standardmäßig landen Ergebnisse im Ordner `output` neben dem Programm. Bei Ordnerstapeln bleiben relative Unterordner erhalten. Vorhandene Dateien erhalten einen nummerierten Alternativnamen. Ein fehlerhafter Eintrag hält die übrigen gültigen Dateien nicht auf. **Abbrechen** beendet die aktuelle Verarbeitung; bereits fertige Dateien bleiben erhalten.

Bei Videos zeigt der Status die geschätzte Restzeit für **Datei** und **Stapel**. Grundlage sind die verbleibende Videodauer und der bisherige, nach Videodauer gewichtete Verarbeitungsdurchschnitt. Unterschiedliche Auflösungen, Bildraten oder Codecs verhindern die Stapelschätzung nicht. Sie bleibt bei Dateiwechseln und verspäteten Fortschrittsmeldungen erhalten. Bei BD-3D zählt die gesamte Bearbeitungszeit einschließlich Ton und Multiplexing. Vor der ersten Fortschrittsmessung steht ein Strich.

Fotos und Videos verwenden dieselben Bereiche **Quelle**, **Ausgabe**, **Format** und **Speichern**. Unter **Ausgabegröße** stehen die Maße direkt beim Größenmenü. Videomaße beziehen sich auf das gesamte Ausgabebild; BD-3D und Dual zeigen die Maße je Halbbild. Bilder lassen sich proportional nach langer oder kurzer Seite skalieren.

**Erweitert** klappt zusätzliche Einstellungen im Fenster auf. **Standardeinstellungen** stellt die Vorgaben für neue Dateien wieder her; bestehende Einträge behalten ihre Einstellungen. Bei kleinen Fenstern scrollen die Einstellungen, während Dateiliste, Informationsfeld und Verarbeitungsschaltflächen Platz behalten. Den Ausgabeordner mit **Auswählen** festlegen.

Die aktuelle Datei bleibt beim Fortschritt sichtbar, auch wenn der Verarbeitungsschritt wechselt. Lange Dateinamen werden passend zur Fensterbreite in der Mitte gekürzt.

Ein Klick auf einen Spaltenkopf sortiert die Dateiliste auf- oder absteigend. Bildrate und Dauer werden numerisch sortiert; die sichtbare Reihenfolge gilt auch für den nächsten Verarbeitungslauf. Eingabe- und Ausgabeordner dürfen identisch sein. Beim rekursiven Import wird ein darunterliegender Ausgabe-Unterordner ausgelassen.

Fertige Aufträge zeigen **Bearbeitungszeit** hinter **Status**. **Fertige entfernen** neben **Standardeinstellungen** leert erfolgreiche Einträge aus der Liste. Entf markiert anschließend den nächsten sichtbaren Eintrag, am Listenende den vorherigen.

Erfolgreiche Ausgaben stehen in **TransCora-Journal.json** im Ausgabeordner. Unveränderte Quellen, Einstellungen und Ergebnisdateien werden beim erneuten Hinzufügen wiedererkannt. Entfernen aus der Liste erhält das Journal; Löschen der Journaldatei setzt den gespeicherten Verlauf zurück. Alte Ausgaben ohne Nachweis werden nicht übernommen.

Während eines Stapels wird **Start** zu **Nach Datei pausieren**. Erneutes Klicken hebt den Wunsch auf. Die aktuelle Datei wird fertiggestellt, danach wartet der Stapel; **Fortsetzen** setzt ihn fort. **Abbrechen** bleibt erreichbar. Bei Mono-Ausgabe das linke oder rechte Halbbild wählen.

**Nach dem Stapel** steht direkt über den Stapelbuttons bei Videos und Bildern. **Nichts tun**, **TransCora beenden** oder **Computer herunterfahren** wählen. Die Auswahl bleibt während des Laufs änderbar und wird nicht gespeichert. Eine Aktion erfolgt erst nach einem vollständig erfolgreichen Verarbeitungslauf mit gespeicherten Ergebnissen und Abschlussjournal; bei Fehlern, blockierten Dateien oder Abbruch bleibt TransCora geöffnet. Vor dem Herunterfahren erscheint ein abbrechbarer 30-Sekunden-Countdown. Das Betriebssystem kann das Herunterfahren wegen fehlender Berechtigungen oder anderer Anwendungen ablehnen.

## Videoausgaben

| Ziel | Verwendung |
| --- | --- |
| Full-SBS / Full-OU | Zwei vollständige Halbbilder nebeneinander oder übereinander |
| Half-SBS / Half-OU | Kompakte Stereoformate für passende Player und Bildschirme |
| Kreuzblick · Full-SBS R/L | Freies Betrachten: rechtes Halbbild links, linkes Halbbild rechts |
| Anaglyph | Stereo mit Farbbrille; 17 Verfahren aus AnaglyphBatch |
| Dual · L/R-Spuren | Zwei getrennte Videospuren im selben MP4 oder MKV; Maße je Halbbild |
| Mono | Gewähltes linkes oder rechtes Halbbild als gewöhnliches Video ausgeben |
| Layout beibehalten | Anordnung erhalten und neu kodieren, optional mit anderer Bildrate |
| Zeilenverschachtelt | Direkte Ausgabe für einen passenden Polfilter-Monitor |
| BD-3D | Blu-ray-3D-ISO oder AVC/MVC-M2TS: 1080p mit 23,976 fps oder 720p mit 50/59,94 fps je Halbbild |

**MP4 ist voreingestellt; MKV bleibt wählbar**, auch für Kreuzblick. MKV erhält die passende Stereo-Kennzeichnung. Kreuzblick-MP4 behält die R/L-Anordnung ohne irreführenden L/R-Marker. Die Player-Unterstützung unterscheidet sich. Die erste Ausgabe auf dem vorgesehenen Gerät prüfen.


Dual-Eingaben enthalten zwei gleich große Videospuren. `-dual` kennzeichnet sie für die automatische Erkennung; andernfalls das Quelllayout **Dual** ausdrücklich auswählen. Eindeutige Spurtitel Left/Right bestimmen die Zuordnung, sonst gilt erste Spur links, zweite rechts. Zeitlich abweichende Halbbilder führen zu einer Meldung statt einer unvollständigen Stereoausgabe. MP4 ist voreingestellt, MKV bleibt wählbar.

Für BD-3D und Dual zeigt das Kontrollbild beide Halbbilder als Parallelblick, Kreuzblick oder Rot/Cyan-Anaglyph. Die räumliche Tiefe prüfen. Bei umgekehrter Tiefe die Einstellung **L/R tauschen** ändern. Die Kontrollansicht verändert keine Ausgabeoptionen.

Das Menü für Dateinamenszusätze nennt die zugehörigen Player in Klammern: Kodi, Bino bzw. Bino/Stereoscopic Player. Die Klammern erscheinen nur im Menü. Kodi und Bino verwenden eigene Kennungen; zusammengesetzte Vorschläge wie `.3D.HTAB-tbh` entfallen. Bestehende Namen werden weiterhin erkannt.

### Auflösung und Kreuzblick

**Original**, **1080p**, **2160p** oder **Benutzerdefiniert** wählen. Automatisch erhält bei vollständigen Layouts die rekonstruierte Quellgröße und verwendet bei Half-Layouts 1080p. Frei eingegebene Breite und Höhe bezeichnen bei gepackten Layouts das **gesamte Ausgabebild**, bei Dual die Maße **je Halbbild**. Das Seitenverhältnis bleibt erhalten; falls nötig entstehen Ränder.

| Beispiel | Gesamtes Bild | Gespeicherte Pixel je Halbbild |
| --- | --- | --- |
| Kreuzblick, 1080p je Halbbild | 3840 × 1080 | 1920 × 1080 |
| Kreuzblick, benutzerdefiniert 1920 × 540 | 1920 × 540 | 960 × 540 |
| Half-SBS in UHD | 3840 × 2160 | 1920 × 2160 |
| Full-SBS mit UHD je Halbbild | 7680 × 2160 | 3840 × 2160 |

Kreuzblick bleibt in jeder Größe Full-SBS: Beide Bilder werden proportional verkleinert, nicht auf halbe Breite gestaucht. Eine größere Ausgabe kann fehlende Quelldetails nicht zurückholen.

### Bildrate, Qualität und Ton

Normalerweise bleibt die Bildrate unverändert. Mit **Zielbildrate wählen** lässt sich ein Wert eintragen, beispielsweise 23,976, 25, 30, 50, 59,94 oder 60 fps. Auflösung, Stereoformat und Bildrate lassen sich im selben Export ändern. Die Laufzeit bleibt erhalten; vollständige Stereobilder werden ausgelassen oder wiederholt, ohne künstliche Bewegungsinterpolation.

Zeitlich interlaced aufgenommene Videos werden progressiv ausgegeben, mit erhaltener Halbbildzeit: Aus 25 verschachtelten Vollbildern mit 50 Halbbildern werden beispielsweise 50 progressive Bilder pro Sekunde. Eine gewählte Zielbildrate kann diese Bildfolge anschließend anpassen.

Unter **Erweitert** lassen sich H.264 oder H.265 (MKV) und CRF-Qualität oder eine Zielbitrate einstellen. Anaglyphen bieten 4:4:4-Farbqualität und optional 4:2:0 für Player, die dies benötigen. Zeilenverschachtelte Videos verwenden 4:4:4, damit die Zeilen der Halbbilder getrennt bleiben.

**Tonoptionen** übernehmen alle Spuren, ausgewählte Spuren oder keinen Ton. Der Originalton lässt sich beibehalten, nach AAC wandeln oder auf Stereo heruntermischen. Bei BD-3D stehen die Tonoptionen und die Bitrate unter **Erweitert**, getrennt nach Video und Audio. BD-3D verwendet LPCM. Unter **Ausgabegröße je Halbbild** stehen 1080p/23,976, 720p/50 und 720p/59,94 zur Wahl. Die 720p-Modi bieten flüssigere Bewegung bei geeigneten Quellen, mit geringerer räumlicher Auflösung. Bildpaare werden bei Bedarf ausgelassen oder wiederholt, ohne Bewegungsinterpolation; Laufzeit und Ton bleiben erhalten (nur 24 → 23,976 wird um 0,1 % verlangsamt). Die gemeinsame AVC/MVC-Zielbitrate ist zwischen 20 und 40 Mbit/s wählbar, mit 40 Mbit/s als Werkseinstellung.

## Polfilter-Monitore

Bei Bildern oder Videos **Zeilenverschachtelt** wählen. Die native Monitorbreite und -höhe eintragen und das Halbbild für die erste Bildschirmzeile festlegen. Voreingestellt sind 1920 × 1080. Die Zeilen des linken und rechten Halbbilds wechseln sich ab.

Das Ergebnis bildschirmfüllend in exakt nativer Auflösung anzeigen, ohne Skalierung oder weitere Stereo-Umwandlung. Bei vertauschter Tiefe das Halbbild für die erste Zeile wechseln. Für Bilder empfiehlt sich verlustfreies PNG. Ein vorhandenes Half-OU-/abq-Bild mit 1920 × 1080 enthält bereits 1920 × 540 Pixel je Halbbild und lässt sich für einen Full-HD-Monitor direkt verschachteln.

## Bilder und MPO

Als Eingabe eignen sich JPEG/JPS, PNG/PNS, TIFF, BMP, WebP und MPO mit zwei Halbbildern. Die Umwandlung unterstützt SBS, Over/Under, Anaglyphen, einzelne Halbbilder und Zeilenverschachtelung. Als Ausgabeformate stehen JPEG, PNG, TIFF, AVIF, WebP Standard und WebP verlustfrei zur Wahl. Bildgrößen: Original, 1080p, 2160p, 2048 Pixel an der langen Seite sowie frei wählbare lange/kurze Seite.

Bei **1080p** und **2160p** bietet **Bildanpassung** die Auswahl **Proportional skalieren** (bisheriger Standard), **Mit schwarzen Balken auffüllen** oder **Bildfüllend zuschneiden**. Die beiden neuen Modi erzeugen exakt 1920 × 1080 beziehungsweise 3840 × 2160 Pixel (je Datei beim Teilen der Halbbilder). Beide Halbbilder erhalten in ihren Wiedergabeproportionen die gleichen Ränder oder einen mittigen Beschnitt, bevor sie zusammengesetzt werden. Das Kontrollbild verwendet dieselbe Anpassung und dieselben Exporteinstellungen.

**MPO verlustfrei teilen** speichert die beiden Original-JPEGs als `_l.jpg` und `_r.jpg`, ohne Neukodierung. Auch die zusätzlichen Füllbytes von Fujifilm-Kameras werden berücksichtigt. Bildanaglyphen bieten neben den 17 Videoverfahren **CIELAB Least Squares**. JPEG verwendet normalerweise Qualität 90 mit 4:4:4, optional 95. AVIF verwendet fest Qualität 60 mit 4:4:4. WebP Standard verwendet Googles Qualität 75 und Methode 4 mit verlustfreier Transparenz.

Bei Bildwandlungen werden Orientierung und Farbprofile angewendet. Die optionale Metadatenübernahme erhält Aufnahmezeiten und passende EXIF/XMP/IPTC-Felder. PNG, TIFF, WebP und AVIF können beim Beibehalten des Layouts Transparenz erhalten.

## Quellen, Listen und Voreinstellungen

Gepacktes Full-/Half-SBS und Full-/Half-OU werden unterstützt. Die automatische Erkennung nutzt Stereo-Metadaten oder eindeutige Dateikürzel. Bei uneindeutigen Quellen das Layout manuell wählen. Übliche Player-Kürzel sind `-lr`, `-rl`, `-lrh`, `-rlh`, `-ab`, `-ba`, `-abq` und `-baq`.

Windows liest außerdem unverschlüsseltes MVC/Blu-ray 3D und SDR-MV-HEVC. Bei einer Blu-ray-ISO wird die Haupt-Stereo-Playlist gewählt. Das Programm entfernt keinen Kopierschutz. HDR-Wandlung, animierte/mehrseitige Bilder und die Wandlung von 16-Bit-Bildern gehören nicht zu Version 1.2.

Zum späteren Fortsetzen eines Stapels mit seinen Einstellungen je Datei **Listen** speichern. Listen enthalten Pfade und Einstellungen, nicht die Medien selbst. **Voreinstellungen** speichern wiederverwendbare Wandlungsoptionen. Sprache und gewählte Ordner werden lokal gemerkt.

Tastatur: **Strg+O** fügt Dateien hinzu; **Strg+A** markiert die Liste; **Strg+Klick** einzelne Einträge; **Umschalt+Klick** einen Bereich; **Entf** entfernt markierte Einträge; **Esc** bricht die aktive Verarbeitung ab. Unter macOS gilt **Command** zum Öffnen, Markieren aller Dateien und zur Einzelauswahl.

## Portable Pakete und Quellcode

Ein Paket unter [Releases](https://github.com/muelli1975/TransCora/releases/latest) herunterladen und das komplette Archiv in einen beschreibbaren Ordner entpacken.

| System | Paket | Start |
| --- | --- | --- |
| Windows x64 | [TransCora_1.2_Windows_x64.zip](https://github.com/muelli1975/TransCora/releases/download/v1.2/TransCora_1.2_Windows_x64.zip) | `TransCora.exe` |
| Linux x64 | [TransCora_1.2_Linux_x64.tar.gz](https://github.com/muelli1975/TransCora/releases/download/v1.2/TransCora_1.2_Linux_x64.tar.gz) | `./TransCora` |
| macOS Apple Silicon | [TransCora_1.2_macOS_AppleSilicon.tar.gz](https://github.com/muelli1975/TransCora/releases/download/v1.2/TransCora_1.2_macOS_AppleSilicon.tar.gz) | `TransCora.app` |
| macOS Intel | [TransCora_1.2_macOS_Intel.tar.gz](https://github.com/muelli1975/TransCora/releases/download/v1.2/TransCora_1.2_macOS_Intel.tar.gz) | `TransCora.app` |

Windows enthält Python, FFmpeg und die BD-3D-Werkzeuge. Linux und macOS enthalten die Programmlaufzeit und Bildwerkzeuge; **FFmpeg einschließlich ffprobe und System-Perl müssen separat installiert sein**. Unter Ubuntu/Debian: `sudo apt install ffmpeg perl`. Mit Homebrew unter macOS: `brew install ffmpeg@7`. Auf Intel-Macs lassen sich alternativ die Intel-Versionen von FFmpeg und ffprobe von [Evermeet](https://evermeet.cx/ffmpeg/) in `/usr/local/bin` installieren. Das macOS-Paket ist ad-hoc signiert und nicht notarisiert.

Den gesamten Programmordner zusammenhalten. Eine eigene Python-Installation ist für diese Pakete nicht nötig. BD-3D-Kodierung ist im Windows-Paket verfügbar. Das Linux-Paket enthält zusätzlich den MVC-Decoder; die macOS-Pakete unterstützen derzeit gepacktes Stereo und normale Videos, ohne MVC-Decoder.

Die Pakete enthalten den zugehörigen Programmquellcode. Bauanleitung: [BUILD.md](BUILD.md). Ausführliche Formathinweise: [technische Referenz](docs/TECHNICAL_REFERENCE.md).

## Lizenz

Copyright Christoph Müller. TransCora steht unter der MIT-Lizenz; mitgelieferte Fremdwerkzeuge behalten ihre eigenen Lizenzen. Siehe [LICENSE](LICENSE) und [THIRD_PARTY.md](THIRD_PARTY.md).
