# A(브로커 라즈베리파이)에서 실행하는 진입점
# 실행: python3 main.py   (프로젝트 폴더에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 하는 일 (READ_INTERVAL초마다 반복)
#   1. 브로커에서 받아 둔 가장 최근 카메라 상태와 가스 상태를 가져온다.
#   2. 두 상태로 LED, 부저, 환풍기, 워터펌프(펌프 1)를 제어한다.
#
# 가스 센서는 이 프로그램이 읽지 않습니다. 같은 A 파이에서 gas_sender.py를 따로 실행해 두어야 합니다.
#   (communication 폴더 안에서 python3 gas_sender.py)
#
# 규칙은 communication/communication_config.py, 핀 번호는 devices/devices_config.py를 따릅니다.
# 필요한 라이브러리: pip install paho-mqtt

import os
import sys
from time import sleep

# communication 폴더 안의 파일(camera_receiver, controller, communication_config)을 바로 가져올 수 있게 함
# (그 파일들이 서로 `import communication_config`처럼 짧은 이름으로 가져오기 때문)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "communication"))

from devices import devices_config as dev_cfg
from sensor import sensor_config as sensor_cfg
import communication_config as comm_cfg
from camera_receiver import CameraReceiver, GasReceiver
from controller import Controller
from devices import Buzzer, Fan, Led, WaterPump

LABELS = {"normal": "정상", "danger": "위험"}

# 가스 센서의 원래 상태 이름 (예열 중인지 보여 주려고 따로 둠)
SENSOR_LABELS = {"warming_up": "예열 중", "normal": "정상", "danger": "위험", "error": "오류"}


def build_controller():
    light = Led(dev_cfg.RED_PIN, dev_cfg.GREEN_PIN)
    buzzer = Buzzer(dev_cfg.BUZZER_PIN, speeds=dev_cfg.BUZZER_SPEEDS)
    fan = Fan(dev_cfg.FAN_PIN)
    # 자동 제어에는 펌프 1만 연결합니다. (펌프 2는 water_pump_test.py 등에서 따로 사용)
    pump = WaterPump(dev_cfg.PUMPS["pump1"], active_high=dev_cfg.PUMP_ACTIVE_HIGH, name="pump1")
    return Controller(light, buzzer, fan, pump)


def main():
    camera_receiver = CameraReceiver()
    gas_receiver = GasReceiver()
    controller = build_controller()

    try:
        camera_receiver.start()
        gas_receiver.start()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication/communication_config.py의 BROKER_HOST가 맞는지, mosquitto가 실행 중인지 확인하세요.")
        camera_receiver.stop()
        gas_receiver.stop()
        controller.close()
        raise SystemExit(1)

    print("시작합니다. (Ctrl+C로 멈춤) 가스 메시지는 gas_sender.py가 보냅니다. 켜져 있는지 확인하세요.")

    previous = None  # 바로 앞에 출력한 내용 (바뀔 때만 출력해서 화면이 넘치지 않게 함)
    try:
        while True:
            camera_state, temperature, camera_age = camera_receiver.latest()
            gas_state, gas_value, gas_age = gas_receiver.latest()
            sensor_state = gas_receiver.latest_extra()

            result = controller.update(camera_state, camera_age, gas_state, gas_age)

            temp_text = "-" if temperature is None else str(temperature)
            gas_text = "-" if gas_value is None else str(gas_value)
            # 가스 메시지가 제때 오고 있을 때만 센서의 원래 상태(예열 중 등)를 보여 줌
            if sensor_state in SENSOR_LABELS and gas_age <= comm_cfg.GAS_TIMEOUT_SECONDS:
                gas_label = SENSOR_LABELS[sensor_state]
            else:
                gas_label = LABELS[result["gas"]]
            line = "[최종 {}] 카메라 {}({}도)  가스 {}({})  환풍기 {}  펌프 {}".format(
                LABELS[result["level"]],
                LABELS[result["camera"]], temp_text,
                gas_label, gas_text,
                "ON" if result["fan"] else "OFF",
                "ON" if result["pump"] else "OFF",
            )
            if line != previous:
                print(line)
                previous = line

            sleep(sensor_cfg.READ_INTERVAL)

    except KeyboardInterrupt:
        print("\n중단했습니다.")

    finally:
        # 어떻게 끝나든 항상 실행됨: 받기를 멈추고, 장치를 끄고 핀을 반납
        camera_receiver.stop()
        gas_receiver.stop()
        controller.close()
        print("모든 장치를 끄고 반납했습니다. 카메라 메시지 " + str(camera_receiver.count)
              + "건, 가스 메시지 " + str(gas_receiver.count) + "건을 받았습니다.")


if __name__ == "__main__":
    main()
