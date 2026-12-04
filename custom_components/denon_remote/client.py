"""Async telnet client for Denon AVRs (port 23)."""

from __future__ import annotations

import asyncio

from .const import CONNECT_TIMEOUT, DEFAULT_WAIT


class DenonError(Exception):
    """Raised when the receiver cannot be reached."""


def cv_param(db: float) -> str:
    """Convert dB (-12..+12, half-dB steps) to the Denon CV parameter."""
    db = max(-12.0, min(12.0, float(db)))
    tenths = int(round(db * 2)) * 5 + 500
    if tenths % 10 == 0:
        return str(tenths // 10)
    return str(tenths)


def param_to_db(param: str) -> float:
    """Convert a Denon CV parameter ('50', '505', '445') back to dB."""
    if len(param) == 2:
        return (int(param) * 10 - 500) / 10
    return (int(param) - 500) / 10


class DenonClient:
    """Sends commands to the receiver, one connection per call."""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self._lock = asyncio.Lock()

    async def _open(self):
        try:
            return await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), timeout=CONNECT_TIMEOUT
            )
        except (OSError, asyncio.TimeoutError) as err:
            raise DenonError(f"Cannot connect to {self.host}:{self.port}: {err}") from err

    @staticmethod
    async def _close(writer: asyncio.StreamWriter) -> None:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass

    @staticmethod
    def _lines(buf: bytes) -> list[str]:
        return [x for x in buf.decode("ascii", "ignore").split("\r") if x]

    async def send(self, command: str, wait: float = DEFAULT_WAIT) -> list[str]:
        """Send one command and return any reply lines."""
        async with self._lock:
            reader, writer = await self._open()
            buf = b""
            try:
                writer.write((command + "\r").encode("ascii"))
                await writer.drain()
                loop = asyncio.get_running_loop()
                end = loop.time() + wait
                while (remaining := end - loop.time()) > 0:
                    try:
                        chunk = await asyncio.wait_for(reader.read(1024), timeout=remaining)
                    except asyncio.TimeoutError:
                        break
                    if not chunk:
                        break
                    buf += chunk
            except OSError as err:
                raise DenonError(f"Error talking to receiver: {err}") from err
            finally:
                await self._close(writer)
        return self._lines(buf)

    async def send_many(
        self,
        commands: list[str],
        gap: float = 0.05,
        idle: float = 0.4,
        limit: float = 6.0,
    ) -> list[str]:
        """Send several commands on one connection; return all reply lines.

        Waits until the receiver has been quiet for `idle` seconds (or `limit` in total).
        """
        async with self._lock:
            reader, writer = await self._open()
            buf = b""
            try:
                for cmd in commands:
                    writer.write((cmd + "\r").encode("ascii"))
                    await writer.drain()
                    await asyncio.sleep(gap)  # Denon wants a short pause between commands
                loop = asyncio.get_running_loop()
                end = loop.time() + limit
                while loop.time() < end:
                    try:
                        chunk = await asyncio.wait_for(reader.read(4096), timeout=idle)
                    except asyncio.TimeoutError:
                        break
                    if not chunk:
                        break
                    buf += chunk
            except OSError as err:
                raise DenonError(f"Error talking to receiver: {err}") from err
            finally:
                await self._close(writer)
        return self._lines(buf)

    async def test_connection(self) -> None:
        """Raise DenonError if the receiver is unreachable."""
        await self.send("PW?", wait=0.3)
