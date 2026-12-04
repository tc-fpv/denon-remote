# Denon Remote

Home Assistant custom integration that controls a Denon AVR over its telnet interface (port 23).

## Features

- Config flow: enter the receiver's IP address and port in the UI, with a connection test.
- Per-channel level sliders (FL, FR, C, SW, SL, SR, ±12 dB in 0.5 dB steps) and a balance slider.
  Channels the receiver does not use in the current surround mode are shown as unavailable.
- Surround mode selector.
- Power, volume, mute and input source.
- Transport buttons (play, pause, stop, next, previous) for network and USB sources.
- Eco mode, tone control (bass, treble), Dynamic EQ, Dynamic volume, Reference level, MultEQ,
  Dynamic range compression, LFE level, Cinema EQ and Subwoofer output.
- Services:
  - `denon_remote.command`: send a raw command and get the reply lines back.
  - `denon_remote.set_channel_level`: set one channel in dB.
  - `denon_remote.set_balance`: set front left/right balance in dB.

The option lists for selects (inputs, MultEQ modes and so on) come from the general Denon
protocol and may not match every model.

## Dashboard card

The integration ships a card and loads it automatically. Add it to a dashboard with:

```yaml
type: custom:denon-remote-card
prefix: office_denon_192_168_0_46_   # the part of the entity IDs before "balance", "volume", etc.
title: Denon AVR                     # optional
```

## Install with HACS (private repository)

1. In HACS, open the menu (top right) and choose **Custom repositories**.
2. Add `https://github.com/tc-fpv/denon-remote` with category **Integration**.
3. Download **Denon Remote** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → Denon Remote** and enter the
   receiver's IP address (port 23).

## Test without a receiver

`tools/mock_denon.py` is a fake receiver with a web page that previews the card
(`py tools/mock_denon.py`, then open http://localhost:8080). Its **Live device** toggle forwards
the page's controls to a real receiver (`--live-host`). `tools/test_integration.py` runs the
integration's client against the mock.
