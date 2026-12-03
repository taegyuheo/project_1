# 분석 결과를 눈으로 확인하는 스크립트 (communication2/analyzer.py의 analyze() 결과를 출력)
#
# 실행 방법 두 가지 (프로젝트 폴더에서)
#   python3 tests/analyzer_test.py          브로커에서 실제로 받은 메시지를 분석해서 출력 (Ctrl+C로 멈춤)
#   python3 tests/analyzer_test.py sample   브로커 없이, 예시 메시지로 분석 결과를 출력 (바로 끝남)
#
# 출력 예
#   [분석] 2026-12-02 14:30:05
#     평균 41.7도  최고 132.4도  가스 33  작업자 2명  불 1건
#     ROI roi_1: 최고 132.4도  좌표 [412.5, 288.0]
#     작업자: 좌표 [305.2, 410.8]  신뢰도 0.91  라벨 worker
#     불: 좌표 [415.0, 290.3]  신뢰도 0.87  라벨 fire
#     경고: ...
#
# 위험 판단은 하지 않고, 메시지에서 값을 제대로 꺼냈는지만 확인합니다.
# 브로커에서 받을 때는 communication2/communication2_config.py의 브로커 주소와 토픽을 따릅니다.
#
# 필요한 라이브러리: pip install paho-mqtt   (sample로 실행할 때는 필요 없음)

import json
import os
import sys
from time import sleep

# tests 폴더 안에서 실행해도 상위 폴더(프로젝트 폴더)의 communication2를 가져올 수 있게 함
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from communication2.analyzer import analyze

# 몇 초마다 새 메시지가 왔는지 확인할지
CHECK_INTERVAL = 0.2

# 메시지를 아직 못 받았을 때 몇 초마다 안내할지
WAITING_NOTICE_SECONDS = 5

# sample로 실행할 때 쓰는 예시 메시지들 (이름, 메시지)
SAMPLES = [
    ("정상 메시지", {
        "time": "2026-12-02 14:30:05",
        "candidates": [
            {"roi_id": "roi_1", "bbox": [412.5, 288.0], "max_temp": 132.4},
            {"roi_id": "roi_2", "bbox": [120.0, 340.5], "max_temp": 78.9},
        ],
        "avg_temp": 41.7,
        "gas": 33,
        "workers": [
            {"bbox": [305.2, 410.8], "conf": 0.91, "label": "worker"},
            {"bbox": [520.0, 395.5], "conf": 0.84, "label": "worker"},
        ],
        "fires": [{"bbox": [415.0, 290.3], "conf": 0.87, "label": "fire"}],
    }),
    ("감지된 것이 없는 메시지", {
        "time": "2026-12-02 14:30:06",
        "candidates": [],
        "avg_temp": 30.2,
        "gas": 41,
        "workers": [],
        "fires": [],
    }),
    ("일부 항목이 이상한 메시지", {
        "time": "2026-12-02 14:30:07",
        "candidates": ["잘못된 항목", {"roi_id": "roi_1", "bbox": [1.0, 2.0], "max_temp": 55.0}],
        "avg_temp": "abc",
        "workers": "없음",
        "fires": [],
    }),
]


def value_text(value, unit=""):
    """값을 화면에 보여 줄 글자로 바꾼다. 값이 없으면 "-"."""
    if value is None:
        return "-"
    return str(value) + unit


def show_result(result):
    """analyze()가 돌려준 결과를 화면에 보여 준다."""
    if not result["ok"]:
        print("[분석] 해석 실패: " + str(result["error"]))
        return

    print("[분석] " + str(result["time"]))
    print("  평균 {}  최고 {}  가스 {}  작업자 {}명  불 {}건".format(
        value_text(result["avg_temp"], "도"),
        value_text(result["max_temp"], "도"),
        value_text(result["gas"]),
        result["worker_count"],
        result["fire_count"],
    ))
    for candidate in result["candidates"]:
        print("  ROI {}: 최고 {}  좌표 {}".format(
            candidate["roi_id"], value_text(candidate["max_temp"], "도"), candidate["bbox"]))
    for worker in result["workers"]:
        print("  작업자: 좌표 {}  신뢰도 {}  라벨 {}".format(worker["bbox"], worker["conf"], worker["label"]))
    for fire in result["fires"]:
        print("  불: 좌표 {}  신뢰도 {}  라벨 {}".format(fire["bbox"], fire["conf"], fire["label"]))
    for warning in result["warnings"]:
        print("  경고: " + warning)


def run_sample():
    """브로커 없이 예시 메시지들을 분석해서 보여 준다."""
    for name, message in SAMPLES:
        print("=== " + name)
        show_result(analyze(json.dumps(message).encode("utf-8")))
        print()


def run_mqtt():
    """브로커에서 메시지를 받아, 새 메시지가 올 때마다 분석 결과를 보여 준다."""
    # paho-mqtt가 없는 PC에서도 sample은 실행되도록, 여기서 가져옴
    from communication2.mqtt_client import MqttClient

    mqtt = MqttClient()

    try:
        mqtt.start()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication2_config.py의 BROKER_HOST가 맞는지, 브로커(mosquitto)가 실행 중인지 확인하세요.")
        raise SystemExit(1)

    print("받은 메시지를 분석해서 출력합니다. (Ctrl+C로 멈춤)")

    last_count = 0   # 지금까지 분석한 메시지 수 (새 메시지가 왔는지 알아내려고)
    waited = 0.0     # 메시지를 기다린 시간 (안내를 가끔만 하려고)
    try:
        while True:
            count = mqtt.count()
            if count != last_count:
                last_count = count
                waited = 0.0
                payload, age = mqtt.latest()
                print("[받음 {}] {:.1f}초 전".format(count, age))
                show_result(analyze(payload))
            elif count == 0:
                waited += CHECK_INTERVAL
                if waited >= WAITING_NOTICE_SECONDS:
                    print("아직 메시지를 못 받았습니다. 토픽 '" + mqtt.topic + "'을 확인하세요.")
                    waited = 0.0

            sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print("\n중단했습니다.")

    finally:
        # 어떻게 끝나든 항상 실행됨
        mqtt.stop()
        print("연결을 닫았습니다. 총 " + str(mqtt.count()) + "건을 받았습니다.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sample":
        run_sample()
    else:
        run_mqtt()
