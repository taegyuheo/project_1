# MQTT로 받은 데이터를 그대로 화면에 출력하는 확인용 스크립트
# 실행: python3 tests/mqtt_test.py   (프로젝트 폴더에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 브로커에 접속해서 토픽(communication2/communication2_config.py의 TOPIC)을 받고,
# 새 메시지가 올 때마다 내용을 출력합니다. 분석이나 판단은 하지 않고 받은 그대로 보여 줍니다.
# JSON이면 보기 좋게 정리해서, 아니면 받은 글자 그대로 출력합니다.
#
# 아무것도 안 나오면: 브로커 주소(BROKER_HOST)와 토픽 이름(TOPIC)이 맞는지 확인하세요.
#
# 필요한 라이브러리: pip install paho-mqtt

import json
import os
import sys
from time import sleep

# tests 폴더 안에서 실행해도 상위 폴더(프로젝트 폴더)의 communication2를 가져올 수 있게 함
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from communication2.mqtt_client import MqttClient

# 몇 초마다 새 메시지가 왔는지 확인할지
CHECK_INTERVAL = 0.2

# 메시지를 아직 못 받았을 때 몇 초마다 안내할지
WAITING_NOTICE_SECONDS = 5


def payload_to_text(payload):
    """받은 메시지(bytes)를 화면에 보여 줄 글자로 바꾼다. JSON이면 보기 좋게 정리한다."""
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return "(글자로 읽을 수 없는 데이터) " + repr(payload)[:200]

    try:
        return json.dumps(json.loads(text), ensure_ascii=False, indent=2)
    except ValueError:
        return text   # JSON이 아니면 받은 글자 그대로


mqtt = MqttClient()

try:
    mqtt.start()
except OSError as e:
    print("접속 실패: " + str(e))
    print("communication2_config.py의 BROKER_HOST가 맞는지, 브로커(mosquitto)가 실행 중인지 확인하세요.")
    raise SystemExit(1)

print("받은 데이터를 출력합니다. (Ctrl+C로 멈춤)")

last_count = 0   # 지금까지 출력한 메시지 수 (새 메시지가 왔는지 알아내려고)
waited = 0.0     # 메시지를 기다린 시간 (안내를 가끔만 하려고)

try:
    while True:
        count = mqtt.count()
        if count != last_count:
            last_count = count
            waited = 0.0
            payload, age = mqtt.latest()
            print("[받음 {}] 토픽 '{}'  {:.1f}초 전".format(count, mqtt.topic, age))
            print(payload_to_text(payload))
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
