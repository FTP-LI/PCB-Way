"""Recompute the LinkZap IcapA example from the archived 663c369 source tree.
Usage: python LinkZap采样复算.py [path to the author's checkout]
Only reads text. No hardware, compiler or external Python packages required.
"""
from pathlib import Path
import hashlib
import sys

root = (Path(sys.argv[1]) if len(sys.argv) > 1 else
        Path(__file__).resolve().parents[1] / '资料归档/机器人硬件番外/长安大学VGD/663c369')


def read(path):
    data = path.read_bytes()
    print(path.relative_to(root), hashlib.sha256(data).hexdigest())
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('gb18030')


def filtered(raw, count):
    # Arithmetic signed shifts as in the target example. The accumulator
    # retains its low bits even if the reported +/-1 code is suppressed.
    total = 0
    for tick in range(1, count + 1):
        total += raw - 2048 - (total >> 4)
        code = total >> 4
        yield tick, total, code if abs(code) > 1 else 0


def main():
    configs = list(root.rglob('PI-ILoop.ioc'))
    if len(configs) != 2:
        raise ValueError('Expected one configuration from each board')
    periods = []
    for cfg in configs:
        config = dict(line.split('=', 1) for line in read(cfg).splitlines() if '=' in line)
        timer = int(config['RCC.APB1TimFreq_Value'])
        psc = int(config['TIM3.Prescaler'])
        arr = int(config['TIM3.Period'])
        timing = ''.join(read(cfg.parent / 'Core/Src/tim.c').split())
        if f'htim3.Init.Prescaler={psc};' not in timing or f'htim3.Init.Period={arr};' not in timing:
            raise ValueError('Timer configuration mismatch')
        periods.append((psc + 1) * (arr + 1) / timer)
    if periods != [0.005156765625] * 2:
        raise ValueError(periods)
    target = next(cfg.parent for cfg in configs if '被矫正' in str(cfg.relative_to(root)))
    src = ''.join(read(target / 'Core/Src/function.c').split())
    for statement in ('SADC.IcapA=(((int32_t)ADC_RESULT[5]-2048)*4096)>>12;',
                      'IcapA_AvgSum=IcapA_AvgSum+SADC.IcapA-(IcapA_AvgSum>>4);',
                      'SADC.IcapA_Avg=IcapA_AvgSum>>4;',
                      'cal_adc_IcapA_P[idx]=SADC.IcapA_Avg;'):
        if statement not in src:
            raise ValueError(statement)
    print('TIM3 in seconds, 1 / 600 / 400 / 401 periods:', [n * periods[0] for n in (1,600,400,401)])
    for raw in (2296, 2002, 1800):
        print('DMA', raw, '(tick, accumulator, stored code)')
        print([row for row in filtered(raw, 600) if row[0] in (1,2,16,32,64,100,600)])
    for raw in range(4096):
        code = list(filtered(raw, 200))[-1][2]
        expected = raw - 2048 if abs(raw - 2048) > 1 else 0
        if code != expected:
            raise ValueError((raw, code, expected))
    print('4096 constant inputs verified, zero initial state, 200 updates each.')


if __name__ == '__main__':
    main()
