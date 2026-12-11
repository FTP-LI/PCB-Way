"""运行SirinEmbedOS的BMI088接收回调。参数为BMI088.c路径和C编译器路径。"""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

EXPECTED = "019f6f07766f36f3a74999ece1c9649018adc26eacdd6863a2516660e0e6dcc9"

STUBS = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "bmi088_registers.h"
typedef int SRNOS_SPIDevice;
typedef int SRNOS_SPIStatus;
enum {SRNOS_SPI_OK, SRNOS_BMI088_ERR_SPI, SRNOS_BMI088_OK};
enum {SRNOS_BMI088_SM_IDLE, SRNOS_BMI088_SM_ACC_READ, SRNOS_BMI088_SM_GYRO_READ,
      SRNOS_BMI088_SM_TEMP_READ};
static int s_sm_state, s_sample_ready, s_kick_pending, s_sample_start_tick;
static int s_last_status, s_spi_error_count, s_acquisition_end, s_last_sample_tick;
static int s_sample_seq;
static uint8_t s_rx[9];
static int16_t s_raw_acc[3], s_raw_gyro[3], s_raw_temp;
static void (*s_completion)(void *);
static void *s_completion_user;
#define SRNOS_LOGE(...) ((void)0)
#define SRNOS_LOGW(...) ((void)0)
#define SRNOS_BMI088DbgSync(x) ((void)0)
#define HAL_GetTick() 0
#define SRNOS_TimeGetUptimeUs() 0
static int SRNOS_BMI088KickNext(void) { s_kick_pending = 0; return 0; }
"""
CASES = r"""
int main(void) {
    const uint8_t acc[] = {0, 0xA5, 0, 0x10, 0, 0xF0, 0, 8};
    uint8_t gyro[] = {0, 0x0F, 0, 0, 0xFF, 0, 1, 0, 0};
    const uint8_t temp[] = {0, 0xA5, 0xFF, 0xE0};
    for (int trial = 0; trial < 3; trial++) {
        s_sm_state = SRNOS_BMI088_SM_ACC_READ;
        s_sample_ready = 0; s_sample_seq = 0; s_spi_error_count = 0;
        memcpy(s_rx, acc, sizeof(acc));
        SRNOS_BMI088SPICb(0, 0, SRNOS_SPI_OK);
        if (s_sm_state != SRNOS_BMI088_SM_GYRO_READ || s_sample_ready) return 1;
        gyro[1] = trial == 1 ? 0 : 0x0F;
        memcpy(s_rx, gyro, sizeof(gyro));
        SRNOS_BMI088SPICb(0, 0, SRNOS_SPI_OK);
        if (trial != 1) {
            if (s_sm_state != SRNOS_BMI088_SM_TEMP_READ || s_sample_ready) return 2;
            memcpy(s_rx, temp, sizeof(temp));
            SRNOS_BMI088SPICb(0, 0, trial == 2 ? -1 : SRNOS_SPI_OK);
        }
        printf("trial=%d ready=%d sequence=%d errors=%d\n",
               trial, s_sample_ready, s_sample_seq, s_spi_error_count);
        if (s_sample_ready != (trial == 0) || s_sample_seq != (trial == 0)
            || s_spi_error_count != (trial != 0)) return 3;
        if (trial == 0) {
            printf("acc=%d,%d,%d gyro=%d,%d,%d temp_raw=%d\n",
                   s_raw_acc[0], s_raw_acc[1], s_raw_acc[2],
                   s_raw_gyro[0], s_raw_gyro[1], s_raw_gyro[2], s_raw_temp);
            if (s_raw_acc[0] != 4096 || s_raw_acc[1] != -4096 || s_raw_acc[2] != 2048
                || s_raw_gyro[0] != -256 || s_raw_gyro[1] != 256 || s_raw_gyro[2] != 0
                || s_raw_temp != -1) return 4;
        }
    }
    return 0;
}
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="与bmi088_registers.h同目录的BMI088.c")
    parser.add_argument("cc", help="TinyCC或兼容的C99编译器")
    args = parser.parse_args()
    raw = args.source.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("源码与本次核对的提交不一致")
    lines = raw.decode().splitlines(keepends=True)
    callback = "".join(lines[744:851])
    helper = "".join(lines[59:63])
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "sample.c"
        source.write_text(STUBS + helper + callback + CASES, encoding="utf8")
        binary = Path(directory) / "sample.exe"
        subprocess.run([args.cc, "-std=c99", "-I", str(args.source.resolve().parent),
                        str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)

if __name__ == "__main__":
    main()
