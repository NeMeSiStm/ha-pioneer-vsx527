"""Run with python -m unittest discover -s tests -v. No hardware needed."""

import asyncio
from contextlib import suppress
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import AsyncMock

# Import just the protocol layer without importing Home Assistant's entry point.
pkg = ModuleType("test_vsx_client")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/pioneer_vsx527")]
sys.modules[pkg.__name__] = pkg
from test_vsx_client.receiver import Receiver, ReceiverError, Status
from test_vsx_client.controls import keys_for, rename


class ReceiverTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.commands = []
        self.on = True
        self.source = "05"
        self.volume = 81
        self.echo_step = True
        self.muted = False
        self.ignore = False
        self.reject = False
        self.connections = 0
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.client = Receiver("127.0.0.1", self.server.sockets[0].getsockname()[1])

    async def asyncTearDown(self):
        await self.client.aclose()
        self.server.close()
        await self.server.wait_closed()

    async def handle(self, reader, writer):
        self.connections += 1
        try:
            while True:
                data = await reader.readuntil(b"\r")
                cmd = data[:-1].decode()
                self.commands.append(cmd)
                if cmd.startswith("?"):
                    reply = {
                        "?P": f"PWR{int(not self.on)}",
                        "?F": f"FN{self.source}",
                        "?V": f"VOL{self.volume:03}",
                        "?M": f"MUT{int(not self.muted)}",
                    }[cmd]
                    writer.write(b"\xff\x01\r\nFL12345\r\n" + reply[:2].encode())
                    await writer.drain()
                    await asyncio.sleep(0)
                    writer.write(reply[2:].encode() + b"\r\n")
                    await writer.drain()
                elif not self.ignore:
                    if self.reject:
                        writer.write(b"R\r\n")
                        await writer.drain()
                    elif cmd in ("PO", "PF"):
                        self.on = cmd == "PO"
                    elif cmd in ("MO", "MF"):
                        self.muted = cmd == "MO"
                    elif cmd in ("VU", "VD"):
                        self.volume += 2 if cmd == "VU" else -2
                        if self.echo_step:
                            writer.write(f"VOL{self.volume:03}\r\n".encode())
                            await writer.drain()
                    elif cmd.endswith("VL"):
                        writer.write(b"R\r\n")
                        await writer.drain()
                    elif cmd.endswith("FN"):
                        self.source = cmd[:2]
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()
            with suppress(ConnectionError):
                await writer.wait_closed()

    async def test_poll_with_noise_and_fragmentation(self):
        self.assertEqual(await self.client.status(), Status(True, "TV", 81, False))

    async def test_standby(self):
        self.on = False
        self.assertEqual(await self.client.status(), Status(False))
        with self.assertRaises(ReceiverError):
            await self.client.step(True)
        self.assertEqual(self.commands, ["?P", "?P"])

    async def test_power(self):
        self.assertFalse((await self.client.power(False)).power)
        self.assertTrue((await self.client.power(True)).power)

    async def test_source(self):
        self.assertEqual((await self.client.select_source("BD")).source, "BD")
        self.assertIn("25FN", self.commands)

    async def test_mute(self):
        self.assertTrue((await self.client.mute(True)).muted)
        self.assertFalse((await self.client.mute(False)).muted)

    async def test_volume(self):
        self.assertEqual((await self.client.set_volume(0.4)).volume, 65)
        self.assertEqual(self.commands.count("VD"), 8)
        self.assertFalse(any(cmd.endswith("VL") for cmd in self.commands))
        first, second = await asyncio.gather(self.client.step(False), self.client.step(True))
        self.assertEqual((first.volume, second.volume), (63, 65))

    async def test_real_slider_roundtrip(self):
        self.assertEqual((await self.client.set_volume(39 / 80)).volume, 79)
        self.assertEqual((await self.client.set_volume(0.5)).volume, 81)
        self.assertEqual((await self.client.set_volume(0.5)).volume, 81)
        self.assertEqual([x for x in self.commands if x[0] != "?"], ["VD", "VU"])

    async def test_lost_step_feedback(self):
        self.echo_step = False
        self.assertEqual((await self.client.set_volume(39 / 80)).volume, 79)
        self.assertEqual(self.commands.count("VD"), 1)
        self.assertEqual(self.commands[-1], "?V")

    async def test_new_slider_request_cancels_old_target(self):
        task = asyncio.create_task(self.client.set_volume(1))
        async with asyncio.timeout(4):
            while "VU" not in self.commands:
                await asyncio.sleep(.01)
        result = await self.client.set_volume(0.5)
        await task
        self.assertEqual(result.volume, 81)
        self.assertLessEqual(self.commands.count("VU"), 2)

    async def test_slider_stops_on_missing_change(self):
        self.ignore = True
        with self.assertRaises(ReceiverError):
            await self.client.set_volume(1)
        self.assertEqual(self.commands.count("VU"), 1)

    async def test_slider_endpoints(self):
        self.volume = 159
        self.assertEqual((await self.client.set_volume(1)).volume, 161)
        self.volume = 3
        self.assertEqual((await self.client.set_volume(0)).volume, 1)
        self.assertEqual(self.commands.count("VU"), 1)
        self.assertEqual(self.commands.count("VD"), 1)

    async def test_no_blind_retry(self):
        self.ignore = True
        with self.assertRaises(ReceiverError):
            await self.client.step(True)
        self.assertEqual(self.commands.count("VU"), 1)
        with self.assertRaises(ReceiverError):
            await self.client.select_source("BD")

    async def test_reject_invalid_values(self):
        for value in [-0.1, 1.1, float("nan")]:
            with self.assertRaises(ReceiverError):
                await self.client.set_volume(value)
        with self.assertRaises(ReceiverError):
            await self.client.select_source("TV\rPO")
        self.assertFalse(self.commands)

    async def test_disconnect(self):
        self.server.close()
        await self.server.wait_closed()
        with self.assertRaises(OSError):
            await self.client.status()

    async def test_boot_grace_keeps_off_control_port(self):
        self.client.boot_grace = 0.3
        self.client._away = True
        self.client._reachable = AsyncMock(return_value=False)
        with self.assertRaises(ReceiverError):
            await self.client.status()
        self.client._reachable.return_value = True
        for action in (self.client.status(), self.client.step(True), self.client.power(True)):
            with self.assertRaises(ReceiverError):
                await action
        self.assertFalse(self.commands)
        await asyncio.sleep(0.35)
        self.assertEqual(await self.client.status(), Status(True, "TV", 81, False))
        self.assertEqual((await self.client.step(True)).volume, 83)

    async def test_boot_grace_restarts_when_receiver_drops_again(self):
        self.client.boot_grace = 0.3
        self.client._away = True
        self.client._reachable = AsyncMock(side_effect=[True, False, True])
        for _ in range(3):
            with self.assertRaises(ReceiverError):
                await self.client.status()
            await asyncio.sleep(0.2)
        self.assertFalse(self.commands)

    async def test_only_a_real_outage_starts_boot_grace(self):
        self.client._reachable = AsyncMock(return_value=True)
        await self.client._note_outage(TimeoutError())
        self.assertFalse(self.client._away)
        await self.client._note_outage(ConnectionRefusedError())
        self.assertTrue(self.client._away)
        self.client._away = False
        self.client._reachable.return_value = False
        await self.client._note_outage(TimeoutError())
        self.assertTrue(self.client._away)

    async def test_failed_connection_is_noticed(self):
        self.server.close()
        await self.server.wait_closed()
        with self.assertRaises(OSError):
            await self.client.status()
        self.assertTrue(self.client._away)

    async def test_connection_is_reused_across_calls(self):
        await self.client.status()
        await self.client.status()
        await self.client.step(True)
        self.assertEqual(self.connections, 1)

    async def test_reconnects_after_a_dropped_link(self):
        self.client._reachable = AsyncMock(return_value=True)
        await self.client.status()
        await self.client._live.aclose()
        with self.assertRaises(OSError):
            await self.client.status()
        self.assertEqual(await self.client.status(), Status(True, "TV", 81, False))
        self.assertEqual(self.connections, 2)

    async def test_aclose_releases_the_connection(self):
        await self.client.status()
        await self.client.aclose()
        self.assertIsNone(self.client._live)
        await self.client.status()
        self.assertEqual(self.connections, 2)

    async def test_confirmed_mode_group_keys(self):
        for key, command in (("Advanced Surround", "0100SR"),
                             ("Standard / ALC", "0010SR"), ("Auto / Direct", "0005SR")):
            result = await self.client.press(key)
            self.assertEqual(self.commands[-1], command)
            self.assertEqual(result.source, "TV")
        self.reject = True
        with self.assertRaises(ReceiverError):
            await self.client.press("status")

    async def test_remote_rejects_wrong_input_or_raw_command(self):
        for key in ["0100SR", "PF", "play", "up\rPF"]:
            with self.assertRaises(ReceiverError):
                await self.client.press(key)
        self.assertTrue(all(c.startswith("?") for c in self.commands))
        self.assertEqual(keys_for("iPod/USB")["play"], "00IP")
        self.assertEqual(keys_for("MEDIA SERVER")["play"], "10NW")
        self.assertEqual(keys_for("ADAPTER")["play"], "10BT")
        self.assertEqual(keys_for("TUNER")["preset_next"], "TPI")

    def test_aliases_do_not_hide_original_inputs(self):
        saved = rename({}, "DVD", "  Konsole  ")
        self.assertEqual(saved, {"DVD": "Konsole"})
        for conflicting in ["Konsole", "konsole", "DVD", "AirPlay", "a" * 41]:
            with self.assertRaises(ValueError):
                rename(saved, "TV", conflicting)
        self.assertEqual(rename(saved, "DVD", ""), {})
        self.assertEqual(saved, {"DVD": "Konsole"})
