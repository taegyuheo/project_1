# A(브로커 라즈베리파이)에서 쓰는 MQTT 수신 클래스
# 카메라(B)와 가스 센서가 보낸 메시지를 받아서, 가장 최근 상태만 기억해 둡니다.
# (장치는 직접 건드리지 않습니다. 장치 제어는 controller.py가 합니다.)
#
# 받는 데이터(JSON) 예:
#   카메라: {"time": "2026-12-02 14:30:05", "state": "danger", "temperature": 105}
#   가스:   {"time": "2026-12-02 14:30:05", "gas": 32.0}      (값만 옴. 읽기 실패면 "gas": null)
#
# 사용 방법 (카메라와 가스 모두 똑같음)
#   receiver = CameraReceiver()      가스는 GasReceiver()
#   receiver.start()                 브로커에 접속하고 백그라운드에서 받기 시작
#   state, value, age = receiver.latest()   value는 카메라면 온도, 가스면 가스 값
#   receiver.stop()
#
# 가스 메시지에는 state가 없어서 state는 항상 None입니다. 값(value)과 받은 메시지 수(count)를 쓰세요.
# 값이 숫자가 아니거나 없으면 None으로 저장합니다. (메시지는 버리지 않음)
#
# 필요한 라이브러리: pip install paho-mqtt

import json
import threading
from time import monotonic

import paho.mqtt.client as mqtt

import communication_config as cfg

VALID_STATES = ("normal", "danger")


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


def to_number(value):
    """숫자(정수, 소수)면 그대로, 아니면 None을 돌려준다. (True/False도 숫자로 보지 않음)"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def parse_message(payload, value_key="temperature", use_state=True):
    """받은 바이트를 (상태, 값)으로 바꾼다. JSON이 아니면 ValueError를 낸다.

    value_key: 값이 들어 있는 이름. 카메라는 "temperature", 가스는 "gas"
    use_state: True면 "state"가 있어야 하고 normal/danger여야 함 (카메라).
               False면 state가 없는 메시지(가스)이고, 상태는 None으로 돌려줌.
    값이 없거나 숫자가 아니면 메시지를 버리지 않고 None으로 둡니다.
    """
    try:
        # json -> dict로 변환
        data = json.loads(payload.decode("utf-8"))
        value = to_number(data.get(value_key))
        state = data["state"] if use_state else None
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise ValueError("형식이 맞지 않는 메시지: " + repr(payload[:100])) from e

    if use_state and state not in VALID_STATES:
        raise ValueError("알 수 없는 상태: " + repr(state))
    return state, value


class StateReceiver:
    """토픽 하나에서 가장 최근 상태를 보관하는 클래스. CameraReceiver, GasReceiver가 이걸 물려받음."""

    def __init__(self, topic, value_key, use_state=True, host=None, port=None, clock=None):
        self.host = cfg.BROKER_HOST if host is None else host
        self.port = cfg.BROKER_PORT if port is None else port
        self.topic = topic
        self.value_key = value_key
        self.use_state = use_state
        # clock: 현재 시간을 주는 함수 (평소에는 실제 시간, 테스트에서는 가짜 시계)
        self.clock = monotonic if clock is None else clock

        self.count = 0                      # 정상적으로 받은 메시지 수
        self._lock = threading.Lock()       # MQTT 스레드와 메인 스레드가 동시에 접근하므로
        self._state = None                  # 마지막으로 받은 상태 (아직 없으면 None)
        self._value = None                  # 마지막으로 받은 값 (카메라는 온도, 가스는 가스 값)
        self._received_at = self.clock()    # 마지막으로 받은 시각 (받기 전에는 시작 시각)

        self.client = make_client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def start(self):
        """브로커에 접속하고 백그라운드에서 받기 시작한다. 접속에 실패하면 OSError."""
        print("브로커 " + self.host + ":" + str(self.port) + " 에 접속합니다...")
        # 브로커 접속
        self.client.connect(self.host, self.port, keepalive=60)
        # 백그라운드에서 메시지 수신 시작
        self.client.loop_start()  # 메시지는 뒤쪽 스레드에서 받음 (재접속도 알아서 함)

    def stop(self):
        # 백그라운드에서 메시지 수신 종료
        self.client.loop_stop()
        # 브로커 끊기
        self.client.disconnect()

    def latest(self):
        """(마지막 상태, 마지막 값, 마지막으로 받은 뒤 지난 초)를 돌려준다.

        아직 한 번도 못 받았으면 상태와 값은 None이고, 지난 시간은 시작한 뒤의 시간이다.
        """
        with self._lock:
            return self._state, self._value, self.clock() - self._received_at

    def handle_payload(self, payload):
        """받은 메시지 하나를 처리한다. 형식이 틀리면 무시하고 False를 돌려준다."""
        try:
            state, value = parse_message(payload, self.value_key, self.use_state)
        except ValueError as e:
            print("[무시] " + str(e))
            return False

        with self._lock:
            self._state = state
            self._value = value
            self._received_at = self.clock()
            self.count += 1
        return True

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
        # 재접속될 때마다 구독이 풀리므로 여기서 구독함
        client.subscribe(self.topic, qos=1)
        print("접속했습니다. '" + self.topic + "' 토픽을 기다립니다.")

    def on_message(self, client, userdata, msg):
        self.handle_payload(msg.payload)


class CameraReceiver(StateReceiver):
    """카메라가 보낸 가장 최근 상태와 온도를 보관하는 클래스."""

    def __init__(self, host=None, port=None, topic=None, clock=None):
        topic = cfg.TOPIC_CAMERA if topic is None else topic
        super().__init__(topic, "temperature", host=host, port=port, clock=clock)


class GasReceiver(StateReceiver):
    """가스 센서가 보낸 가장 최근 상태와 가스 값을 보관하는 클래스."""

    def __init__(self, host=None, port=None, topic=None, clock=None):
        topic = cfg.TOPIC_GAS if topic is None else topic
        super().__init__(topic, "gas", use_state=False, host=host, port=port, clock=clock)
