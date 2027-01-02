"""Small async client for the VSX-527 main zone."""

import asyncio
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, replace
import re

DEFAULT_PORT = 8102
# The AVR's web server tells us it is on the network without touching the control port.
PROBE_PORT = 80
# Control connections while the network module starts are suspected to leave it answering
# queries while ignoring every command, so leave it alone for this long.
BOOT_GRACE = 45
# Front display 40 = VOL081. One press changes the protocol value by two.
MAX_VOLUME = 80


def display_volume(raw: int) -> int:
    """Translate receiver feedback to the front-panel scale."""
    return min(MAX_VOLUME, raw // 2)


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
INPUTS["47"] = "DMR"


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

    async def query(self, command, pattern, timeout=1.3):
        await self.send(command)
        try:
            async with asyncio.timeout(timeout):
                while True:
                    line = await self.reader.readline()
                    if not line:
                        raise ConnectionError("Receiver closed the connection")
                    match = re.fullmatch(pattern, line.rstrip(b"\r\n"))
                    if match:
                        return match[1].decode("ascii")
        except (TimeoutError, ValueError):
            return None

    async def volume_step(self, before, up):
        """Send exactly one key press, using ?V only to recover missing feedback."""
        direction = 1 if up else -1
        expected = display_volume(before) + direction
        response = await self.query("VU" if up else "VD", rb"VOL(\d{3})", 0.6)
        if response is None or display_volume(int(response)) != expected:
            response = await self.query("?V", rb"VOL(\d{3})")
        if response is None or display_volume(int(response)) != expected:
            raise ReceiverError("Volume step not confirmed")
        return int(response)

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
            int(volume) if volume and int(volume) <= 185 else None,
            muted == "0" if muted else None,
        )

    async def aclose(self):
        self.writer.close()
        with suppress(OSError):
            await self.writer.wait_closed()


class Receiver:
    """Serialize polling and controls over one kept-open connection.

    The VSX-527 allows a single control connection on port 8102, and
    reconnecting on every poll is suspected to upset its network module, so
    one connection stays open and is reused. Never repeat a relative volume
    command.
    """

    def __init__(self, host, port=DEFAULT_PORT, boot_grace=BOOT_GRACE):
        self.host = host
        self.port = port
        self.boot_grace = boot_grace
        self._away = False
        self._back_since = None
        self._lock = asyncio.Lock()
        self._slider_request = 0
        self._live = None

    async def _reachable(self):
        """A refused connection also proves that the host is on the network."""
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, PROBE_PORT), timeout=3
            )
        except ConnectionRefusedError:
            return True
        except OSError:
            return False
        writer.close()
        with suppress(OSError):
            await writer.wait_closed()
        return True

    async def _wait_for_boot(self):
        """After an outage, keep off the control port until the AVR has settled."""
        if not self._away:
            return
        if not await self._reachable():
            self._back_since = None
            raise ReceiverError("Receiver is off the network")
        now = asyncio.get_running_loop().time()
        if self._back_since is None:
            self._back_since = now
        if now - self._back_since < self.boot_grace:
            raise ReceiverError("Receiver is starting")
        self._away = False

    async def _note_outage(self, err):
        """A busy control port is no outage, a missing host or service is."""
        if isinstance(err, ConnectionRefusedError) or not await self._reachable():
            self._away = True
            self._back_since = None

    async def _open(self):
        """Open one control connection, retrying a port the AVR just freed."""
        for attempt in range(2):
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(self.host, self.port), timeout=3
                )
                return _Session(reader, writer)
            except OSError as err:
                if attempt:
                    await self._note_outage(err)
                    raise
                await asyncio.sleep(0.3)

    async def _drop(self, err):
        """Forget a broken connection so the next call opens a fresh one."""
        session, self._live = self._live, None
        if session is not None:
            await session.aclose()
        await self._note_outage(err)

    @asynccontextmanager
    async def _connect(self):
        """Hand out the one kept-open connection, reconnecting only when needed."""
        async with self._lock, asyncio.timeout(25):
            await self._wait_for_boot()
            if self._live is None:
                self._live = await self._open()
            try:
                yield self._live
            except OSError as err:
                await self._drop(err)
                raise

    async def aclose(self):
        """Close the kept-open connection, e.g. when the integration unloads."""
        async with self._lock:
            session, self._live = self._live, None
            if session is not None:
                await session.aclose()

    async def status(self):
        async with self._connect() as session:
            return await session.read()

    async def press(self, key):
        """Only send predefined keys appropriate for the actual input."""
        from .controls import keys_for

        async with self._connect() as session:
            state = await session.read()
            keys = keys_for(state.source)
            if not state.power or key not in keys:
                raise ReceiverError("Key unavailable on this input")
            reply = await session.query(
                keys[key], rb"(R|E\d+|(?:SR|LM|NW|IP|BT|TN|PR|FR)\w*)", 0.6
            )
            if reply and (reply == "R" or reply.startswith("E")):
                raise ReceiverError("Key rejected")
            # Mode keys on the VSX-527 are silent. Never infer the active mode.
            return state

    async def power(self, on):
        async with self._connect() as session:
            if await session.power() == on:
                return await session.read()
            await session.send("PO" if on else "PF")
            for _ in range(8):
                await asyncio.sleep(0.8)
                try:
                    here = await session.power()
                except OSError:
                    if on:
                        raise
                    # Entering standby can drop the link; that confirms "off".
                    await self._drop(ConnectionError("standby closed the link"))
                    return Status(False)
                if here == on:
                    return await session.read()
            raise ReceiverError("Power change not confirmed")

    async def _change(self, command, confirmed):
        async with self._connect() as session:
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
        # This model replies "R" to absolute VL commands. Use the same
        # confirmed key presses as the remote, stopping for a newer target.
        self._slider_request += 1
        request = self._slider_request
        target = round(level * MAX_VOLUME)
        return await self._volume(target=target, request=request)

    async def step(self, up):
        self._slider_request += 1
        return await self._volume(up=up)

    async def _volume(self, *, target=None, request=None, up=None):
        async with self._connect() as session:
            state = await session.read()
            if not state.power:
                raise ReceiverError("Receiver reports standby")
            raw = state.volume
            if raw is None:
                raise ReceiverError("Current volume unknown")
            current = display_volume(raw)
            if target is None:
                target = min(MAX_VOLUME, max(0, current + (1 if up else -1)))
            for _ in range(abs(target - current)):
                if request is not None and request != self._slider_request:
                    break
                raw = await session.volume_step(raw, target > current)
            return replace(state, volume=raw)
