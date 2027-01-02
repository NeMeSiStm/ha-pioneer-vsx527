# Pioneer VSX-527 für Home Assistant

<p><img src="custom_components/pioneer_vsx527/brand/icon.png" alt="AV-Receiver" width="88"></p>

Steuere die Hauptzone des Pioneer VSX-527 direkt im lokalen Netzwerk. Eine Media-Player-Entität bündelt Eingänge, Lautstärke, Stummschaltung und Ein/Aus. Änderungen per Fernbedienung werden alle zehn Sekunden über eine dauerhaft offene Verbindung abgefragt. Der VSX-527 lässt nur eine Steuerverbindung auf Port 8102 zu, andere Steuer-Apps können ihn deshalb nicht gleichzeitig nutzen. Für die Einrichtung ist kein YAML erforderlich.

> [!IMPORTANT]
> **Die Lautstärke ändert sich schrittweise.** Wenn du den Regler verschiebst, braucht der VSX-527 je nach Abstand zum Zielwert einige Sekunden. Das ist normal und gilt auch für Automationen.
>
> Von **20 auf 40** am Receiver sind es **20 einzelne Schritte**. Die Integration wartet zwischen den Befehlen mindestens 120 Millisekunden und prüft jeden Schritt. Plane für dieses Beispiel etwa **2,4 Sekunden** plus Zeit für die Statusabfrage und mögliche Verzögerungen ein.

## Installation über den Marketplace oder HACS

Im Home Assistant Marketplace unter **Einstellungen → Marketplace → Über Link hinzufügen** die Adresse `https://github.com/NeMeSiStm/ha-pioneer-vsx527` eintragen. **Installieren** wählen und den Receiver im Einrichtungsdialog hinzufügen. Nach einem Update Home Assistant neu starten.

Für Installationen mit separatem HACS

