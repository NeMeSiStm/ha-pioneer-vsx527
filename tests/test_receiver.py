"""Run with python -m unittest discover -s tests -v. No hardware needed."""

import asyncio
from contextlib import suppress
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/pioneer_vsx527"))
from receiver import Receiver, ReceiverError, Status


class ReceiverTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.commands = []
        self.on = True
        self.source = "05"
        self.volume = 80
        self.muted = False
        self.ignore = False
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.client = Receiver("127.0.0.1", self.server.sockets[0].getsockname()[1])

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()

    async def handle(self, reader, writer):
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
                    if cmd in ("PO", "PF"):
                        self.on = cmd == "PO"
                    elif cmd in ("MO", "MF"):
                        self.muted = cmd == "MO"
                    elif cmd in ("VU", "VD"):
                        self.volume += 1 if cmd == "VU" else -1
                    elif cmd.endswith("VL"):
                        self.volume = int(cmd[:3])
                    elif cmd.endswith("FN"):
                        self.source = cmd[:2]
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()
            with suppress(ConnectionError):
                await writer.wait_closed()

    async def test_poll_with_noise_and_fragmentation(self):
        self.assertEqual(await self.client.status(), Status(True, "TV", 80, False))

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
        self.assertEqual((await self.client.set_volume(0.4)).volume, 74)
        self.assertIn("074VL", self.commands)
        first, second = await asyncio.gather(self.client.step(False), self.client.step(True))
        self.assertEqual((first.volume, second.volume), (73, 74))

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
