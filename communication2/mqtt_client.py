# MQTT 브로커에서 토픽의 메시지를 받아 오는 클래스
# 토픽 하나를 받고, 가장 최근 메시지 하나만 보관해 둡니다.
#
# 이 클래스는 메시지 내용을 해석하지 않습니다. (JSON 해석은 다른 곳에서 합니다.)
# 그래서 메시지 형식이 바뀌어도 이 파일은 고칠 필요가 없습니다.
#
# 사용 방법
#   client = MqttClient()                       설정 파일의 토픽을 받음
#   client.start()                              브로커에 접속하고 백그라운드에서 받기 시작
#   payload, age = client.latest()
#   client.stop()
#
#   payload: 마지막으로 받은 메시지 내용 (bytes). 아직 한 번도 못 받았으면 None
#   age:     마지막으로 받은 뒤 지난 초. 아직 못 받았으면 시작한 뒤 지난 초
#
# 필요한 라이브러리: pip install paho-mqtt

import threading
from time import monotonic

import paho.mqtt.client as mqtt

from communication2 import communication2_config as cfg


def make_paho_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


class MqttClient:
    """브로커에서 토픽 하나를 받아, 가장 최근 메시지를 보관하는 클래스."""

    def __init__(self, topic=None, host=None, port=None, clock=None):
        self.host = cfg.BROKER_HOST if host is None else host
        self.port = cfg.BROKER_PORT if port is None else port
        self.topic = cfg.TOPIC if topic is None else topic

        # clock: 현재 시간을 주는 함수 (평소에는 실제 시간, 테스트에서는 가짜 시계)
        self.clock = monotonic if clock is None else clock

        # MQTT 스레드와 메인 스레드가 같은 값을 동시에 만지므로 잠금이 필요함
        self._lock = threading.Lock()
        self._payload = None                # 마지막으로 받은 메시지 내용 (아직 없으면 None)
        self._received_at = self.clock()    # 마지막으로 받은 시각 (받기 전에는 시작 시각)
        self._count = 0                     # 지금까지 받은 메시지 수

        self.client = make_paho_client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def start(self):
        """브로커에 접속하고 백그라운드에서 받기 시작한다. 접속에 실패하면 OSError."""
        print("브로커 " + self.host + ":" + str(self.port) + " 에 접속합니다...")
        self.client.connect(self.host, self.port, keepalive=cfg.KEEPALIVE_SECONDS)
        # 메시지는 뒤쪽 스레드에서 받음 (연결이 끊기면 다시 접속도 알아서 함)
        self.client.loop_start()

    def stop(self):
        """받기를 멈추고 브로커 연결을 끊는다."""
        self.client.loop_stop()
        self.client.disconnect()

    def latest(self):
        """(마지막 메시지 내용, 마지막으로 받은 뒤 지난 초)를 돌려준다.

        아직 한 번도 못 받았으면 내용은 None이고, 지난 시간은 시작한 뒤의 시간이다.
        """
        with self._lock:
            return self._payload, self.clock() - self._received_at

    def count(self):
        """지금까지 받은 메시지 수. (이 수가 바뀌었으면 새 메시지가 온 것)"""
        with self._lock:
            return self._count

    # ---- paho 콜백 ----

    def on_connect(self, client, userdata, flags, reason_code, properties=None):
        # 1.x에서는 reason_code 자리에 정수가 들어옴 (0이 성공)
        if getattr(reason_code, "is_failure", None) is not None:
            failed = reason_code.is_failure
        else:
            failed = reason_code != 0
        if failed:
            print("브로커 접속 실패: " + str(reason_code))
            return

        # 재접속될 때마다 구독이 풀리므로 접속할 때마다 구독함
        client.subscribe(self.topic, qos=cfg.QOS)
        print("접속했습니다. '" + self.topic + "' 토픽을 기다립니다.")

    def on_message(self, client, userdata, msg):
        with self._lock:
            self._payload = msg.payload
            self._received_at = self.clock()
            self._count += 1
