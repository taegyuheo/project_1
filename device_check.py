# 실제 LED, 부저, 워터펌프, 환풍기를 눈과 귀로 확인하는 스크립트
# 실행: python3 device_check.py
# 중간에 멈추려면 Ctrl+C를 누르세요.

from time import sleep

import devices_config
from devices import Buzzer, Fan, TrafficLight, WaterPump

# 장치 만들기 (핀 번호와 속도표는 devices_config.py에서 가져옴)
light = TrafficLight(
    devices_config.RED_PIN, devices_config.YELLOW_PIN, devices_config.GREEN_PIN
)
buzzer = Buzzer(devices_config.BUZZER_PIN, speeds=devices_config.BUZZER_SPEEDS)
pump = WaterPump(
    devices_config.PUMP_PIN, active_high=devices_config.PUMP_ACTIVE_HIGH
)
fan = Fan(devices_config.FAN_PIN)

try:
    print("1) 초록 LED, 부저 없음")
    light.on("green")
    buzzer.off()
    print("  ", light.status(), buzzer.status())
    sleep(5)

    print("2) 노랑 LED, 부저 느리게")
    light.on("yellow")
    buzzer.beep("slow")
    print("  ", light.status(), buzzer.status())
    sleep(5)

    print("3) 빨강 LED, 부저 빠르게")
    light.on("red")
    buzzer.beep("fast")
    print("  ", light.status(), buzzer.status())
    sleep(5)

    print("4) 다시 초록 LED, 부저 멈춤")
    light.on("green")
    buzzer.off()
    print("  ", light.status(), buzzer.status())
    sleep(5)

    # 펌프는 물 없이 오래 돌리면 고장 날 수 있으므로 짧게(2초)만 확인합니다.
    print("5) 워터펌프 켜기 (2초)")
    pump.on()
    print("  ", pump.status())
    sleep(2)

    print("6) 워터펌프 끄기")
    pump.off()
    print("  ", pump.status())
    sleep(2)

    # 바람이 거꾸로 불면 코드가 아니라 모터 선 두 가닥을 서로 바꾸세요.
    print("7) 환풍기 켜기 (3초)")
    fan.on()
    print("  ", fan.status())
    sleep(3)

    print("8) 환풍기 끄기")
    fan.off()
    print("  ", fan.status())
    sleep(2)

except KeyboardInterrupt:
    # Ctrl+C를 누르면 여기로 옴
    print("\n중단했습니다.")

finally:
    # 정상으로 끝나든, Ctrl+C로 멈추든, 오류가 나든 항상 실행됨
    light.close()
    buzzer.close()
    pump.close()
    fan.close()
    print("모든 장치를 끄고 반납했습니다.")
