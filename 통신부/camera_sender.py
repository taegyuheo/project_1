# B(카메라 라즈베리파이)에서 실행: 카메라 대신 가짜 데이터를 만들어 브로커로 보냅니다.
# 실행: python3 camera_sender.py
# 멈추려면 Ctrl+C를 누르세요.
#
# 보내는 데이터(JSON) 예:
#   {"time": "2026-12-01 14:30:05", "state": "warning", "temperature": 72.5}
#
# state는 온도로 정합니다 (기준은 config.py의 WARNING_TEMP, DANGER_TEMP).
#   normal(정상) / warning(경고) / danger(위험)
#
# 가짜 온도는 20도에서 150도까지 5도씩 올라갔다가 다시 20도까지 내려오기를 반복합니다.
# (범위와 간격은 config.py의 TEMP_MIN, TEMP_MAX, TEMP_STEP)
# 실제 카메라가 준비되면 read_temperature() 부분만 실제 온도 값으로 바꾸면 됩니다.
#
# 필요한 라이브러리: pip install paho-mqtt

import json
from datetime import datetime
from time import sleep

import paho.mqtt.client as mqtt

import config as cfg


# 가짜 온도의 현재 값과 방향 (+1: 올라가는 중, -1: 내려가는 중)
_temp = cfg.TEMP_MIN - cfg.TEMP_STEP  # 첫 호출에서 TEMP_MIN부터 시작하도록
_direction = 1


def read_temperature():
    """가짜 온도를 하나 만든다. (실제 카메라에서는 여기를 바꿈)

    TEMP_MIN ~ TEMP_MAX 사이를 TEMP_STEP씩 올랐다 내렸다 반복한다.
    """
    global _temp, _direction

    _temp += _direction * cfg.TEMP_STEP
    if _temp >= cfg.TEMP_MAX:
        _temp = cfg.TEMP_MAX
        _direction = -1
    elif _temp <= cfg.TEMP_MIN:
        _temp = cfg.TEMP_MIN
        _direction = 1
    return _temp


def temperature_to_state(temp):
    """온도로 상태를 정한다. 'normal' / 'warning' / 'danger' 중 하나."""
    if temp >= cfg.DANGER_TEMP:
        return "danger"
    if temp >= cfg.WARNING_TEMP:
        return "warning"
    return "normal"


def make_data():
    temp = read_temperature()
    return {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "state": temperature_to_state(temp),
        "temperature": temp,
    }


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


client = make_client()

print("브로커 " + cfg.BROKER_HOST + ":" + str(cfg.BROKER_PORT) + " 에 접속합니다...")
try:
    client.connect(cfg.BROKER_HOST, cfg.BROKER_PORT, keepalive=60)
except OSError as e:
    print("접속 실패: " + str(e))
    print("config.py의 BROKER_HOST가 맞는지, A에서 mosquitto가 실행 중인지 확인하세요.")
    raise SystemExit(1)

# 네트워크 처리(재접속 포함)를 백그라운드 스레드에서 함
client.loop_start()

count = 0
try:
    while True:
        data = make_data()
        info = client.publish(cfg.TOPIC_CAMERA, json.dumps(data), qos=1)
        count += 1
        print("[보냄 {}] {}  (전송 {})".format(count, data, "성공" if info.rc == 0 else "실패 rc=" + str(info.rc)))
        sleep(cfg.SEND_INTERVAL)

except KeyboardInterrupt:
    print("\n중단했습니다.")

finally:
    client.loop_stop()
    client.disconnect()
    print("연결을 닫았습니다. 총 " + str(count) + "건을 보냈습니다.")
