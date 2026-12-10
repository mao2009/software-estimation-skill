# Angebot - CSV-Export der Rechnungsliste

| Feld | Wert |
|---|---|
| Angebotsnummer | EST-2026-001-DE |
| Datum | 2026-12-10 |
| Währung | EUR |
| Gültigkeit | 30 Tage |

## 1. Umfang

CSV-Export der gefilterten Rechnungsliste, einschließlich Datumsfilter, Excel-kompatible Kodierung und Prüfung des bestehenden Schutzes durch die Finanzrolle.

| ID | Angeforderte Leistung | Enthalten |
|---|---|---|
| REQ-001 | CSV-Export der gefilterten Rechnungsliste | Ja |
| REQ-002 | Datumsfilter, beide Grenzen einschließlich | Ja |
| REQ-003 | Excel-kompatible Kodierung | Ja, vorbehaltlich Bestätigung |
| REQ-004 | Finanzrolle und Protokollierung | Ja - bestehendes Verhalten geprüft, keine Neuimplementierung |

## 2. Nicht enthalten

| ID | Leistung | Grund |
|---|---|---|
| EX-001 | Formatiertes XLSX mit Formeln | Angefragt ist CSV; XLSX ist eine separate Funktion |
| EX-002 | Geplante oder per E-Mail versendete Exporte | Nicht angefragt |

## 3. Annahmen

| ID | Annahme | Auswirkung, falls nicht zutreffend |
|---|---|---|
| ASM-001 | Der vorhandene CSV-Writer ist wiederverwendbar | Etwa 4 zusätzliche Stunden |
| ASM-002 | Testdaten für Rechnungen sind vorhanden | Etwa 3 zusätzliche Stunden |
| ASM-003 | Die Finanzrollen-Prüfung gilt bereits für die Route | Etwa 2 zusätzliche Stunden |

## 4. Aufwand

| Gruppe | Stunden |
|---|---|
| Analyse und Design | 18,50 |
| Entwicklung | 10,00 |
| Qualitätssicherung und Verifikation | 17,00 |
| Dokumentation und Umgebung | 2,00 |
| **Gesamtaufwand** | **47,50** |

Der Aufwand ist in Personen-Stunden Engineering-Aufwand angegeben und auf 0,25 Stunden aufgerundet. Die Aufwandssumme enthält 5,50 Stunden Puffer für die identifizierten Risiken.

## 5. Preis

| Position | Betrag |
|---|---|
| Stundensatz | 110,00 EUR |
| Abrechnungsstunden | 47,50 |
| Zwischensumme | 5.225,00 EUR |
| Umsatzsteuer (19 %) | 992,75 EUR |
| **Gesamt** | **6.217,75 EUR** |

## 6. Wartungsklassifikation

Die Anfrage fügt neues Verhalten hinzu und ist daher eine kostenpflichtige Erweiterung, keine vom Wartungsvertrag abgedeckte Arbeit.

| Position | Wert |
|---|---|
| Anfrageart | Erweiterung |
| Klassifikation | Kostenpflichtig |
| Enthaltene Stunden | 0,00 |
| Abrechenbare Stunden | 47,50 |

## 7. Zu bestätigen

| ID | Frage | Auswirkung |
|---|---|---|
| Q-001 | Welche Excel-Version wird verwendet, und genügt CSV mit UTF-8-BOM? | Bis zu 4 Stunden Änderung oder Wechsel zu XLSX |
| Q-002 | Welche delegierten Finanzrollen dürfen exportieren? | Ändert Berechtigungsmatrix und Tests |

## 8. Hinweise

- Das Angebot gilt für den beschriebenen Umfang unter den genannten Annahmen.
- Neue Anforderungen oder wesentliche Änderungen werden separat angeboten.
- Ungeklärte Punkte sind als offen markiert und werden nicht mit null bewertet.
