# B(카메라 라즈베리파이)에서 실행: 카메라 대신 가짜 데이터를 만들어 브로커로 보냅니다.
# 실행: python3 camera_sender.py   (communication 폴더 안에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 보내는 데이터(JSON) 예:
#   {"time": "2026-12-01 14:30:05", "state": "danger", "temperature": 105}
#
# state는 온도로 정합니다 (기준은 communication_config.py의 DANGER_TEMP).
#   normal(정상) / danger(위험)
#
# 가짜 온도는 20도에서 150도까지 5도씩 올라갔다가 다시 20도까지 내려오기를 반복합니다.
# (범위와 간격은 communication_config.py의 TEMP_MIN, TEMP_MAX, TEMP_STEP)
# 실제 카메라가 준비되면 FakeTemperature 대신 실제 온도를 주는 객체를 넘기면 됩니다.
# (read()라는 메서드로 온도를 돌려주기만 하면 됩니다.)
#
# 필요한 라이브러리: pip install paho-mqtt

import json                         # json 문자열 반한
from datetime import datetime       # 시각
from time import sleep              # 대기

import paho.mqtt.client as mqtt     # MQTT

import communication_config as cfg  # 설정 불러오기

def make_client():
    # MQTT 클라이언트를 만들어 돌려주기
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


def temperature_to_state(temp):
    """온도로 상태를 정한다. 'normal' / 'danger' 중 하나."""
    if temp >= cfg.DANGER_TEMP:
        return "danger"
    return "normal"


class FakeTemperature:
    """가짜 온도. TEMP_MIN ~ TEMP_MAX 사이를 TEMP_STEP씩 올랐다 내렸다 한다."""

    def __init__(self, low=None, high=None, step=None):
        self.low = cfg.TEMP_MIN if low is None else low
        self.high = cfg.TEMP_MAX if high is None else high
        self.step = cfg.TEMP_STEP if step is None else step
        self.temp = self.low - self.step  # 첫 read()에서 low부터 시작하도록
        self.direction = 1                # +1: 올라가는 중, -1: 내려가는 중

    def read(self):
        self.temp += self.direction * self.step
        if self.temp >= self.high:
            self.temp = self.high
            self.direction = -1
        elif self.temp <= self.low:
            self.temp = self.low
            self.direction = 1
        return self.temp


class CameraSender:
    """온도를 읽어 상태와 함께 MQTT로 보내는 클래스."""

    def __init__(self, thermometer, host=None, port=None, topic=None, interval=None):
        self.thermometer = thermometer
        self.host = cfg.BROKER_HOST if host is None else host
        self.port = cfg.BROKER_PORT if port is None else port
        self.topic = cfg.TOPIC_CAMERA if topic is None else topic
        self.interval = cfg.SEND_INTERVAL if interval is None else interval
        self.count = 0
        self.client = make_client()

    def make_data(self):
        """보낼 데이터를 하나 만든다."""
        temp = self.thermometer.read()
        return {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "state": temperature_to_state(temp),
            "temperature": temp,
        }

    def connect(self):
        print("브로커 " + self.host + ":" + str(self.port) + " 에 접속합니다...")
        self.client.connect(self.host, self.port, keepalive=60)
        # 네트워크 처리(재접속 포함)를 백그라운드 스레드에서 함
        self.client.loop_start()

    def send_once(self):
        """데이터를 한 번 만들어 보낸다."""
        data = self.make_data()
        info = self.client.publish(self.topic, json.dumps(data), qos=1)
        self.count += 1
        print("[보냄 {}] {}  (전송 {})".format(
            self.count, data, "성공" if info.rc == 0 else "실패 rc=" + str(info.rc)))

    def run(self):
        """Ctrl+C를 누를 때까지 interval마다 계속 보낸다."""
        while True:
            self.send_once()
            sleep(self.interval)

    def close(self):
        self.client.loop_stop()
        self.client.disconnect()
        print("연결을 닫았습니다. 총 " + str(self.count) + "건을 보냈습니다.")


if __name__ == "__main__":
    sender = CameraSender(FakeTemperature())
    try:
        sender.connect()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication_config.py의 BROKER_HOST가 맞는지, A에서 mosquitto가 실행 중인지 확인하세요.")
        raise SystemExit(1)

    try:
        sender.run()
    except KeyboardInterrupt:
        print("\n중단했습니다.")
    finally:
        sender.close()
