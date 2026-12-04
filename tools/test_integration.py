"""Runs the integration's real DenonClient against the mock receiver (no HA needed).

Run:  py test_integration.py
"""

from __future__ import annotations

import asyncio
import importlib
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "custom_components" / "denon_remote"

# Load client.py/settings.py without executing __init__.py (which needs Home Assistant).
pkg = types.ModuleType("denon_remote")
pkg.__path__ = [str(PKG)]
sys.modules["denon_remote"] = pkg
client_mod = importlib.import_module("denon_remote.client")
settings_mod = importlib.import_module("denon_remote.settings")

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mock_denon import MockDenon  # noqa: E402

PORT = 23123
results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, cond, detail))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


async def main() -> None:
    mock = MockDenon()
    server = await mock.start_telnet("127.0.0.1", PORT)
    c = client_mod.DenonClient("127.0.0.1", PORT)

    # dB -> parameter conversion
    cv = client_mod.cv_param
    check("cv_param 0 dB -> 50", cv(0) == "50", cv(0))
    check("cv_param +0.5 dB -> 505", cv(0.5) == "505", cv(0.5))
    check("cv_param -5.5 dB -> 445", cv(-5.5) == "445", cv(-5.5))
    check("cv_param clamps +20 -> 62", cv(20) == "62", cv(20))
    check("cv_param clamps -20 -> 38", cv(-20) == "38", cv(-20))

    p2d = client_mod.param_to_db
    check("param_to_db 50/505/445", (p2d("50"), p2d("505"), p2d("445")) == (0.0, 0.5, -5.5))

    # connectivity + raw command
    await c.test_connection()
    check("test_connection", True)
    lines = await c.send("PW?")
    check("raw command PW? reply", lines == ["PWON"], str(lines))

    # channel level (same command the set_channel_level service sends)
    await c.send(f"CVSW {cv(-3.5)}")
    check("set SW -3.5 dB", mock.levels["SW"] == -3.5, str(mock.levels["SW"]))
    lines = await c.send("CV?")
    check("Stereo: CV? lists only FL/FR/SW", lines == ["CVFL 50", "CVFR 50", "CVSW 465", "CVEND"], str(lines))
    await c.send("CVC 55")
    check("Stereo: centre change ignored", mock.levels["C"] == 0.0)
    await c.send("MSDOLBY DIGITAL")
    lines = await c.send("CV?")
    check("Dolby: CV? lists all six + CVEND", len(lines) == 7 and lines[-1] == "CVEND", str(lines))

    # balance (same two commands the set_balance service sends)
    b = 4.0
    await c.send(f"CVFL {cv(-b / 2)}")
    await asyncio.sleep(0.3)
    await c.send(f"CVFR {cv(b / 2)}")
    check("balance +4 -> FL -2, FR +2", (mock.levels["FL"], mock.levels["FR"]) == (-2.0, 2.0),
          f"{mock.levels['FL']}, {mock.levels['FR']}")

    # concurrent calls are serialised, not corrupted
    before = len([e for e in mock.log if e["cmd"].startswith("CVC")])
    await asyncio.gather(*(c.send(f"CVC {cv(i)}") for i in range(-3, 4)))
    check("concurrent commands all completed", len([e for e in mock.log if e["cmd"].startswith("CVC")]) - before == 7)

    # send_many + settings parsing, exactly as the coordinator polls
    queries = ["CV?", "MS?", *(s.query for s in settings_mod.SETTINGS)]
    lines = await c.send_many(queries)
    vals = settings_mod.parse_values(lines)
    check("send_many: every setting parsed", set(vals) == {s.key for s in settings_mod.SETTINGS}, str(sorted(vals)))
    check("parsed defaults", (vals["power"], vals["vol"], vals["input"], vals["multeq"]) == ("ON", "25", "NET", "OFF"), str(vals))
    check("MVMAX line not mistaken for volume", vals["vol"] == "25")

    # set a value and read it back
    by_key = {s.key: s for s in settings_mod.SETTINGS}
    bass = by_key["bass"]
    raw = settings_mod.native_to_raw(bass, 4)
    check("bass +4 dB -> raw 54", raw == "54", raw)
    await c.send(bass.command.format(value=raw))
    vals = settings_mod.parse_values(await c.send_many(["PSBAS ?"]))
    check("bass reads back +4", settings_mod.raw_to_native(bass, vals["bass"]) == 4, str(vals))
    lfe = by_key["lfe"]
    check("lfe -3 dB -> raw 03 -> -3", settings_mod.native_to_raw(lfe, -3) == "03" and settings_mod.raw_to_native(lfe, "03") == -3)
    await c.send("PSMULTEQ:AUDYSSEY")
    vals = settings_mod.parse_values(await c.send_many(["PSMULTEQ: ?"]))
    check("MultEQ set and read back", vals.get("multeq") == "AUDYSSEY", str(vals))

    # standby: only power commands answered, and polling must not fail
    await c.send("PWSTANDBY")
    check("standby entered", mock.power == "STANDBY")
    lines = await c.send_many(queries)
    vals = settings_mod.parse_values(lines)
    check("standby: only power reported", vals == {"power": "STANDBY"}, str(vals))
    await c.send("PWON")
    check("PWON wakes it", mock.power == "ON")

    # unreachable receiver raises DenonError
    server.close()
    await server.wait_closed()
    try:
        await c.send("PW?")
        check("unreachable raises DenonError", False)
    except client_mod.DenonError:
        check("unreachable raises DenonError", True)

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    sys.exit(1 if failed else 0)


asyncio.run(main())
