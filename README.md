# Pioneer VSX-527 für Home Assistant

<p><img src="custom_components/pioneer_vsx527/brand/icon.png" alt="AV-Receiver" width="88"></p>

Steuere die Hauptzone des Pioneer VSX-527 direkt im lokalen Netzwerk. Eine Media-Player-Entität bündelt Eingänge, Lautstärke, Stummschaltung und Ein/Aus. Änderungen per Fernbedienung werden alle zehn Sekunden abgefragt. Für die Einrichtung ist kein YAML erforderlich.

## Installation über HACS

1. [Repository in HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NeMeSiStm&repository=ha-pioneer-vsx527&category=integration) oder in HACS über das Drei-Punkte-Menü **Benutzerdefinierte Repositories** wählen. Trage `https://github.com/NeMeSiStm/ha-pioneer-vsx527` ein und wähle den Typ **Integration**.
2. **Pioneer VSX-527** herunterladen und Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **Pioneer VSX-527** suchen. [Einrichtungsdialog öffnen](https://my.home-assistant.io/redirect/config_flow_start/?domain=pioneer_vsx527)
4. Die IPv4-Adresse des Receivers und TCP-Port `8102` eingeben. Eine DHCP-Reservierung hält die Adresse stabil.

## Bedienung

Öffne den Media Player und wähle bei eingeschaltetem Receiver die Quelle aus. Zum Testen zuerst einen Schritt leiser stellen. Der Regler verwendet die Pioneer-Protokollskala 0–185. Die Prozentanzeige in Home Assistant entspricht daher nicht unbedingt der Zahl am Gerät. Akzeptiert die Firmware keine absoluten Werte, nutze die Einzelschritte `media_player.volume_down` und `media_player.volume_up`.

Die [optionale Dashboard-Karte](examples/dashboard.yaml) kombiniert Quellenwahl, Lautstärketasten und Schieberegler. Kopiere sie in eine manuelle Karte und passe die Entitäts-ID an. Bei älteren Frontends kannst du die Standardkarte „Mediensteuerung“ verwenden.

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
- Prüfe bei Bedarf **Home Menu → Network Standby → ON** am Receiver. Die Erreichbarkeit im Standby hängt von der Firmware und den Geräteeinstellungen ab.
- Meldet das Netzwerk Standby, obwohl das Frontdisplay aktiv ist, prüfe die IP-Adresse und starte den Receiver neu. Im Standby fragt die Integration nur den Betriebszustand ab.
- Bei einer fehlenden Bestätigung wird eine Fehlermeldung angezeigt. Lautstärkeschritte werden nicht automatisch wiederholt.

## Entwicklung

`python -m unittest discover -s tests -v` startet die Protokolltests mit einem lokalen TCP-Simulator. Er prüft auch fragmentierte Antworten, nicht lesbare Daten, Verbindungsabbrüche und ausbleibende Bestätigungen. Diese Tests ersetzen keinen vollständigen Test der Eingänge und der Lautstärkeskala an der Hardware.

Referenzen zu [Pioneer-Befehlen](https://github.com/home-assistant/core/blob/dev/homeassistant/components/pioneer/media_player.py), [Eingangscodes](https://www.home-assistant.io/integrations/pioneer/) und [Dashboard-Funktionen](https://www.home-assistant.io/dashboards/features/).

Unabhängige Community-Integration für den Pioneer VSX-527.
