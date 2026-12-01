# A(브로커 라즈베리파이)에서 실행: B(카메라)가 보낸 상태를 받아 LED(신호등)를 켭니다.
# 실행: python3 judge_receiver.py   (통신부 폴더 안에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 받는 데이터(JSON) 예:
#   {"time": "2026-12-01 14:30:05", "state": "warning", "temperature": 72.5}
#
# 상태에 따라 LED가 켜집니다 (config.py의 STATE_TO_COLOR).
#   normal(정상) → 초록 / warning(경고) → 노랑 / danger(위험) → 빨강
# LED 핀 번호는 프로젝트 폴더의 devices_config.py를 따릅니다.
#
# 받은 내용은 화면에 출력합니다.
#
# 필요한 라이브러리: pip install paho-mqtt

import json
import os
import sys

import paho.mqtt.client as mqtt

# 통신부 폴더 안에서 실행해도 상위 폴더(프로젝트 폴더)의 devices를 가져올 수 있게 함
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config as cfg
import devices_config as dev_cfg
from devices import TrafficLight

LABELS = {"normal": "정상", "warning": "경고", "danger": "위험"}


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


light = TrafficLight(dev_cfg.RED_PIN, dev_cfg.YELLOW_PIN, dev_cfg.GREEN_PIN)

count = 0


def on_connect(client, userdata, flags, reason_code, properties=None):
    # 1.x에서는 reason_code 자리에 정수가 들어옴 (0이 성공)
    if getattr(reason_code, "is_failure", None) is not None:
        failed = reason_code.is_failure
    else:
        failed = reason_code != 0
    if failed:
        print("브로커 접속 실패: " + str(reason_code))
        return
    # 재접속될 때마다 구독이 풀리므로 여기서 구독함
    client.subscribe(cfg.TOPIC_CAMERA, qos=1)
    print("접속했습니다. '" + cfg.TOPIC_CAMERA + "' 토픽을 기다립니다. (Ctrl+C로 멈춤)")


def on_message(client, userdata, msg):
    global count

    try:
        data = json.loads(msg.payload.decode("utf-8"))
        state = data["state"]
        temperature = data.get("temperature", "")
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        # 형식이 틀린 메시지는 건너뜀 (LED는 그대로)
        print("[무시] 형식이 맞지 않는 메시지: " + str(msg.payload[:100]) + " (" + str(e) + ")")
        return

    color = cfg.STATE_TO_COLOR.get(state)
    if color is None:
        # 모르는 상태 값이면 LED를 바꾸지 않음
        print("[무시] 알 수 없는 상태: " + str(state))
        return

    light.on(color)

    count += 1

    print("[{}] 온도 {}도  LED {}  (보낸 시각 {})".format(
        LABELS[state], temperature, color, data.get("time", "?")))


client = make_client()
client.on_connect = on_connect
client.on_message = on_message

print("브로커 " + cfg.BROKER_HOST + ":" + str(cfg.BROKER_PORT) + " 에 접속합니다...")
try:
    client.connect(cfg.BROKER_HOST, cfg.BROKER_PORT, keepalive=60)
except OSError as e:
    print("접속 실패: " + str(e))
    print("config.py의 BROKER_HOST가 맞는지, mosquitto가 실행 중인지 확인하세요.")
    light.close()
    raise SystemExit(1)

try:
    client.loop_forever()  # 메시지가 올 때마다 on_message가 호출됨

except KeyboardInterrupt:
    print("\n중단했습니다.")

finally:
    client.disconnect()
    light.close()  # LED를 끄고 핀을 반납
    print("총 " + str(count) + "건을 받았습니다.")