1. [Repository in HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NeMeSiStm&repository=ha-pioneer-vsx527&category=integration) oder in HACS über das Drei-Punkte-Menü **Benutzerdefinierte Repositories** wählen. Trage `https://github.com/NeMeSiStm/ha-pioneer-vsx527` ein und wähle den Typ **Integration**.
2. **Pioneer VSX-527** herunterladen und Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **Pioneer VSX-527** suchen. [Einrichtungsdialog öffnen](https://my.home-assistant.io/redirect/config_flow_start/?domain=pioneer_vsx527)
4. Die IPv4-Adresse des Receivers und TCP-Port `8102` eingeben. Eine DHCP-Reservierung hält die Adresse stabil.

## Bedienung

### Fernbedienung und Eingänge

Öffne unter **Einstellungen → Geräte & Dienste → Pioneer VSX-527** die Geräteseite. Unter **Steuerung** zeigt das Dropdown **Eingang** die aktive Quelle an. Dort kannst du auch den Eingang wechseln, die Lautstärke regeln und die Klangtasten bedienen.

Unter **Konfiguration** kannst du für jeden der 14 Eingänge einen eindeutigen Namen mit bis zu 40 Zeichen speichern. Trägst du etwa bei DVD den Namen „Konsole“ ein, erscheint „Konsole“ im Dropdown. Um den Namen zurückzusetzen, trägst du wieder DVD ein. Die Bezeichnungen werden in Home Assistant gespeichert. Die ursprünglichen Eingangsnamen bleiben für `media_player.select_source` gültig.

### Klangtasten

Die drei Tasten entsprechen den Modusgruppen der [Pioneer ControlApp](https://jpn.pioneer/ja/support/soft/iapp_controlapp/en.html). Am VSX-527 wurden folgende Wechsel am Frontdisplay beobachtet.

| Taste | Befehl | Beobachtete Anzeige |
| --- | --- | --- |
| Advanced Surround | `0100SR` | Game |
| Standard / ALC | `0010SR` | Music |
| Auto / Direct | `0005SR` | Direct |

Erneutes Drücken kann innerhalb der Gruppe weiterschalten. Welche Modi verfügbar sind, hängt vom Audiosignal ab. Der Receiver zeigt den aktiven Modus am Frontdisplay an. Über das Netzwerk lässt sich dieser nicht zuverlässig auslesen. Die Tasten stehen auch für Automationen als `button`-Entitäten bereit.

### Weitere Fernbedienungsbefehle

Die Fernbedienungsentität unterstützt `remote.send_command` mit einem einzelnen Schlüssel aus dem Attribut `vsx527_keys`. Die Integration prüft den aktuellen Eingang vor dem Senden. Die zusätzlichen Befehle für Navigation, Wiedergabe, Tuner und Adapter aus dem [Pioneer-Protokoll](https://github.com/crowbarz/aiopioneer) sind für den VSX-527 **nicht am Gerät verifiziert**.

### Lautstärke

Öffne den Media Player und wähle bei eingeschaltetem Receiver die Quelle aus. Zum Testen zuerst einen Schritt leiser stellen. Ab Version 1.0.1 entsprechen 50 % dem Anzeigewert 40 auf der Skala von 0 bis 80. Prüfe feste Prozentwerte in bestehenden Automationen nach dem Update.

Beim Test am VSX-527 blieb die Lautstärke nach dem direkten Netzwerkbefehl `079VL` unverändert. Der Receiver antwortete mit `R`. Deshalb verwendet der Regler die Befehle `VU` (lauter) und `VD` (leiser). Bleibt die Bestätigung aus, liest die Integration die Lautstärke erneut und stoppt bei einer unerwarteten Antwort.

Die [optionale Dashboard-Karte](examples/dashboard.yaml) kombiniert Quellenwahl, Lautstärketasten und Schieberegler. Kopiere sie in eine manuelle Karte und passe die Entitäts-ID an. Bei älteren Frontends kannst du die Standardkarte „Mediensteuerung“ verwenden.

### Automationen

Beispiel für **Entwicklerwerkzeuge → Aktionen**

```yaml
action: media_player.select_source
target:
  entity_id: media_player.pioneer_vsx_527
data:
  source: TV
```

Die Quellenliste verwendet feste Pioneer-Codes. Einige Eingänge erfordern Zubehör oder verfügbare Netzwerkdienste. AirPlay wird am sendenden Gerät gestartet.

## Wenn der Status nicht stimmt

- Schließe andere Steuer-Apps und vermeide eine parallele Einrichtung desselben Geräts über die eingebaute Pioneer-Integration.
- Alle Entitäten teilen sich eine Statusabfrage. Wenn nach einer erfolgreichen Abfrage eine einzelne Verbindung scheitert, bleibt der letzte Stand bis zur nächsten Abfrage sichtbar. Bei einem zweiten Ausfall meldet die Integration den Receiver als nicht verfügbar.
- War der Receiver ganz aus dem Netz, wartet die Integration nach seiner Rückkehr 45 Sekunden mit der Verbindung. So lange erscheint er als nicht verfügbar. Verbindungen während des Hochfahrens stehen im Verdacht, den Netzwerkteil so zu stören, dass er Abfragen beantwortet, aber alle Befehle ignoriert. Tritt das auf, hilft Aus- und Einschalten über die Fernbedienung oder kurzes Trennen vom Strom.
- Prüfe bei Bedarf **Home Menu → Network Standby → ON** am Receiver. Die Erreichbarkeit im Standby hängt von der Firmware und den Geräteeinstellungen ab.
- Meldet das Netzwerk Standby, obwohl das Frontdisplay aktiv ist, prüfe die IP-Adresse und starte den Receiver neu. Im Standby fragt die Integration nur den Betriebszustand ab.
- Bei einer fehlenden Bestätigung wird eine Fehlermeldung angezeigt. Lautstärkeschritte werden nicht automatisch wiederholt.

## Entwicklung

`python -m unittest discover -s tests -v` startet die Protokolltests mit einem lokalen TCP-Simulator. Er prüft auch fragmentierte Antworten, nicht lesbare Daten, Verbindungsabbrüche und ausbleibende Bestätigungen. Diese Tests ersetzen keinen vollständigen Test der Eingänge und der Lautstärkeskala an der Hardware.

Referenzen zu [Pioneer-Befehlen](https://github.com/home-assistant/core/blob/dev/homeassistant/components/pioneer/media_player.py), [Eingangscodes](https://www.home-assistant.io/integrations/pioneer/) und [Dashboard-Funktionen](https://www.home-assistant.io/dashboards/features/).

Unabhängige Community-Integration für den Pioneer VSX-527.
