# A(브로커 라즈베리파이)에서 실행: 가스 센서를 읽어 브로커로 보냅니다.
# 실행: python3 gas_sender.py   (communication 폴더 안에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 보내는 데이터(JSON) 예:
#   {"time": "2026-12-02 14:30:05", "state": "normal", "gas": 32.7, "sensor_state": "warming_up"}
#
# state는 센서 상태를 communication_config.py의 GAS_TO_LEVEL 표로 바꾼 값입니다.
#   normal(정상) / danger(위험)    예열 중(warming_up)은 정상, 센서 오류(error)는 위험
# gas는 센서가 읽은 최근 평균값(0~255)입니다. 센서 오류로 값을 못 읽었으면 null(None)입니다.
# sensor_state는 센서의 원래 상태입니다. warming_up(예열 중) / normal / danger / error
#   state는 위험 단계만 알려 주므로, 예열 중인지 여부는 sensor_state로 알 수 있습니다.
#
# main.py는 이 메시지를 받아서 장치를 제어하고, 나중에 모니터링도 같은 메시지를 가져갑니다.
# (이 프로그램을 안 켜 두면 main.py가 GAS_TIMEOUT_SECONDS 뒤에 가스를 위험으로 봅니다.)
#
# 필요한 라이브러리: pip install paho-mqtt  /  센서: sudo apt install python3-smbus

import json
import os
import sys
from datetime import datetime
from time import sleep

import paho.mqtt.client as mqtt

# 이 파일은 communication 폴더 안에 있지만, 상위 폴더(프로젝트 폴더)의 sensor를 가져올 수 있게 함
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import communication_config as cfg
from sensor import GasSensor, PCF8591
from sensor import sensor_config as sensor_cfg


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


class GasSender:
    """가스 센서를 읽어 상태와 값을 MQTT로 보내는 클래스."""

    def __init__(self, gas_sensor, host=None, port=None, topic=None, interval=None):
        self.gas_sensor = gas_sensor
        self.host = cfg.BROKER_HOST if host is None else host
        self.port = cfg.BROKER_PORT if port is None else port
        self.topic = cfg.TOPIC_GAS if topic is None else topic
        # 센서를 읽는 간격과 같은 간격으로 보냄
        self.interval = sensor_cfg.READ_INTERVAL if interval is None else interval
        self.count = 0
        self.client = make_client()

    def make_data(self):
        """센서를 한 번 읽고 보낼 데이터를 하나 만든다."""
        sensor_state = self.gas_sensor.update()
        value = self.gas_sensor.status()["value"]
        return {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            # 표에 없는 상태는 안전하게 위험으로 보냄
            "state": cfg.GAS_TO_LEVEL.get(sensor_state, "danger"),
            "gas": value,
            "sensor_state": sensor_state,
        }

    def connect(self):
        print("브로커 " + self.host + ":" + str(self.port) + " 에 접속합니다...")
        self.client.connect(self.host, self.port, keepalive=60)
        # 네트워크 처리(재접속 포함)를 백그라운드 스레드에서 함
        self.client.loop_start()

    def send_once(self):
        """센서를 읽어 데이터를 한 번 보낸다. 보내기에 실패해도 멈추지 않는다."""
        data = self.make_data()
        info = self.client.publish(self.topic, json.dumps(data), qos=1)
        self.count += 1
        print("[보냄 {}] {}  (전송 {})".format(
            self.count, data, "성공" if info.rc == 0 else "실패 rc=" + str(info.rc)))
        # 예열 중이면 언제 끝나는지 알 수 있게 남은 시간을 알려 줌
        if data["sensor_state"] == "warming_up":
            print("        예열 중: 남은 시간 {:.0f}초".format(self.gas_sensor.warmup_remaining()))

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
    adc = PCF8591()
    gas = GasSensor(
        adc,
        channel=sensor_cfg.GAS_CHANNEL,
        thresholds=sensor_cfg.GAS_THRESHOLDS,
        average_count=sensor_cfg.AVERAGE_COUNT,
        warmup_seconds=sensor_cfg.WARMUP_SECONDS,
        max_failures=sensor_cfg.MAX_READ_FAILURES,
    )
    sender = GasSender(gas)

    try:
        sender.connect()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication_config.py의 BROKER_HOST가 맞는지, mosquitto가 실행 중인지 확인하세요.")
        adc.close()
        raise SystemExit(1)

    print("가스 센서 예열 " + str(sensor_cfg.WARMUP_SECONDS) + "초 동안은 상태를 정상(normal)으로 보냅니다.")
    try:
        sender.run()
    except KeyboardInterrupt:
        print("\n중단했습니다.")
    finally:
        sender.close()
        adc.close()
