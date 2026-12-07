"""Replay the author's GNU Make command plans using Arm's Windows-hosted tools.

Usage: python rebuild_n630.py SOURCE ARM_BIN_DIR PLAN_DIR
PLAN_DIR contains dry2006.txt and dry3508.txt from make -B -n -j1.
Run against a fresh checkout, using plans from the verified V2.0 source.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import shlex
import subprocess


def rebuild(source, arm_bin, plan_dir, motor):
    target = f"n630_m{motor}"
    build = source / "build" / target
    for directory in ("obj", "lst", ".dep"):
        (build / directory).mkdir(parents=True, exist_ok=True)

    plan = (plan_dir / f"dry{motor}.txt").read_text(encoding="utf-8")
    compile_jobs = []
    final_jobs = []
    for line in plan.splitlines():
        if not line.startswith("/") or "/tools/gcc-arm-none-eabi-7-2018-q2-update/bin/" not in line.split(" ", 1)[0]:
            continue
        command, *arguments = shlex.split(line)
        prefix = command.rsplit("/tools/", 1)[0]
        arguments = [item.replace(prefix, source.as_posix()) for item in arguments]
        tool = Path(command).name
        if tool == "arm-none-eabi-gcc" and "-c" in arguments:
            compile_jobs.append((tool, arguments))
        elif tool == "arm-none-eabi-gcc" or (tool == "arm-none-eabi-objcopy" and "binary" in arguments):
            final_jobs.append((tool, arguments))

    if len(compile_jobs) != 209 or len(final_jobs) != 2:
        raise ValueError(f"Unexpected V2.0 command plan for {target}")
    def execute(job):
        tool, arguments = job
        response = build / (Path(arguments[-1]).name + ".rsp")
        response.write_text("\n".join(shlex.quote(arg) for arg in arguments), encoding="utf-8")
        subprocess.run([arm_bin / (tool + ".exe"), "@" + str(response)], cwd=source, check=True)

    with ThreadPoolExecutor(max_workers=8) as workers:
        list(workers.map(execute, compile_jobs))
    for job in final_jobs:
        execute(job)
    result = build / (target + ".bin")
    print(target, result.stat().st_size, sha256(result.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("source", "arm_bin", "plan_dir"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    for motor in ("2006", "3508"):
        rebuild(args.source.resolve(), args.arm_bin.resolve(), args.plan_dir.resolve(), motor)
