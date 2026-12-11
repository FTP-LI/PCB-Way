"""Replay a SirinLink ECHO through the author's host code without opening USB."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

ARCHIVE = Path(__file__).resolve().parents[1] / "资料归档/机器人硬件番外/西浦太仓OmniX/SirinEmbedOS"


class EchoPort:
    """Simulate one unrelated response followed by a split ECHO response."""

    def __init__(self, codec):
        self.codec = codec
        self.chunks = []

    def write(self, data):
        request, = self.codec.Decoder().feed(data)
        kind, service, message, sequence, payload = request
        assert (kind, service, message, sequence) == (0, 0, 4, 2)
        stale = self.codec.pack(service, message, 1, b"\x00\x00old", 1)
        reply = self.codec.pack(service, message, sequence, b"\x00\x00" + payload, 1)
        self.chunks = [stale, reply[:7], reply[7:]]
        return len(data)

    @property
    def in_waiting(self):
        return len(self.chunks[0]) if self.chunks else 0

    def read(self, size):
        assert size == self.in_waiting and self.chunks
        return self.chunks.pop(0)


def replay(folder, usb, codec):
    result = SimpleNamespace(output=folder, data={"artifacts": [], "states": {}})
    session = usb.Session("memory", result)
    session.port = EchoPort(codec)
    session.sequence = 1
    payload = bytes.fromhex("12 34 AB")
    try:
        response = session.request(0, 4, payload)
        assert response == payload
    finally:
        session.rec.close()

    streams = {key: (folder / f"cdc1_{key}.bin").read_bytes() for key in ("tx", "rx")}
    decoders = {key: codec.Decoder() for key in streams}
    positions = {key: 0 for key in streams}
    frames = []
    for line in (folder / "io.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        key, start, size = item["direction"], item["offset"], item["length"]
        assert positions[key] == start
        chunk = streams[key][start:start + size]
        assert len(chunk) == size
        positions[key] += size
        decoded = decoders[key].feed(chunk)
        frames.extend(decoded)
        print(key, start, size, "frames", len(decoded))
    assert all(positions[key] == len(data) for key, data in streams.items())
    assert frames == [
        (0, 0, 4, 2, payload),
        (1, 0, 4, 1, b"\x00\x00old"),
        (1, 0, 4, 2, b"\x00\x00" + payload),
    ]
    print("ECHO sequence 2 matched; payload 12 34 AB")


def main():
    if not __debug__:
        raise SystemExit("请使用默认Python模式运行，保留校验断言。")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=ARCHIVE)
    tools = parser.parse_args().src / "Tools"
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        # Reproduce pyproject.toml's srneos._legacy package mapping.
        package = folder / "srneos"
        legacy = package / "_legacy"
        legacy.mkdir(parents=True)
        for name in ("__init__.py", "core.py", "usb.py"):
            shutil.copyfile(tools / "CmdLineTool/src/srneos" / name, package / name)
        shutil.copyfile(tools / "SirinLink/imu_telemetry.py", legacy / "imu_telemetry.py")
        sys.path.insert(0, directory)
        from srneos import usb
        from srneos._legacy import imu_telemetry
        replay(folder, usb, imu_telemetry)


if __name__ == "__main__":
    main()
