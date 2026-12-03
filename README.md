# Sunshare Bridge

Live-Daten, Verlauf und Nulleinspeisung für **Sunshare-Mikro-Wechselrichter mit Batterie** (iShareCloud-App,
`com.sunshare.cloud`) – als Docker-Container mit Web-UI und MQTT/Home-Assistant-Anbindung.

> **Inoffizielles Projekt.** Nicht mit Sunshare/Sunsharetek verbunden. Es nutzt Schnittstellen, die per Reverse
> Engineering am **eigenen Gerät** ermittelt wurden und sich jederzeit ändern können. Nutzung auf eigene
> Verantwortung, ohne Gewähr – der Regler schreibt Werte an dein Gerät. Siehe [Sicherheit](#sicherheit).

**In English (short):** A self-hosted bridge for Sunshare micro-inverters with battery. It reads live data either from
the cloud API or by transparently proxying the inverter's plain-HTTP telemetry push on your LAN, publishes it to MQTT
with Home Assistant discovery, keeps a long-term history (SQLite), offers a web UI (telemetry, power-flow charts, raw
log, controller/parameters) and an optional zero-feed-in controller. Use a dedicated *invited user* account so your
phone app stays logged in. The UI and docs are in German; the code and comments are in English.

## Funktionen

- **Live-Telemetrie** aus zwei Quellen (`DATA_SOURCE`): **`lan`** – das Gerät pusht alle ~3 s Klartext-HTTP an
  Sunshare, ein NAT-Eintrag im Router leitet das über die Bridge (die alles unverändert weiterreicht), oder
  **`cloud`** – Abfrage der (AES-verschlüsselten) Cloud-API.
- **MQTT + Home-Assistant-Discovery**: Sensoren erscheinen automatisch, inkl. Energiezähler fürs Energy-Dashboard.
- **Web-UI** (Port 8099, React-App und PWA): animiertes Energiefluss-Diagramm · Leistungsfluss-Charts (Live und bis
  30 Tage) · Historie pro Tag mit Prognose-Abgleich · Telemetrie & Erträge · Roh-Log der Geräte-Pushes · Regler & Batterie-Plan · Login, Hell/Dunkel, Deutsch/Englisch.
- **Langzeit-Verlauf**: ein Mittelwert pro Minute in SQLite, Aufbewahrung einstellbar.
- **Nulleinspeisung** (optional, standardmäßig aus): führt die Ausgangsleistung anhand eines Netzzählers nach, mit
  Batterie-Plan (tagsüber laden, nachts kontrolliert abgeben). Trockenlauf zum Ausprobieren.
- Abgeleitete Werte: Abgabe ins Hausnetz, Lade-Effizienz, „Ausgang gespeist aus Akku/PV/Netz“.

## Screenshots

**Dashboard** – Energiefluss mit einer Leitung pro Paar (hier: Solar lädt die Batterie, das Netz versorgt das Haus), Kacheln, Reglerstatus:

![Dashboard mit Energiefluss](https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/dashboard.png)

Der Fluss in Bewegung (die hellen Impulse laufen in Flussrichtung, Tempo und Dicke folgen der Leistung;
[als MP4](https://github.com/kurim/sunshare-bridge/blob/main/docs/img/dashboard.mp4)):

![Animiertes Dashboard](https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/dashboard.gif)

**Telemetrie** – Live-Leistungen, Batterie-SOC mit Schwellen, Erträge, Lade-Effizienz, „Ausgang gespeist aus …“:

![Telemetrie-Seite](https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/telemetry.png)

**Fluss** – Leistung, Netzzähler und Batterie-SOC, hier die letzten 24 Stunden:

![Leistungsfluss-Charts](https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/flow.png)

**Regler** – Nulleinspeisung, Parameter, Geräte-Grenzen, Plan-Vorschau und die `.env` (einklappbar, schreibgeschützt):

![Regler-Seite](https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/control.png)

**Handy / PWA** (hell):

<img src="https://raw.githubusercontent.com/kurim/sunshare-bridge/main/docs/img/mobile.png" alt="Übersicht auf dem Handy" width="320">

_Dashboard, Animation und Telemetrie sind Aufnahmen einer laufenden Bridge; Fluss, Regler und Handy zeigen Beispieldaten._

## Voraussetzungen

- Docker (Compose) auf einem Rechner im selben LAN wie der Wechselrichter. Ein MQTT-Broker (z. B. Mosquitto/Home
  Assistant) ist **optional** – ohne `MQTT_HOST` läuft die Bridge als reines Dashboard (Live-Ansicht, Verlauf,
  Telemetrie), nur ohne Home-Assistant-Discovery und ohne Regler (siehe unten).
- Für `DATA_SOURCE=lan`: ein Router, der Ziel-NAT pro Quell-IP kann (Anleitung für UniFi unten). Ohne Router-Eingriff
  geht `DATA_SOURCE=cloud`.
- Für den Regler: zusätzlich ein MQTT-Broker und ein Netzzähler, der dort veröffentlicht wird (positiv = Bezug) –
  das ist der einzige Weg, wie die Bridge an den Netzbezug kommt (das Gerät hat keinen eigenen Zähler). Mit
  `MQTT_PUBLISH=FALSE` liest die Bridge den Zähler trotzdem, veröffentlicht aber selbst nichts (keine
  Home-Assistant-Discovery, kein State-Topic) – für einen Broker, der nur zum Lesen da ist.

## Schnellstart

### 1. Account: eingeladenen Nutzer verwenden

Sunshare erlaubt **eine aktive Session pro Account**. Melde die Bridge deshalb **nicht mit deinem Haupt-Account** an,
sondern lege einen **zweiten Account** an und **lade ihn in der iShareCloud-App zu deinem Gerät ein**. Ein
eingeladener Nutzer-Account reicht der Bridge aus – die Handy-App mit dem Hauptaccount bleibt eingeloggt. (Mit dem
Haupt-Account würden sich Bridge und App gegenseitig rauswerfen.)

### 2. Gerät finden

```bash
cp .env.example .env
# SUNSHARE_USER_ACCOUNT / SUNSHARE_PASSWORD in .env eintragen (der eingeladene Account), dann:
python3 scripts/sunshare_login.py devices       # zeigt "id" und "sn" deines Geräts
```

Trag `id` als `SUNSHARE_DEVICE_ID` und `sn` als `SUNSHARE_DEVICE_SN` in die `.env` ein. `MQTT_HOST` (und ggf.
Benutzer/Passwort) nur setzen, wenn du Home-Assistant-Discovery und/oder den Regler willst – leer gelassen läuft
die Bridge als reines Dashboard. Alle Optionen stehen kommentiert in [`.env.example`](.env.example).

### 3. Starten

```bash
docker compose up -d
```

Web-UI: `http://<docker-host>:8099`. Mit gesetztem `MQTT_HOST` erscheint in Home Assistant unter MQTT das Gerät
**„Sunshare Inverter“**; ohne `MQTT_HOST` läuft die Bridge als reines Dashboard.

### 4. Datenquelle wählen

- **`cloud`** (`DATA_SOURCE=cloud`): funktioniert sofort, die Bridge fragt die Cloud alle 2 s ab. Liefert weder die
  Steckdosen-Leistung noch die „Real“-Werte noch die Abgabe ins Hausnetz (die Cloud-API hat diese Felder schlicht
  nicht) – die Web-UI blendet die entsprechenden Kacheln/Zeilen/Kurven dann aus, statt sie als „–“ anzuzeigen.
- **`lan`** (Default): braucht die [NAT-Regel](#unifi-nat-regel-für-lan-modus). Vorteil: die Werte kommen direkt vom
  Gerät, ohne Cloud-Abfrage, inklusive der oben genannten Zusatzfelder.

In beiden Fällen läuft ein Keepalive (`openRealTime`) gegen die Cloud – ohne ihn pusht das Gerät keine Live-Daten.

## Versionierung

CI baut bei jedem Push nach `main` das Image `ghcr.io/kurim/sunshare-bridge:latest` (aktueller Entwicklungsstand)
und veröffentlicht es. Ein Release entsteht durch einen Git-Tag im Format `vX.Y.Z`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Das baut zusätzlich `ghcr.io/kurim/sunshare-bridge:v1.0.0` (fest) und `ghcr.io/kurim/sunshare-bridge:stable` (zeigt
immer auf das jeweils neueste Release-Tag, nie auf `main`). `docker-compose.yml` verwendet standardmäßig `:latest`
(aktueller `main`-Stand); für einen ruhigeren Update-Rhythmus stattdessen `image: ghcr.io/kurim/sunshare-bridge:stable`
eintragen, oder mit `build: .` weiter lokal aus dem Quellcode bauen. Außerdem legt CI für den Tag ein GitHub-Release an,
dessen Text der passende Abschnitt `## [X.Y.Z]` aus [`CHANGELOG.md`](CHANGELOG.md) ist (fehlt der Abschnitt, schlägt der
Schritt fehl – also den Changelog-Eintrag vor dem Taggen anlegen; ein schon in der GitHub-Oberfläche angelegtes Release
bekommt nur den Text ersetzt). Nach einem Tag/neuen Release das Image ziehen:

```bash
docker compose pull && docker compose up -d
```

Ist das GHCR-Paket noch privat, einmalig in den Paket-Einstellungen auf GitHub auf öffentlich stellen (oder vorher
`docker login ghcr.io` mit einem Token, das `read:packages` hat). Die laufende Version steht auf der Login-Seite
und in der Kopfzeile der Web-UI; Änderungen je Release stehen in [`CHANGELOG.md`](CHANGELOG.md).

## Web-UI

`http://<docker-host>:8099/` (leitet nach `/app/`) – React-App, für das Handy gebaut und als **PWA**
installierbar (Manifest, Service Worker, Safe-Area-Layout, Hell/Dunkel nach Systemeinstellung).

| Seite | Inhalt |
|---|---|
| **Übersicht** `/app/` | Animiertes Energiefluss-Diagramm (Solar, Netz, Batterie, Zuhause; jeder Knoten hat drei Anschlüsse, eine Leitung pro Paar, und es leuchtet nur die Leitung, über die die Energie fließt – z. B. Solar → Batterie und Netz → Zuhause. Ein farbiger Kern mit hellen Leuchtimpulsen läuft in Flussrichtung, Tempo und Dicke folgen der Leistung; Knopf „Animation an/aus“ überstimmt die Systemeinstellung „Bewegung reduzieren“), Ladezustand mit Farbe, Leistungskacheln, Reglerstatus, Login-Fehler der Sunshare-Cloud |
| **Fluss** `/app/flow` | Charts für Leistung, Netzzähler und SOC: Live (mit Glättung), Heute/Gestern (echte Kalendertage) oder 6 h · 24 h · 7 T · 30 T aus dem Verlauf; Leistungskurven (PV, WR, Akku, Steckdose, Abgabe Hausnetz, Sollwert des Reglers) per Klick auf die Legende einzeln aus-/einblendbar (gemerkt); Tooltip per Maus/Touch, Lücken als Unterbrechung |
| **Historie** `/app/history` | Gespeicherte Tage monatsweise zur Auswahl (‹ › wechselt den Monat, darüber erreicht gegen erwartet für den Monat), jeder mit Ertrag und Symbol/Farbe gegenüber der pvnode-Prognose (✓ grün = erreicht, ±10 %; ↑ blau = übertroffen; ↓ rot = nicht erreicht; heute noch ohne Urteil). Pro Tag: Ertrag, gespeicherte Prognose mit Abweichung, Uhrzeit, zu der der Akku erstmals voll war (Schwelle „Akku voll ab“ `CHARGE_FULL_SOC`), Leistungs- und SOC-Verlauf sowie Prognose-Kurve mit erreichter Fläche. Die Tageswerte bleiben dauerhaft, die Verlaufskurven nur `HISTORY_RETENTION_DAYS` lang |
| **Telemetrie** `/app/telemetry` | Live-Leistungen, SOC mit Schwellen, Erträge und Zähler, Lade-Effizienz, „Ausgang gespeist aus …“ |
| **Regler** `/app/control` | Regler/Trockenlauf/Plan, Parameter, Plan-Vorschau, Geräte-Grenzen, `.env`-Ansicht |
| **Debug** `/app/debug` | Was der Regler gesehen und entschieden hat, zum Nachvollziehen von Kurven: jeder Zähler-Wert (mit PV/WR/Akku/SOC in dem Moment), jeder Regelschritt mit den Werten dahinter (Zähler, PV, „PV min.“, Deckel, Abweichung, Sollwert) und seiner Entscheidung, jeder Schreibzugriff, Phasenwechsel, Exportschutz, vom Gerät übernommener Ausgang, Failsafe und Einstellungsänderungen; Filter nach Art und Text, Pause, JSON-Download (nur im Speicher, letzte 3000 Einträge; Regelschritte und Schreibzugriffe nur bei aktivem Regler) |
| **Raw** `/app/raw` | Jeder Push des Geräts unverändert samt Antwort des Servers, Feldübersicht, Filter, Pause, JSON-Download (nur im Speicher, `RAW_LOG_SIZE`) |

**Desktop und Handy:** Auf dem Desktop liegt die Navigation (mit Icons) in der Kopfzeile und die Seiten nutzen die volle
Breite in zwei Spalten; auf dem Handy gibt es eine Leiste unten mit Icons über den Labels.

**Darstellung:** Hell, Dunkel oder Automatisch (folgt der Systemeinstellung, auch wenn sie sich zur Laufzeit ändert) –
Umschalter (Sonne/Mond/Halbkreis) oben rechts, die Wahl wird im Browser gemerkt und beim Laden ohne Aufblitzen angewendet;
die Farbe der Titelleiste der PWA folgt ihr.

**Sprachen:** Deutsch und Englisch, umschaltbar oben rechts (die Wahl wird im Browser gemerkt, Voreinstellung nach
Browser-Sprache). Eine weitere Sprache: `frontend/src/i18n/en.ts` nach `<code>.ts` kopieren, die Werte übersetzen und
die Sprache in `frontend/src/i18n/index.tsx` eintragen (`LANGUAGES`, plus Import in `CATALOGS`). Der Build prüft, dass
Schlüssel und `{Platzhalter}` vollständig sind. Auch die Texte der Bridge (Reglerphase, letzte Aktion, Geräte-Hinweise,
Fehler bei ungültigen Parametern, Login-Fehler, Gruppen der `.env`-Ansicht) werden übersetzt: die Bridge sendet Schlüssel und
Parameter (`app/messages.py`), die Oberfläche macht den Satz daraus; in Logs und API-Fehlern steht der englische Text.

**Als App installieren (PWA):** über HTTPS (z. B. Cloudflare Tunnel; Service Worker und Installation brauchen das). iPhone:
Safari → Teilen → „Zum Home-Bildschirm“, Android/Chrome: „App installieren“. Der Service Worker cached nur die App-Shell,
Daten kommen immer live von der Bridge. Ändert sich das Meta-Tag `apple-mobile-web-app-status-bar-style` oder das Manifest,
muss die App unter iOS einmal vom Home-Bildschirm entfernt und neu hinzugefügt werden (iOS liest es beim Hinzufügen).
Beim Start zeigt iOS ein **Startbild** (Sonne und Name, hell oder dunkel je nach Systemeinstellung) für alle gängigen iPhones und
iPads (`frontend/public/splash/`, erzeugt mit `python3 frontend/scripts/make-splash.py`, braucht Pillow; neue Geräte in der Liste
`DEVICES` ergänzen). Auch das liest iOS nur beim Hinzufügen zum Home-Bildschirm.
Die iOS-27-Beta weichzeichnet den oberen Rand installierter PWAs; die App legt dort auf dem iPhone einen 16 px hohen Streifen in
der Header-Farbe an und schiebt die Seite darunter (`#status-bar-tint`, Kniff aus einer Diskussion auf r/PWA).

Die Live-Verbindung wird geschlossen, solange die App im Hintergrund ist, und beim Zurückkehren wieder geöffnet.
Ohne `UI_USER`/`UI_PASSWORD` zeigt die App einen Hinweis, dass kein Login eingerichtet ist (siehe [Sicherheit](#sicherheit)).

Die Adressen der früheren Oberfläche (`/`, `/flow`, `/control`, `/raw`) leiten auf die entsprechenden Seiten der App weiter.

## Home Assistant

Nach dem Start werden per Discovery Sensoren angelegt (Auszug):

- Leistungen (W): `PV Power`, `PV1/PV2 Power`, `Inverter Output Power`, `Battery Power`,
  `Battery Charge/Discharge Power`, `Load Power`, `Off-Grid Socket Power`, `Feed-in to House Grid (derived)`,
  `Grid Power`; `Battery SOC` (%).
- **„Real“-Werte** (ungefilterte Rohwerte des Geräts): `PV Power (real)`, `Battery Power (real)`,
  `Inverter Output Power (real)`. `PV Power` liegt bei Schwachlicht unter der echten PV-Leistung (im Test ~15 %);
  siehe [`docs/DEVICE_NOTES.md`](docs/DEVICE_NOTES.md).
- Energie (kWh, `total_increasing`): `PV Energy Today/Lifetime` (vom Gerät), `PV Energy Today/Total (Bridge)`,
  `Battery Charge Energy`, `Battery Discharge Energy` (von der Bridge aus der Leistung integriert – das Gerät hat
  dafür keinen eigenen Zähler).

**Energy-Dashboard:** `PV Energy Today/Lifetime` bzw. `PV Energy Total (Bridge)` als *Energie der PV-Erzeugung*,
`Battery Charge/Discharge Energy` unter *Batteriesystem*, `Battery Charge/Discharge Power` als optionale
*Leistungsmessung* („Zwei Sensoren“).

### Home Assistant Add-on

Alternativ zu Docker Compose läuft die Bridge auch als Add-on mit **Ingress**: Unter *Einstellungen →
Add-ons → Add-on Store → Repositories* dieses Repository hinzufügen, „Sunshare Bridge“ installieren und
starten. Die UI öffnet sich dann über die HA-Seitenleiste (Ingress-Panel) – kein Port 8099 muss dafür
manuell freigegeben werden. Das Optionsformular des Add-ons ersetzt die `.env`-Datei; die Feldnamen
entsprechen 1:1 den Variablen aus [`.env.example`](.env.example).

**Port 80 bleibt trotzdem nötig und ist von Ingress unabhängig**: Er empfängt weiterhin nur den
Telemetrie-Push des Wechselrichters (Ziel der Router-NAT-Regel, siehe oben) – wie bei der
Docker-Compose-Variante darf er **nie** von außen erreichbar sein.

`UI_USER`/`UI_PASSWORD` gelten auch unter Ingress unverändert und werden weiterhin empfohlen (siehe
[Sicherheit](#sicherheit)) – Ingress ist nur der Transportweg, keine Authentifizierung.

**Sauberes Stoppen:** Die Bridge reagiert auf SIGTERM/SIGINT (Stopp-Knopf im Add-on bzw. `docker stop`) mit
einem geordneten Shutdown (Hintergrund-Loops abbrechen, Server schließen) und beendet sich mit Exit-Code 0 –
der Supervisor zeigt danach „Gestoppt“ statt „Fehler“.

## Nulleinspeisung und Batterie-Plan

Der Regler liest einen Netzzähler aus MQTT und stellt die Ausgangsleistung des Wechselrichters (`permPower`) so ein,
dass der Zähler ~0 W zeigt. Er ist **aus und im Trockenlauf**, bis du ihn im UI unter *Regler & Parameter* aktivierst
(echte Schreibzugriffe brauchen eine Bestätigung). Ohne konfigurierten Zähler bleibt er untätig.

1. Zähler konfigurieren: `METER_CONFIG_TOPIC` (Home-Assistant-Discovery-Topic des Zählers) **oder**
   `METER_STATE_TOPIC` (+ `METER_VALUE_PATH`), siehe `.env.example`.
2. Im UI zuerst **Trockenlauf** aktivieren und im Regelstatus prüfen, was der Regler tun würde.
3. **Batterie-Plan** (optional): tagsüber lädt die Batterie mit einer Reserve (`CHARGE_RESERVE_W`; ist „Netzlast
   abdecken“ an, ruht sie, siehe Punkt 4) bis `CHARGE_FULL_SOC`, danach wird PV durchgereicht – bis auf `CHARGE_TRICKLE_W` (Default 5 W), die auch bei vollem
   Akku für ihn zurückbleiben, damit der Standby-Verbrauch des Geräts ihn nicht bis zum nächsten Morgen leerzieht;
   nachts wird bis `NIGHT_MAX_W` abgegeben, solange der SOC über `NIGHT_MIN_SOC` liegt. Fällt der SOC auf oder unter
   `NIGHT_MIN_SOC` (Tiefentladeschutz), gibt der Regler auch tagsüber nichts ab: Die PV lädt dann erst den Akku, bis er
   wieder darüber liegt. **Prognose-Reserve** (braucht die pvnode-Prognose, siehe unten): Sagt sie für den Rest von heute
   + morgen weniger als `LOW_PV_KWH` (Default 1,5 kWh) voraus, gilt `LOW_PV_MIN_SOC` (Default 40 %) statt
   `NIGHT_MIN_SOC` als Untergrenze, nachts wie tagsüber – so bleibt bei trüben Tagen Reserve im Akku. `LOW_PV_KWH` = 0
   schaltet sie ab; ohne aktuelle Prognose (älter als 12 h) gilt `NIGHT_MIN_SOC`. Der Tages-Deckel wird aus dem
   niedrigsten PV-Wert der letzten 20 s berechnet, nicht aus dem aktuellen – so schlägt
   ein kurzer PV-Einbruch zwischen zwei Schreibvorgängen nicht als Akku-Entladung durch. „PV“ ist dabei das Angebot:
   die echte PV-Leistung (`pvPreal`, bei der Cloud PV1 + PV2, sonst `pvPow`) – nicht der gebuchte Wert `pvPow`, der bei
   nicht ladendem Akku nur die aktuelle Abgabe spiegelt. Alle Parameter sind im UI
   einstellbar; die `.env`-Werte (bzw. Add-on-Optionen) sind nur die Defaults. Was du im UI änderst, liegt in
   `data/settings.db`, gewinnt beim nächsten Start gegen die `.env` und bleibt bei Neustart und Update erhalten –
   gespeichert wird nur, was vom Default abweicht, alles Übrige folgt weiter der `.env`. „Standard (.env)“ im UI und
   Speichern setzt Werte auf den Default zurück. Das frühere `control.json` wird beim ersten Start übernommen und zu
   `control.json.migrated` umbenannt.
4. **Netzlast abdecken** (Schalter im UI, Alternative zur festen Ladereserve – **hat Vorrang**: solange er an ist,
   wird `CHARGE_RESERVE_W` nicht angewendet, die Batterie lädt tagsüber nur mit echtem PV-Überschuss, also praktisch
   gar nicht, solange das Haus mehr zieht, als der Wechselrichter liefern darf; die Ausgabe liegt dann knapp unter der
   PV, kurze PV-Einbrüche zwischen zwei Schreibvorgängen deckt der Akku): statt tagsüber immer
   `CHARGE_RESERVE_W` von der PV für die Batterie zurückzuhalten, deckt der Regler zuerst den Netzbezug des Hauses
   – die Ausgabe ist nicht auf PV minus Reserve gedeckelt, solange kein Export gemeldet wird. Erst wenn der
   Einspeise-Schutz (Punkt 5) tatsächlich eine Einspeisung sieht, wird genau dieser Überschuss von der Ausgabe
   abgezogen und geht so in die Batterie. Wirkt nur, solange der Batterie-Plan aktiv ist. Optional (Schalter
   „Erhaltungsladung bei Netzlast“, aus per Default): `CHARGE_TRICKLE_W` bleibt auch hier von der PV zurück, damit der
   Eigenverbrauch des Geräts nicht aus dem Akku kommt – sonst steht der Akku bei Ausgang = PV oft ein paar Watt im
   Plus.
5. **Einspeise-Schutz:** Meldet der Zähler eine Einspeisung (negativer Wert), hebt der Regler `CHARGE_RESERVE_W`
   sofort um genau diesen Betrag an (Obergrenze 2000 W), damit die nächste Runde mehr PV der Batterie statt der
   Ausgabe zuweist. Bleibt die Einspeisung danach aus, senkt der Regler die Anhebung träge wieder ab (alle 10 Minuten
   um 10 W) und nie unter den von dir eingestellten Wert – eine manuelle Änderung der Reserve im UI setzt diesen
   Basiswert neu. Zieht das Haus dagegen Strom aus dem Netz (Bezug über Zielwert + Totzone), gibt die Anhebung
   schneller nach: um den Bezug, höchstens einmal pro Minute – sonst würde ein einzelner großer Ausreißer (z. B. der
   Ausgang springt nach einer Änderung in der App) die PV stundenlang zurückhalten. Im Debug-Log als Eintrag
   „Exportschutz-Anhebung zurückgenommen“.
6. **Regel-Takt (`CONTROL_MIN_INTERVAL`, im UI einstellbar, 1-120 s):** Mindestabstand zwischen zwei Schreibzugriffen.
   Er sollte mindestens die Melde-Verzögerung deines Netzzählers abdecken (typisch 60-120 s), damit der Regler nie auf einen
   Messwert reagiert, der den letzten eigenen Schreibzugriff noch gar nicht widerspiegelt – das würde die Regelung
   aufschaukeln statt sie zu dämpfen. Kein eigener Wert bekannt → 60 s.
   **Reduzieren wartet nicht:** Liegt der Ausgang über dem, was das Haus zieht (Zähler unter dem Zielwert, z. B. weil ein
   großer Verbraucher ausgegangen ist), geht die Korrektur schon 20 s nach der letzten Schreibung raus – sofern seither
   ein neuer Zähler-Wert eingetroffen ist, denn ein älterer kann die Schreibung noch nicht zeigen. Erhöhen bleibt beim
   Mindestabstand. Im Debug-Log steht so ein Schritt als „ohne Wartezeit reduziert“.
7. **Failsafe (`CONTROL_FALLBACK_W`, im UI einstellbar):** Meldet der Zähler zu lange nichts (`CONTROL_METER_MAX_AGE`),
   setzt der Regler diesen Sollwert – als Obergrenze für die Grundlast deines Hauses, die du selbst für sicher hältst.
   Solange der Zähler wegbleibt, wird der Wert alle `CONTROL_METER_MAX_AGE` neu berechnet und nur bei Änderung
   geschrieben (nie schneller als `CONTROL_MIN_INTERVAL`), er folgt also dem Wechsel zwischen Tag und Nacht.
   Bei aktivem Batterie-Plan gilt zusätzlich dieselbe Phasen-Deckelung wie im laufenden Betrieb: tagsüber nie mehr als
   PV minus Ladereserve (kein Aus-dem-Akku-Abgeben während der Lade-Sperrfrist, auch wenn der Zähler ausfällt), ist
   die Batterie voll nie mehr als die aktuelle PV-Leistung, nachts der übliche Tiefentladeschutz/die Nacht-Deckelung
   (`NIGHT_MIN_SOC`/`NIGHT_MAX_W`). Ohne aktuellen SOC/PV-Wert (z. B. direkt nach dem Start) ist die Obergrenze 0.
8. **Adaptive Regelung** (Schalter im UI, aus per Default): passt `CONTROL_GAIN` selbst laufend an, statt den festen
   `.env`-Wert zu nutzen. Nach jeder Korrektur prüft der Regler, ob der nächste Messwert tatsächlich näher am Ziel
   lag – hat sich das Vorzeichen des Fehlers gedreht (übersteuert), wird die Verstärkung sofort gesenkt; hat sich der
   Fehler kaum verändert (zu träge), steigt sie leicht an. Bleibt zwischen 0,3 und 1,2, ausgehend von `CONTROL_GAIN`;
   beim Ausschalten geht sie sofort auf diesen konfigurierten Wert zurück. PV-/Batterie-Leistung eignen sich dafür
   *nicht* als Vorsteuerung – das Gerät hat keinen eigenen Zähler, PV sagt nichts über den Hausverbrauch zwischen zwei
   externen Zähler-Samples aus.
9. **Änderungen von außen:** Der Regler liest den Ausgangs-Sollwert des Geräts alle 5 Minuten zurück (nicht in den
   ersten 2 Minuten nach einem eigenen Schreibzugriff, nicht im Trockenlauf). Hast du ihn zwischenzeitlich in der
   offiziellen App geändert, übernimmt der Regler den Wert des Geräts als Ausgangslage und regelt von dort weiter –
   bei aktivem Regler bleibt dein App-Wert also nicht dauerhaft stehen, sondern wird bei Bedarf wieder überschrieben.
10. **„Wechselrichter am Limit“:** Liefert der Wechselrichter weniger als befohlen, während das Haus Netzstrom zieht,
    nimmt der Regler eine PV-/Akku-Grenze an und erhöht nicht weiter (Status „ok: … am Limit“). Das gilt nur
    5 Minuten: danach sendet er den Sollwert – aus der tatsächlichen Abgabe neu berechnet – erneut, falls das Gerät
    aus einem anderen Grund nichts abgibt. Wo PV oder Akku die Leistung liefern könnten (Akku über dem
    Entladestopp und nicht am Laden, oder PV allein reicht), ist eine Grenze unwahrscheinlich: dann gilt die
    Annahme nur 2 Minuten („wartet: Wechselrichter liefert … obwohl PV/Akku mehr hergeben könnten“). Lädt der
    Akku gerade, bleibt es bei 5 Minuten – das Gerät bedient dann zuerst den Akku.
    Der eingestellte Sollwert wird im Verlauf mitgeschrieben (Kurve „Sollwert“ im Leistungs-Chart, nur bei aktivem
    Regler ohne Trockenlauf); eine dauerhafte Lücke zur WR-Abgabe zeigt solche Fälle im Nachhinein.

## Wetter-Prognose (OpenWeatherMap)

Optional und rein informativ: eine grobe Solar-Einschätzung (Bewölkung, Regenwahrscheinlichkeit) für heute/morgen als
Kachel im Dashboard, aus OpenWeatherMaps kostenlosem 5-Tage-/3-Stunden-Forecast (kein bezahltes One-Call-Abo nötig).
Ändert nichts am Regler oder Batterie-Plan – ob du z. B. `NIGHT_MIN_SOC` vor einem bewölkten Tag hochsetzt, bleibt dir
überlassen. `OWM_API_KEY` (kostenloser Key von [openweathermap.org](https://openweathermap.org/api)), `OWM_LAT` und
`OWM_LON` setzen (`.env.example`); ohne `OWM_API_KEY` bleibt die Kachel einfach weg. `WEATHER_POLL_INTERVAL` (Default
1800 s) bestimmt, wie oft neu abgefragt wird – die Vorhersage selbst ändert sich bei OpenWeatherMap ohnehin nur alle
~3 Stunden.

## PV-Ertragsprognose (pvnode)

Optional und rein informativ: die erwartete PV-Erzeugung für heute und morgen (kWh, Spitzenleistung, Kurve in
15-Minuten-Schritten) als Karte im Dashboard, dazu „bisher“ (die von der Bridge gezählte Tagesenergie) und „noch
erwartet“; in der Kurve ist das bisher Erreichte als grüne Fläche eingeblendet. Die Prognose kommt von [pvnode](https://pvnode.com/de/product/forecasting) (API v2). Ändert nichts am
Regler oder Batterie-Plan.

1. Auf [pvnode.com/sites](https://pvnode.com/sites) eine Anlage anlegen (Dachflächen, Neigung, Leistung) und die
   **Site-ID** kopieren.
2. Unter [pvnode.com/api-keys](https://pvnode.com/api-keys) einen **API-Key** erzeugen.
3. `PVNODE_API_KEY` und `PVNODE_SITE_ID` setzen (`.env.example`, im Add-on unter „Konfiguration“); ohne beide bleibt
   die Karte einfach weg.

`PVNODE_POLL_INTERVAL` (Default 21600 s = 6 h, mindestens 600 s) bestimmt, wie oft die Bridge bei pvnode anfragt, und
`PVNODE_MONTHLY_LIMIT` (Default 250) das Monatslimit deines Tarifs. Als Richtwert (Stand der pvnode-Tarife, im
Kundenbereich nachsehen):

| Tarif | Anfragen/Monat (`PVNODE_MONTHLY_LIMIT`) | Updates der Prognose | sinnvolles `PVNODE_POLL_INTERVAL` |
|---|---|---|---|
| Free | 250 (Default) | 1 pro Tag | 21600 (Default, ≈ 120/Monat) |
| Light | 3000 | stündlich | 3600 (≈ 720/Monat) |
| Plus | 3000 | alle 10 min | 1800 (≈ 1440/Monat); 900 ist die Grenze (≈ 2880/Monat) |

Die Bridge zählt jede Anfrage (auch fehlgeschlagene) pro Monat mit und verteilt die verbleibenden über den Rest des
Monats: Ist das Intervall für das Limit zu kurz, wird sie von selbst langsamer, statt das Kontingent in wenigen Tagen
aufzubrauchen. Ist das Limit erreicht oder meldet pvnode „Limit erreicht“ (429), fragt sie erst im nächsten Monat
wieder. Ein zu hohes `PVNODE_MONTHLY_LIMIT` hebelt das aus. Die Bridge nutzt nur den Abruf per Site-ID (`GET /v2/forecast/{site_id}`), keine Inline-API und
keine Standort-API, läuft also mit jedem Tarif. Die letzte Antwort wird in `/data/pvforecast.json` gemerkt: ein
Neustart des Containers verbraucht keine Anfrage. Schlägt eine Anfrage fehl (falscher Key, Limit erreicht, pvnode
nicht erreichbar), bleibt die letzte Prognose sichtbar und die Karte nennt den Grund.

## Konfiguration

Alles über `.env` (Vorlage: [`.env.example`](.env.example)). Wichtigste Variablen:

| Variable | Bedeutung |
|---|---|
| `SUNSHARE_USER_ACCOUNT`, `SUNSHARE_PASSWORD` | Account der Bridge (eingeladener Nutzer empfohlen) |
| `SUNSHARE_USER_GUEST` | `TRUE` (Default): eingeladener Account, `NIGHT_MIN_SOC` setzt nur die Bridge um. `FALSE`: Haupt-Account, `NIGHT_MIN_SOC` wird zusätzlich als Entladestopp (`socMin`, max. 20 %) ins Gerät geschrieben und die Einspeise-Grenze `countryMaxPower` ist änderbar (Schreiben nur bei aktivem Regler ohne Trockenlauf) |
| `SUNSHARE_DEVICE_ID`, `SUNSHARE_DEVICE_SN` | aus `scripts/sunshare_login.py devices` |
| `MQTT_HOST`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`, `MQTT_BASE_TOPIC` | MQTT-Broker (Default-Port 1883, Topic `sunshare`); `MQTT_HOST` leer = reines Dashboard, kein Discovery, Regler bleibt untätig |
| `MQTT_PUBLISH` | `TRUE` (Default). `FALSE`: Broker wird weiter für den Regler (Zähler lesen) genutzt, die Bridge veröffentlicht aber selbst nichts (kein Discovery, kein State-Topic) |
| `DATA_SOURCE` | `lan` (Default) oder `cloud` |
| `HISTORY_RETENTION_DAYS` | Aufbewahrung des Verlaufs (Default 30) |
| `RAW_LOG_SIZE` | Größe des Roh-Log-Puffers (Default 500) |
| `METER_CONFIG_TOPIC` / `METER_STATE_TOPIC` / `METER_VALUE_PATH` | Netzzähler für den Regler |
| `CONTROL_*` | Regelparameter (Ziel, Totband, Verstärkung, Grenzen, Failsafe) |
| Batterie-Plan (`BATTERY_CAPACITY_WH`, `CHARGE_*`, `NIGHT_*`), `CONTROL_DEADBAND_W` (Totband, 5-100 W), `CONTROL_MIN_INTERVAL` (Regel-Takt, 1-120 s), `CONTROL_METER_MAX_AGE` (Zähler-Frische) und `CONTROL_FALLBACK_W` (Failsafe-Ausgabe) | Defaults, im UI überschreibbar |
| `OWM_API_KEY`, `OWM_LAT`, `OWM_LON` | Optionale Wetter-Prognose (siehe oben); leer = Kachel bleibt weg |
| `WEATHER_POLL_INTERVAL` | Abfrage-Intervall der Wetter-Prognose (Default 1800 s) |
| `PVNODE_API_KEY`, `PVNODE_SITE_ID` | Optionale PV-Ertragsprognose von pvnode (siehe oben); leer = Karte bleibt weg |
| `PVNODE_POLL_INTERVAL` | Abfrage-Intervall der pvnode-Prognose (Default 21600 s, mindestens 600 s) |
| `PVNODE_MONTHLY_LIMIT` | Anfragen pro Monat laut pvnode-Tarif (Default 250 = Free); die Bridge bleibt darunter |
| `TZ` | Zeitzone (Default `Europe/Berlin`) – bestimmt u. a. den Tageswechsel des PV-Tageszählers |
| `LOG_LEVEL` | `DEBUG`/`INFO` (Default)/`WARNING`/`ERROR` |

Persistente Daten liegen in `./data` (Energiezähler, Verlauf, Regler-Einstellungen in `settings.db`). Ändern sich `UI_PORT`/`LAN_PORT`,
müssen die Port-Zuordnungen in `docker-compose.yml` angepasst werden.

## UniFi-NAT-Regel für LAN-Modus

Der Wechselrichter sendet seine Telemetrie an `web.sunsharetek.com:80`. Ein NAT-Eintrag leitet **nur den Traffic der
Geräte-IP** auf den Container um; die Bridge reicht alles unverändert an den echten Host weiter, für die App und
Sunshare ändert sich nichts.

Wichtig: **nicht** die DNS-Auflösung fürs ganze Netz ändern – sonst landet auch der HTTPS-Traffic deines Handys auf
der Bridge, den sie nicht transparent durchreichen kann. Die Regel muss auf die **Quell-IP des Wechselrichters**
beschränkt sein.

**Vorbereitung:** Vergib dem Gerät eine feste IP (DHCP-Reservierung).

**SSH auf UDM/UDM-Pro/Cloud-Gateway, persistente `on_boot.d`-Regel** (überlebt Reboots/Firmware-Updates):

```bash
ssh root@<unifi-router-ip>
mkdir -p /data/on_boot.d
cat > /data/on_boot.d/10-sunshare-nat.sh <<'EOF'
#!/bin/sh
DEVICE_IP="192.168.1.50"    # feste IP des Wechselrichters
PROXY_IP="192.168.1.20"     # IP des Docker-Hosts mit der Bridge
iptables -t nat -C PREROUTING -s "$DEVICE_IP" -p tcp --dport 80 \
  -j DNAT --to-destination "$PROXY_IP:80" 2>/dev/null || \
iptables -t nat -A PREROUTING -s "$DEVICE_IP" -p tcp --dport 80 \
  -j DNAT --to-destination "$PROXY_IP:80"
EOF
chmod +x /data/on_boot.d/10-sunshare-nat.sh
sh /data/on_boot.d/10-sunshare-nat.sh   # einmal sofort anwenden
```

Liegen Geräte-IP und Docker-Host in unterschiedlichen VLANs/Subnetzen, zusätzlich eine `MASQUERADE`-Regel in
`POSTROUTING` einplanen. Andere Router: das Prinzip ist ein Ziel-NAT `Quell-IP des Geräts, TCP 80 → Docker-Host:80`.
Prüfen: `LOG_LEVEL=DEBUG` setzen und `docker compose logs -f` – eingehende Telemetrie sollte erscheinen, oder die
**Raw**-Seite der UI zeigt die Pushes.

## Sicherheit

- Die Web-UI kann (über den Regler) die Ausgangsleistung deines Geräts ändern. **Ohne** `UI_USER`/`UI_PASSWORD` hat
  sie **keine Authentifizierung** – dann nur im vertrauenswürdigen LAN betreiben. **Mit** beiden Variablen verlangt
  die gesamte UI und API (auch der Live-Stream) eine Anmeldung: ein Benutzer, Session-Cookie (`HttpOnly`,
  `SameSite=Strict`, `Secure` hinter https, 30 Tage), Sperre nach 5 Fehlversuchen, Schreibzugriffe mit fremdem
  `Origin` werden abgelehnt. Ein Passwortwechsel meldet alle Sitzungen ab.
- **Zugriff von unterwegs (z. B. Cloudflare Tunnel):** Den Tunnel nur auf den **UI-Port** (`http://sunshare-bridge:8099`
  bzw. `localhost:8099`) zeigen lassen, **nie** auf den LAN-Port 80. Vorher `UI_USER`/`UI_PASSWORD` setzen (langes
  Passwort). PWA-Installation und Service Worker brauchen https, das der Tunnel liefert. Die Live-Anzeige nutzt
  Server-Sent Events; Cloudflare reicht sie durch (die Bridge sendet alle 15 s einen Keepalive). Wer zusätzlich
  Cloudflare Access davorschaltet, bekommt eine zweite Hürde.
- Die Seite **Raw** zeigt die Geräte-Pushes inkl. Seriennummer. Vor dem Teilen von Screenshots oder Mitschnitten
  Seriennummer, Geräte-ID und IPs entfernen.
- Zugangsdaten gehören nur in die `.env` (steht in `.gitignore`), nie in Issues oder Logs.
- Der Telemetrie-Push des Geräts ist unverschlüsseltes HTTP; die Bridge verändert ihn nicht.
- **OTA-/Firmware-Endpunkte** (`app/sysOtaVersion/*`) der Sunshare-API nie gegen ein echtes Gerät testen
  (Brick-Risiko).

## Grenzen

- Nur an Geräten mit 2 PV-Eingängen, Batterie und Steckdosen-Ausgang getestet; andere Modelle können andere Felder
  liefern (siehe **Raw**-Seite).
- Der Wechselrichter sendet nur, solange die Bridge (oder die App) eine Real-Time-Session offenhält.
- Die Sunshare-Schnittstellen sind nicht dokumentiert und können sich ändern.

## Entwicklung

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest

# React-Oberfläche (Vite + TypeScript, Node ≥ 20): gebaut wird sie im Docker-Build (Multi-Stage), lokal so:
cd frontend && npm ci && npm run build    # Ausgabe: frontend/dist, wird unter /app/ ausgeliefert
npm run dev                               # Dev-Server, Proxy auf die Bridge (BRIDGE_URL, Default http://localhost:8099)
```

Architektur und Konventionen: [`CLAUDE.md`](CLAUDE.md). Gerätewissen (Endpunkte, Datenfelder, Beobachtungen):
[`docs/DEVICE_NOTES.md`](docs/DEVICE_NOTES.md). Beiträge sind willkommen – bitte keine echten Zugangsdaten,
Seriennummern oder unbereinigten Mitschnitte in Issues/PRs.

## Danksagung und Lizenz

Die Basis-Endpunkte und die Verschlüsselung stammen aus dem Reverse-Engineering von
[DelphiXE5/homeassistant-sunshare](https://github.com/DelphiXE5/homeassistant-sunshare) (eine fertige
Home-Assistant-Integration für dasselbe Gerät); die Erkenntnisse zu den Datenfeldern kamen aus eigenen Mitschnitten.

Lizenz: [MIT](LICENSE).
