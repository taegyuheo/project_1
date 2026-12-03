# 센서 라즈베리파이(B)에서 실행: 가스 센서 값을 읽어서 그대로 브로커로 보냅니다.
# 실행: python3 gas_sender.py   (communication 폴더 안에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 보내는 데이터(JSON) 예:
#   {"time": "2026-12-02 14:30:05", "gas": 32.0}
#
# gas는 PCF8591이 읽은 값(0~255)입니다. 읽기에 실패하면 null(None)입니다.
# 위험한지 아닌지는 판단하지 않습니다. 값을 받은 A 파이가 판단합니다.
#
# 브로커 주소, 토픽, 보내는 간격은 communication_config.py, 센서 채널(IN0)과 I2C 버스 번호는 sensor/sensor_config.py를 따릅니다.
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
from sensor import PCF8591
from sensor import sensor_config as sensor_cfg


def make_client():
    # paho-mqtt 2.x와 1.x 모두에서 동작하게 함
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


class GasSender:
    """가스 센서 값을 읽어 MQTT로 보내는 클래스. 판단은 하지 않는다."""

    def __init__(self, adc, host=None, port=None, topic=None, interval=None):
        self.adc = adc  # read(채널)로 0~255 값을 주는 객체 (PCF8591)
        self.host = cfg.BROKER_HOST if host is None else host
        self.port = cfg.BROKER_PORT if port is None else port
        self.topic = cfg.TOPIC_GAS if topic is None else topic
        self.interval = cfg.GAS_SEND_INTERVAL if interval is None else interval
        self.count = 0
        self.client = make_client()

    def read_value(self):
        """센서 값을 한 번 읽는다. 읽기에 실패하면(선이 빠짐 등) None."""
        try:
            return self.adc.read(sensor_cfg.GAS_CHANNEL)
        except OSError:
            return None

    def make_data(self):
        """보낼 데이터를 하나 만든다."""
        return {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "gas": self.read_value(),
        }

    def connect(self):
        print("브로커 " + self.host + ":" + str(self.port) + " 에 접속합니다...")
        self.client.connect(self.host, self.port, keepalive=60)
        # 네트워크 처리(재접속 포함)를 백그라운드 스레드에서 함
        self.client.loop_start()

    def send_once(self):
        """센서를 읽어 한 번 보낸다. 보내기에 실패해도 멈추지 않는다."""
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
    try:
        adc = PCF8591(bus_number=sensor_cfg.I2C_BUS)
    except OSError as e:
        print("I2C 버스 " + str(sensor_cfg.I2C_BUS) + "을(를) 열 수 없습니다: " + str(e))
        print("sensor/sensor_config.py의 I2C_BUS가 맞는지, config.txt에 I2C 설정이 있는지 확인하세요. (ls /dev/i2c*)")
        raise SystemExit(1)

    sender = GasSender(adc)

    try:
        sender.connect()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication_config.py의 BROKER_HOST가 맞는지, A에서 mosquitto가 실행 중인지 확인하세요.")
        adc.close()
        raise SystemExit(1)

    try:
        sender.run()
    except KeyboardInterrupt:
        print("\n중단했습니다.")
    finally:
        sender.close()
        adc.close()
