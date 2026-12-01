# A(브로커 라즈베리파이)에서 실행: B(카메라)가 보낸 데이터를 받아 정상/경고/위험을 판단합니다.
# 실행: python3 judge_receiver.py
# 멈추려면 Ctrl+C를 누르세요.
#
# 판단 기준은 config.py의 WARNING_LEVEL, DANGER_LEVEL을 따릅니다.
# 판단 결과는 화면에 출력하고, 통신부/logs/camera_날짜_시각.csv 에도 저장합니다.
#
# 필요한 라이브러리: pip install paho-mqtt

import csv
import json
import os
from datetime import datetime

import paho.mqtt.client as mqtt

import config as cfg

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), cfg.LOG_DIR_NAME)
HEADER = ["받은시각", "보낸시각", "사람수", "움직임", "판단"]

LABELS = {"normal": "정상", "warning": "경고", "danger": "위험"}


def judge(motion_level):
    """motion_level 값으로 상태를 판단한다. 'normal' / 'warning' / 'danger' 중 하나."""
    if motion_level >= cfg.DANGER_LEVEL:
        return "danger"
    if motion_level >= cfg.WARNING_LEVEL:
        return "warning"
    return "normal"


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


os.makedirs(LOG_DIR, exist_ok=True)
file_path = os.path.join(LOG_DIR, "camera_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")

# utf-8-sig: 엑셀에서 한글이 깨지지 않게 하는 인코딩
log_file = open(file_path, "w", newline="", encoding="utf-8-sig")
writer = csv.writer(log_file)
writer.writerow(HEADER)
log_file.flush()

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
        motion = float(data["motion_level"])
    except (ValueError, KeyError, TypeError) as e:
        # 형식이 틀린 메시지는 판단하지 않고 건너뜀
        print("[무시] 형식이 맞지 않는 메시지: " + str(msg.payload[:100]) + " (" + str(e) + ")")
        return

    state = judge(motion)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    writer.writerow([now, data.get("time", ""), data.get("person_count", ""), motion, state])
    log_file.flush()  # 전원이 갑자기 꺼져도 지금까지 값이 남도록 바로 저장
    count += 1

    print("[{}] 움직임 {:g}  사람 {}명  (보낸 시각 {})".format(
        LABELS[state], motion, data.get("person_count", "?"), data.get("time", "?")))


client = make_client()
client.on_connect = on_connect
client.on_message = on_message

print("저장 파일: " + file_path)
print("브로커 " + cfg.BROKER_HOST + ":" + str(cfg.BROKER_PORT) + " 에 접속합니다...")
try:
    client.connect(cfg.BROKER_HOST, cfg.BROKER_PORT, keepalive=60)
except OSError as e:
    print("접속 실패: " + str(e))
    print("config.py의 BROKER_HOST가 맞는지, mosquitto가 실행 중인지 확인하세요.")
    log_file.close()
    raise SystemExit(1)

try:
    client.loop_forever()  # 메시지가 올 때마다 on_message가 호출됨

except KeyboardInterrupt:
    print("\n중단했습니다.")

finally:
    client.disconnect()
    log_file.close()
    print("총 " + str(count) + "건을 판단했습니다.")
    print("저장 파일: " + file_path)
