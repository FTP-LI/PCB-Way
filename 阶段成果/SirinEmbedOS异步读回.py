"""Run the SDK read service against the same simulated NOR as 日志页对读.c."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "资料归档/机器人硬件番外"
SERVICE_HASH = "9f848795ba3cecd1a16f51fca2dde252191007f0b5b3bdce68e5a71124eabe68"

STUBS = r"""
#define main prepare_pages
#include "pages.c"
#undef main
typedef void *QueueHandle_t;
typedef void *TaskHandle_t;
typedef int StaticQueue_t;
#define SRNOS_KernelTaskContext() true
#define __get_PRIMASK() 0
#define __get_BASEPRI() 0
#define taskENTER_CRITICAL() ((void)0)
#define taskEXIT_CRITICAL() ((void)0)
#define xTaskNotifyGive(worker) ((void)0)
#define pdPASS 1
#define xQueueReceive(queue, record, ticks) 0
#define publish_ring() assert(0)
#define fail_service(status, failed) assert(0)
"""

SCENARIO = r"""
static uint32_t cancel_during_read, replacement;

static bool read_with_switch(void *ctx, uint32_t address, void *dst, size_t n)
{
    if (cancel_during_read) {
        assert(service->read_state == SRNOS_BLACKBOX_READ_RUNNING);
        assert(SRNOS_BlackboxCancelRead(cancel_during_read) == SRNOS_BLACKBOX_OK);
        cancel_during_read = 0;
        assert(SRNOS_BlackboxRequestRead(16, &replacement) == SRNOS_BLACKBOX_OK);
    }
    return read_page(ctx, address, dst, n);
}

int main(void)
{
    assert(prepare_pages() == 0);
    static SRNOS_BlackboxService state;
    service = &state;
    SRNOS_BlackboxRingIO io = {NULL, read_with_switch, program, erase, NULL};
    SRNOS_BlackboxRingConfig cfg = {SRNOS_BLACKBOX_PARTITION_BASE, sizeof flash};
    assert(SRNOS_BlackboxRingMount(&state.ring, &io, &cfg) == SRNOS_BLACKBOX_OK);
    prepared = configuration.enabled = true;
    published.state = SRNOS_BLACKBOX_STATE_READY;
    SRNOS_BlackboxRecord record = {0};
    uint32_t ticket = 0, other = 0;
    assert(SRNOS_BlackboxRequestRead(15, &ticket) == SRNOS_BLACKBOX_OK && ticket == 1);
    assert(SRNOS_BlackboxPollRead(ticket, &record) == SRNOS_BLACKBOX_BUSY);
    step(NULL);
    assert(SRNOS_BlackboxRequestRead(16, &other) == SRNOS_BLACKBOX_BUSY && !other);
    assert(SRNOS_BlackboxPollRead(ticket, &record) == SRNOS_BLACKBOX_OK);
    assert(record.sequence == 16 && record.timestamp_us == 1016 && record.type == 7);
    assert(record.length == 3 && !memcmp(record.data, flash + offset(0x102120, 3), 3));
    assert(SRNOS_BlackboxPollRead(ticket, &record) == SRNOS_BLACKBOX_INVALID);
    puts("ticket 1: BUSY -> OK; sequence 16, timestamp 1016, type 7, payload 12 34 AB");

    assert(SRNOS_BlackboxRequestRead(15, &ticket) == SRNOS_BLACKBOX_OK && ticket == 2);
    cancel_during_read = ticket;
    step(NULL);
    assert(replacement == 3 && published.read_completed == 2);
    assert(SRNOS_BlackboxPollRead(ticket, &record) == SRNOS_BLACKBOX_INVALID);
    assert(SRNOS_BlackboxPollRead(replacement, &record) == SRNOS_BLACKBOX_BUSY);
    step(NULL);
    assert(SRNOS_BlackboxPollRead(replacement, &record) == SRNOS_BLACKBOX_EMPTY);
    assert(published.read_completed == 3 && record.sequence == 16);
    puts("ticket 2: cancelled -> INVALID; ticket 3: BUSY -> EMPTY; read_completed=3");
    return 0;
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=ARCHIVE / "西浦太仓OmniX/SirinEmbedOS")
    parser.add_argument("--cc", default=str(ARCHIVE / "全书核对/host-tcc/tcc/tcc.exe"))
    args = parser.parse_args()
    folder = args.src / "Source/Services/Blackbox"
    source = (folder / "blackbox.c").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != SERVICE_HASH:
        parser.error("请使用作者提交7458c3af的blackbox.c。")
    lines = source.decode().splitlines(keepends=True)
    # Keep the original service state, task checks, worker step and read APIs.
    # Skip the embedded heap-size assertion: the host has stub RTOS types.
    fragments = [lines[9:25], lines[28:45], lines[101:142], lines[208:259]]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "pages.c").write_bytes((HERE / "SirinEmbedOS日志页对读.c").read_bytes())
        unit = path / "service.c"
        service_code = "".join(line for fragment in fragments for line in fragment)
        unit.write_text(STUBS + service_code + SCENARIO, encoding="utf-8")
        subprocess.run([
            args.cc, "-I" + str(args.src / "Include"), "-I" + str(folder),
            str(folder / "blackbox_ring.c"), str(args.src / "Source/Core/CRC32.c"), "-run", str(unit)
        ], check=True)


if __name__ == "__main__":
    main()
