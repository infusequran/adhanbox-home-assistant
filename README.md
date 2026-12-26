# Adhan Box for Home Assistant (beta)

Brings your Infuse Quran **Adhan Box** into Home Assistant, over your Wi-Fi: no computer, no cloud, no account.
Home Assistant finds the box by itself, then follows it live.

> 🇫🇷 Version française plus bas.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=infusequran&repository=adhanbox-home-assistant&category=integration)

## What you get

| Entity | What it is |
| --- | --- |
| `binary_sensor.adhan_box_adhan` | **On while the adhan plays.** The trigger for everything else. |
| `sensor.adhan_box_fajr` … `_isha` | Today's five prayer times (from your mosque on Mawaqit, or the box's calculation). |
| `sensor.adhan_box_next_prayer` | The next prayer (Fajr, Dhuhr…). |
| `sensor.adhan_box_next_prayer_time` | When it is. |
| `sensor.adhan_box_hijri_date` | The Hijri date the box shows. |
| `sensor.adhan_box_playing` | What the box plays: `none`, `adhan`, `quran`, `dua`… with the surah, the verse and its text as attributes. |

And two events, for automations: `adhanbox_adhan_started` and `adhanbox_adhan_ended`
(data: `box_id`, `title`, `prayer`, `prayer_name`).

Updates are pushed: the box answers the moment something changes (no polling every few seconds).

## Install

Needs an Adhan Box with service **0.8.0** or newer (it announces itself on the Wi-Fi).

**With HACS:** the button above (or HACS → ⋮ → *Custom repositories* → this repository's address, type
*Integration*) → install *Adhan Box* → restart Home Assistant.

**By hand:** copy `custom_components/adhanbox` into your Home Assistant's `config/custom_components/`, restart.

Then *Settings → Devices & services*: the Adhan Box shows up under *Discovered*; press *Add*. If it doesn't
(Home Assistant on another network, mDNS blocked), *Add integration → Adhan Box* and type its IP address.

## Pause the TV during the adhan

Import the blueprint: *Settings → Automations → Blueprints → Import* →
`https://github.com/infusequran/adhanbox-home-assistant/blob/main/blueprints/automation/adhanbox/pause_media_during_adhan.yaml`

Pick the Adhan sensor and your players. When the adhan starts, **only the players that are playing** are paused,
and they resume at the end. A film you had already paused (you left the room) stays paused.

The player must report *playing* / *paused*: Google Cast, Android TV / Google TV, Plex, Kodi, Jellyfin, Sonos do.
LG webOS and Samsung's integrations only report *on* / *off*, so they can't tell a paused film from a playing one.

## Ideas

- Dim the lights when the adhan starts (`binary_sensor.adhan_box_adhan` → on), bring them back after.
- A notification 10 minutes before each prayer (`sensor.adhan_box_next_prayer_time`, a template trigger).
- Show the verse the box recites on a dashboard (`sensor.adhan_box_playing`, attribute `verse_fr`).

## Beta

Read-only for now: Home Assistant sees the box, it doesn't control it yet (play a surah, volume…), as those
commands need the phone pairing. Tell us what you'd like it to do.

---

# Adhan Box pour Home Assistant (bêta)

Votre **Adhan Box** Infuse Quran dans Home Assistant, par le Wi-Fi : sans ordinateur, sans cloud, sans compte.
Home Assistant la trouve tout seul, puis la suit en direct.

**Ce que vous obtenez :** un capteur *Adhan* (allumé pendant l'adhan), les cinq horaires du jour, la prochaine prière
et son heure, la date hégirienne, ce que joue la box (Coran, sourate, verset et son texte, invocation…), et les
événements `adhanbox_adhan_started` / `adhanbox_adhan_ended`.

**Installer :** il faut une Adhan Box avec le service **0.8.0** ou plus récent. Le bouton *Open in HACS* en haut, ou HACS → ⋮ → *Dépôts personnalisés* →
l'adresse de ce dépôt, type *Intégration* → installer *Adhan Box* → redémarrer Home Assistant. Ou à la main : copier
`custom_components/adhanbox` dans `config/custom_components/`, puis redémarrer. Ensuite *Paramètres → Appareils et
services* : la box apparaît dans *Découvert*, appuyez sur *Ajouter* (sinon *Ajouter une intégration → Adhan Box* et
son adresse IP).

**Mettre la TV en pause pendant l'adhan :** importez le blueprint ci-dessus, choisissez le capteur Adhan et vos
lecteurs. Seuls les lecteurs **en lecture** sont mis en pause, puis relancés à la fin ; un film déjà en pause reste en
pause. Le lecteur doit indiquer *lecture* / *pause* (Google Cast, Android TV, Plex, Kodi, Jellyfin, Sonos) :
les intégrations LG webOS et Samsung n'indiquent qu'*allumé* / *éteint*.

**Bêta :** en lecture seule pour l'instant (Home Assistant voit la box mais ne la commande pas encore).
