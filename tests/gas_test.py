# 센서 라즈베리파이에서 가스 센서의 값과 상태(정상/주의/위험)를 눈으로 확인하는 스크립트
# 실행: python3 tests/gas_test.py
# 멈추려면 Ctrl+C를 누르세요.
#
# 공기 중일 때, 손소독제나 가스를 가까이 댔을 때 상태가 어떻게 바뀌는지 봅니다.
# 기준값이나 간격은 sensor/sensor_config.py에서 바꿀 수 있습니다.

import os
import sys
from time import sleep

# tests 폴더 안에서 실행해도 상위 폴더(프로젝트 폴더)의 sensor를 가져올 수 있게 함
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sensor import GasSensor, PCF8591, sensor_config as cfg, value_to_voltage

# 화면에 보여 줄 상태 이름
STATE_NAMES = {
    "warming_up": "예열 중",
    "normal": "정상",
    "caution": "주의",
    "danger": "위험",
    "error": "오류",
}

adc = PCF8591()
gas = GasSensor(
    adc,
    channel=cfg.GAS_CHANNEL,
    thresholds=cfg.GAS_THRESHOLDS,
    average_count=cfg.AVERAGE_COUNT,
    warmup_seconds=cfg.WARMUP_SECONDS,
    max_failures=cfg.MAX_READ_FAILURES,
)

print("채널 IN" + str(cfg.GAS_CHANNEL) + "을 " + str(cfg.READ_INTERVAL) + "초마다 읽습니다. (Ctrl+C로 멈춤)")
print("처음 " + str(cfg.WARMUP_SECONDS) + "초는 예열 시간이라 상태를 판정하지 않습니다.")

previous = None  # 바로 앞의 상태 (상태가 바뀐 순간을 알려 주기 위해 기억)

try:
    while True:
        state = gas.update()
        status = gas.status()
        name = STATE_NAMES[state]

        # 상태가 바뀐 순간에는 따로 알려 줌
        if previous is not None and state != previous:
            print(">>> 상태 변화: " + STATE_NAMES[previous] + " -> " + name)
        previous = state

        average = status["value"]

        if state == "error":
            print("현재 상태: 오류 | 읽기에 연속으로 실패했습니다. SDA/SCL 선과 전원 연결을 확인하세요.")
        elif average is None:
            # 아직 한 번도 못 읽었을 때
            print("현재 상태: " + name + " | 아직 읽은 값이 없습니다.")
        else:
            voltage = value_to_voltage(average, cfg.VREF)
            bar = "#" * int(average // 8)  # 값이 클수록 막대가 길어짐
            text = "현재 상태: {} | 평균: {:5.1f}  전압: {:.2f}V  {}".format(name, average, voltage, bar)
            if state == "warming_up":
                text += "  (예열 남은 시간 {:.0f}초)".format(gas.warmup_remaining())
            print(text)

        sleep(cfg.READ_INTERVAL)

except KeyboardInterrupt:
    # Ctrl+C를 누르면 여기로 옴
    print("\n중단했습니다.")

finally:
    # 어떻게 끝나든 항상 실행됨
    adc.close()
    print("I2C 버스를 닫았습니다.")
