# B(카메라 라즈베리파이)에서 실행: 카메라 대신 가짜 데이터를 만들어 브로커로 보냅니다.
# 실행: python3 camera_sender.py
# 멈추려면 Ctrl+C를 누르세요.
#
# 보내는 데이터(JSON) 예:
#   {"time": "2026-12-01 14:30:05", "person_count": 2, "motion_level": 35}
#
# 정상, 경고, 위험 구간이 골고루 나오도록 motion_level을 무작위로 만듭니다.
# 실제 카메라가 준비되면 make_fake_data() 부분만 카메라 분석 결과로 바꾸면 됩니다.
#
# 필요한 라이브러리: pip install paho-mqtt

import json
import random
from datetime import datetime
from time import sleep

import paho.mqtt.client as mqtt

import config as cfg


def make_fake_data():
    """가짜 카메라 데이터를 하나 만든다."""
    # 대략 정상 60%, 경고 25%, 위험 15% 비율로 나오게 함
    pick = random.random()
    if pick < 0.60:
        motion = random.randint(0, cfg.WARNING_LEVEL - 1)
    elif pick < 0.85:
        motion = random.randint(cfg.WARNING_LEVEL, cfg.DANGER_LEVEL - 1)
    else:
        motion = random.randint(cfg.DANGER_LEVEL, 100)

    return {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "person_count": random.randint(0, 5),
        "motion_level": motion,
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
        data = make_fake_data()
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
