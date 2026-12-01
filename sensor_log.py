# 센서 라즈베리파이에서 가스 센서 값을 CSV 파일로 저장하는 스크립트
# 실행: python3 sensor_log.py [메모]
#   예) python3 sensor_log.py 공기중
#       python3 sensor_log.py "라이터 가스 3초 분사, 외부전원"
# 멈추려면 Ctrl+C를 누르세요.
#
# 저장 위치: logs/gas_날짜_시각.csv (엑셀에서 바로 열 수 있음)
# 저장 항목: 시각, 경과 시간(초), 원시값, 전압, 평균, 평균 전압, 상태, 메모
#   - 원시값: 이번에 읽은 0~255 값 (읽기에 실패한 줄은 비워 둠)
#   - 평균: 상태 판정에 쓰는 최근 평균 값
#   - 메모: 실행할 때 적은 조건 (센서 전원 방식, 가스 종류 등)
#
# 읽는 간격, 채널, 기준값은 sensor_check.py와 같이 sensor_config.py를 따릅니다.

import csv
import os
import sys
from datetime import datetime
from time import monotonic, sleep

import sensor_config as cfg
from sensor import GasSensor, PCF8591, value_to_voltage

# 저장할 폴더 (이 파일이 있는 폴더 아래의 logs)
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")

HEADER = ["시각", "경과(초)", "원시값", "전압(V)", "평균", "평균전압(V)", "상태", "메모"]

# 실행할 때 적은 메모 (없으면 빈 칸)
memo = " ".join(sys.argv[1:])

os.makedirs(LOG_DIR, exist_ok=True)
file_name = "gas_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv"
file_path = os.path.join(LOG_DIR, file_name)

adc = PCF8591()
gas = GasSensor(
    adc,
    channel=cfg.GAS_CHANNEL,
    thresholds=cfg.GAS_THRESHOLDS,
    average_count=cfg.AVERAGE_COUNT,
    warmup_seconds=cfg.WARMUP_SECONDS,
    max_failures=cfg.MAX_READ_FAILURES,
)

print("저장 파일: " + file_path)
print("채널 IN" + str(cfg.GAS_CHANNEL) + "을 " + str(cfg.READ_INTERVAL) + "초마다 읽어 저장합니다. (Ctrl+C로 멈춤)")
print("처음 " + str(cfg.WARMUP_SECONDS) + "초는 예열 시간입니다. (값은 저장하고, 상태만 warming_up으로 기록)")

start = monotonic()
count = 0

# utf-8-sig: 엑셀에서 한글이 깨지지 않게 하는 인코딩
with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(HEADER)

    try:
        while True:
            state = gas.update()
            average = gas.average

            # 이번 읽기가 성공했을 때만 원시값이 있음 (실패하면 failures가 1 이상)
            if gas.failures == 0 and gas.values:
                raw = gas.values[-1]
                raw_voltage = round(value_to_voltage(raw, cfg.VREF), 3)
            else:
                raw = ""
                raw_voltage = ""

            if average is None:
                avg_text = ""
                avg_voltage = ""
            else:
                avg_text = round(average, 1)
                avg_voltage = round(value_to_voltage(average, cfg.VREF), 3)

            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                round(monotonic() - start, 2),
                raw,
                raw_voltage,
                avg_text,
                avg_voltage,
                state,
                memo,
            ])
            f.flush()  # 전원이 갑자기 꺼져도 지금까지 값이 남도록 바로 저장
            count += 1

            print("[{}] 원시값: {}  평균: {}  ({}번째 저장)".format(state, raw, avg_text, count))

            sleep(cfg.READ_INTERVAL)

    except KeyboardInterrupt:
        # Ctrl+C를 누르면 여기로 옴
        print("\n중단했습니다.")

    finally:
        # 어떻게 끝나든 항상 실행됨
        adc.close()
        print("I2C 버스를 닫았습니다. 총 " + str(count) + "줄을 저장했습니다.")
        print("저장 파일: " + file_path)
