"""Probe a Denon AVR for the read-only queries it answers. Changes nothing.

Run:  py probe_denon.py [host] [port]
Writes probe_results.txt next to this script.
"""

from __future__ import annotations

import pathlib
import socket
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "192.168.0.46"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 23

# Query commands only (all read state; none set anything).
QUERIES = {
    "Power / zones": ["PW?", "ZM?", "Z2?", "Z3?", "Z2MU?", "STBY?", "ECO?", "SLP?"],
    "Volume / input": ["MV?", "MU?", "SI?", "SV?", "SD?", "DC?"],
    "Surround": ["MS?"],
    "Channel levels / speakers": ["CV?", "SSSPC ?", "SSLEV ?", "SSSWR ?"],
    "Tone / dynamics": [
        "PSTONE CTRL ?", "PSBAS ?", "PSTRE ?", "PSDRC ?", "PSLFE ?",
        "PSDYNEQ ?", "PSREFLEV ?", "PSDYNVOL ?", "PSMULTEQ: ?",
        "PSCINEMA EQ. ?", "PSDIL ?", "PSSWR ?", "PSRSTR ?", "PSPAN ?",
        "PSCES ?", "PSDIM ?", "PSDEL ?", "PSFH: ?",
    ],
    "Video": ["VSASP ?", "VSSC ?", "VSMONI ?", "VSVPM ?"],
    "Signal info": ["SSINFAISSIG ?", "SSINFAISFSV ?"],
    "Tuner / network": ["TPAN?", "TMAN?", "NSE"],
}


def ask(cmd: str, wait: float = 0.7) -> list[str] | None:
    """Return reply lines, or None if the receiver could not be reached."""
    buf = b""
    try:
        with socket.create_connection((HOST, PORT), timeout=3) as s:
            s.sendall((cmd + "\r").encode("ascii"))
            end = time.time() + wait
            while (left := end - time.time()) > 0:
                s.settimeout(left)
                try:
                    chunk = s.recv(2048)
                except socket.timeout:
                    break
                if not chunk:
                    break
                buf += chunk
    except OSError as err:
        print(f"Cannot reach {HOST}:{PORT}: {err}")
        return None
    return [x for x in buf.decode("ascii", "ignore").split("\r") if x]


def main() -> None:
    out: list[str] = [f"Denon probe of {HOST}:{PORT}  ({time.strftime('%Y-%m-%d %H:%M:%S')})", ""]
    answered = silent = 0
    for group, cmds in QUERIES.items():
        out.append(f"== {group} ==")
        for cmd in cmds:
            lines = ask(cmd)
            if lines is None:
                sys.exit(1)
            if lines:
                answered += 1
                out.append(f"  {cmd:<16} -> " + "  |  ".join(lines))
            else:
                silent += 1
                out.append(f"  {cmd:<16} -> (no reply)")
            print(out[-1])
            time.sleep(0.15)
        out.append("")
    out.append(f"{answered} answered, {silent} no reply")
    print(out[-1])
    (pathlib.Path(__file__).parent / "probe_results.txt").write_text("\n".join(out), encoding="utf-8")


main()
