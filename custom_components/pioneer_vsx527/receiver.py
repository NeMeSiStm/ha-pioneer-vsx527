"""Small async client for the VSX-527 main zone."""

import asyncio
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
import re

DEFAULT_PORT = 8102
MAX_VOLUME = 185
SOURCES = {
    "TV": "05",
    "BD": "25",
    "DVD": "04",
    "SAT/CBL": "06",
    "GAME": "49",
    "DVR/BDR": "15",
    "VIDEO": "10",
    "CD": "01",
    "TUNER": "02",
    "iPod/USB": "17",
    "ADAPTER": "33",
    "NETRADIO": "38",
    "MEDIA SERVER": "44",
    "FAVORITES": "45",
}
INPUTS = {code: name for name, code in SOURCES.items()}
INPUTS["46"] = "AirPlay"  # Selected by streaming to the receiver.


class ReceiverError(Exception):
    """The receiver did not confirm a request."""


@dataclass(frozen=True)
class Status:
    power: bool
    source: str | None = None
    volume: int | None = None
    muted: bool | None = None


class _Session:
    """Only interpret complete, expected messages, ignoring display updates."""

    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer
        self.last_send = 0.0

    async def send(self, command):
        loop = asyncio.get_running_loop()
        await asyncio.sleep(max(0, self.last_send + 0.12 - loop.time()))
        self.writer.write(command.encode("ascii") + b"\r")
        await self.writer.drain()
        self.last_send = loop.time()

    async def query(self, command, pattern):
        await self.send(command)
        try:
            async with asyncio.timeout(1.3):
                while True:
                    line = await self.reader.readline()
                    if not line:
                        raise ConnectionError("Receiver closed the connection")
                    match = re.fullmatch(pattern, line.rstrip(b"\r\n"))
                    if match:
                        return match[1].decode("ascii")
        except (TimeoutError, ValueError):
            return None

    async def power(self):
        value = await self.query("?P", rb"PWR([012])")
        if value is None:
            raise ReceiverError("No valid power response")
        return value == "0"

    async def read(self):
        if not await self.power():
            return Status(False)
        source = await self.query("?F", rb"FN(\d{2})")
        volume = await self.query("?V", rb"VOL(\d{3})")
        muted = await self.query("?M", rb"MUT([01])")
        return Status(
            True,
            INPUTS.get(source, f"FN{source}") if source else None,
            int(volume) if volume and int(volume) <= MAX_VOLUME else None,
            muted == "0" if muted else None,
        )


class Receiver:
    """Serialize polling and controls. Never repeat a relative volume command."""

    def __init__(self, host, port=DEFAULT_PORT):
        self.host = host
        self.port = port
        self._lock = asyncio.Lock()

    @asynccontextmanager
    async def _session(self):
        async with self._lock, asyncio.timeout(15):
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), timeout=3
            )
            try:
                yield _Session(reader, writer)
            finally:
                writer.close()
                with suppress(OSError):
                    await writer.wait_closed()

    async def status(self):
        async with self._session() as session:
            return await session.read()

    async def power(self, on):
        async with self._session() as session:
            if await session.power() != on:
                await session.send("PO" if on else "PF")
                for _ in range(8):
                    await asyncio.sleep(0.8)
                    if await session.power() == on:
                        break
                else:
                    raise ReceiverError("Power change not confirmed")
            return await session.read()

    async def _change(self, command, confirmed):
        async with self._session() as session:
            if not await session.power():
                raise ReceiverError("Receiver reports standby")
            await session.send(command)
            for delay in (0.18, 0.5):
                await asyncio.sleep(delay)
                state = await session.read()
                if state.power and confirmed(state):
                    return state
            raise ReceiverError("Change not confirmed by receiver")

    async def select_source(self, source):
        if source not in SOURCES:
            raise ReceiverError("Unknown input")
        return await self._change(SOURCES[source] + "FN", lambda s: s.source == source)

    async def mute(self, muted):
        return await self._change("MO" if muted else "MF", lambda s: s.muted == muted)

    async def set_volume(self, level):
        if not 0 <= level <= 1:
            raise ReceiverError("Volume must be between 0 and 1")
        target = round(level * MAX_VOLUME)
        return await self._change(f"{target:03}VL", lambda s: s.volume == target)

    async def step(self, up):
        async with self._session() as session:
            if not await session.power():
                raise ReceiverError("Receiver reports standby")
            before = await session.query("?V", rb"VOL(\d{3})")
            if before is None:
                raise ReceiverError("Current volume unknown")
            await session.send("VU" if up else "VD")
            await asyncio.sleep(0.18)
            state = await session.read()
            if state.volume is None or (
                state.volume == int(before)
                and state.volume != (MAX_VOLUME if up else 0)
            ):
                raise ReceiverError("Volume step not confirmed")
            return state
