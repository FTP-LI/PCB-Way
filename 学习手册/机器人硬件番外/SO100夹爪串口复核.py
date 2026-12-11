"""Python 3.12 on Linux, rustypot==1.13.1. Only opens a private pseudo-terminal."""
import os
import select
import tty
from multiprocessing import Process
import rustypot

def status(motor, value, alarm):
    word = abs(value) | (0x8000 if value < 0 else 0)
    body = bytes([motor, 4, alarm, word & 255, word >> 8])
    return b"\xff\xff" + body + bytes([~sum(body) & 255])

def peer(fd):
    def check(hextext):
        expected = bytes.fromhex(hextext)
        received = b""
        while len(received) < len(expected):
            if not select.select([fd], [], [], 3)[0]:
                raise TimeoutError("No instruction")
            received += os.read(fd, len(expected)-len(received))
        print("TX", received.hex(" "), flush=True)
        if received != expected:
            raise ValueError("Instruction differs")
    check("ff ff fe 07 83 2a 02 06 08 07 36")
    for position, alarm, corrupt in cases:
        check("ff ff fe 0a 82 38 02 01 02 03 04 05 06 26")
        last = status(6, position, alarm)
        if corrupt:
            last = last[:-1] + bytes([last[-1] ^ 1])
        print("RX ID6", last.hex(" "), flush=True)
        os.write(fd, b"".join(status(i, 2000, 0) for i in range(1, 6)) + last)

cases = [(1750, 0, False), (1750, 1, False), (-1750, 0, False), (1750, 0, True)]
if __name__ == "__main__":
    master, slave = os.openpty()
    tty.setraw(slave)
    model, servo = rustypot.find_model("sts3215")
    ids = list(range(1, 7))
    bus = rustypot.Bus(os.ttyname(slave), 1000000, 0.5, {i:servo for i in ids})
    child = Process(target=peer, args=(master,))
    child.start()
    try:
        bus.sync_write_register([6], "goal_position", [1800], retries=0)
        for position, alarm, corrupt in cases:
            try:
                values = bus.sync_read_register_with_error(ids, "present_position", retries=0)
            except (RuntimeError, OSError) as exc:
                if not corrupt or "checksum" not in str(exc).lower():
                    raise
                print("Rejected:", exc, flush=True)
                continue
            if corrupt or values != [(2000, 0)]*5 + [(position, alarm)] or servo.refuses(alarm):
                raise ValueError(values)
            print("Decoded", values[-1], "refuses", servo.refuses(alarm), flush=True)
    finally:
        child.join(4)
        os.close(master)
        os.close(slave)
    if child.exitcode != 0:
        raise RuntimeError("Peer failed")
