"""Receiver settings exposed as entities (no Home Assistant imports, so it is testable alone).

Command formats and reply patterns were taken from the replies of a real receiver
(see tools/probe_results.txt). Option lists for the selects come from the general Denon
protocol and have not been verified on every model.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

# Input sources offered in the dropdown. Which ones exist depends on the model (unverified).
SOURCES = (
    "NET", "CD", "DVD", "BD", "TV", "SAT/CBL", "MPLAY", "GAME",
    "AUX1", "AUX2", "TUNER", "BT", "USB/IPOD", "PHONO",
)


@dataclass(frozen=True)
class Setting:
    key: str
    name: str
    platform: str  # "switch" | "select" | "number"
    query: str  # command that asks for the value
    pattern: str  # regex that matches the reply; group 1 is the raw value
    command: str  # set command, {value} is replaced by the raw value
    # switch
    on: str = "ON"
    off: str = "OFF"
    # select
    options: tuple[str, ...] = ()
    # number: native = sign * int(raw) + offset ; raw is zero-padded to `pad`
    min: float = 0
    max: float = 0
    step: float = 1
    unit: str | None = None
    sign: int = 1
    offset: float = 0
    pad: int = 0
    # misc
    config: bool = True  # shown under "configuration" in the HA UI
    refresh: bool = False  # re-poll the receiver right after changing


SETTINGS: tuple[Setting, ...] = (
    Setting("power", "Power", "switch", "PW?", r"PW(ON|STANDBY)", "PW{value}",
            on="ON", off="STANDBY", config=False, refresh=True),
    Setting("vol", "Volume", "number", "MV?", r"MV(\d+)", "MV{value}",
            min=0, max=98, step=1, pad=2, config=False),
    Setting("mute", "Mute", "switch", "MU?", r"MU(ON|OFF)", "MU{value}", config=False),
    Setting("input", "Input source", "select", "SI?", r"SI(.+)", "SI{value}",
            options=SOURCES, config=False),
    Setting("eco", "Eco mode", "select", "ECO?", r"ECO(.+)", "ECO{value}",
            options=("ON", "AUTO", "OFF")),
    Setting("tone", "Tone control", "switch", "PSTONE CTRL ?",
            r"PSTONE CTRL (ON|OFF)", "PSTONE CTRL {value}"),
    Setting("bass", "Bass", "number", "PSBAS ?", r"PSBAS (\d+)", "PSBAS {value}",
            min=-6, max=6, step=1, unit="dB", offset=-50, pad=2),
    Setting("tre", "Treble", "number", "PSTRE ?", r"PSTRE (\d+)", "PSTRE {value}",
            min=-6, max=6, step=1, unit="dB", offset=-50, pad=2),
    Setting("dyneq", "Dynamic EQ", "switch", "PSDYNEQ ?",
            r"PSDYNEQ (ON|OFF)", "PSDYNEQ {value}"),
    Setting("dynvol", "Dynamic volume", "select", "PSDYNVOL ?",
            r"PSDYNVOL (\w+)", "PSDYNVOL {value}", options=("OFF", "LIT", "MED", "HEV")),
    Setting("reflev", "Reference level", "select", "PSREFLEV ?",
            r"PSREFLEV (\d+)", "PSREFLEV {value}", options=("0", "5", "10", "15")),
    Setting("multeq", "MultEQ", "select", "PSMULTEQ: ?",
            r"PSMULTEQ:(.+)", "PSMULTEQ:{value}",
            options=("OFF", "AUDYSSEY", "BYP.LR", "FLAT", "MANUAL")),
    Setting("drc", "Dynamic range compression", "select", "PSDRC ?",
            r"PSDRC (\w+)", "PSDRC {value}", options=("OFF", "AUTO", "LOW", "MID", "HI")),
    Setting("lfe", "LFE level", "number", "PSLFE ?", r"PSLFE (\d+)", "PSLFE {value}",
            min=-10, max=0, step=1, unit="dB", sign=-1, pad=2),
    Setting("cineq", "Cinema EQ", "switch", "PSCINEMA EQ. ?",
            r"PSCINEMA EQ\.(ON|OFF)", "PSCINEMA EQ.{value}"),
    Setting("swr", "Subwoofer output", "switch", "PSSWR ?",
            r"PSSWR (ON|OFF)", "PSSWR {value}"),
)


def parse_values(lines: list[str]) -> dict[str, str]:
    """Pick each setting's raw value out of the receiver's reply lines."""
    values: dict[str, str] = {}
    for s in SETTINGS:
        rx = re.compile(s.pattern)
        for line in lines:
            m = rx.fullmatch(line.strip())
            if m:
                values[s.key] = m.group(1)
                break
    return values


def raw_to_native(s: Setting, raw: str) -> float | None:
    try:
        return s.sign * int(raw) + s.offset
    except ValueError:
        return None


def native_to_raw(s: Setting, native: float) -> str:
    return str(int(round((native - s.offset) / s.sign))).zfill(s.pad)
