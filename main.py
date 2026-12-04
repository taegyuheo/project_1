# 가스 센서 값과 버튼으로 LED, 부저, 서보를 제어하는 실행 파일
# 실행: python3 main.py   (프로젝트 폴더에서)
# 멈추려면 Ctrl+C를 누르세요.

from time import sleep

from actuators import Buzzer, Led, Servo, actuators_config as acfg
from sensor import PCF8591, Switch, sensor_config as scfg

# 가스 센서 기준값 (0~255). 예시이므로 tests/gas_test.py로 확인한 뒤 바꾸세요.
GAS_LIMIT = 150

# 1) 객체 만들기: 핀 번호는 config에서 가져옵니다
led = Led(acfg.RED_PIN, acfg.GREEN_PIN, acfg.YELLOW_PIN)  # 순서: 빨강, 초록, 노랑
buzzer = Buzzer(acfg.BUZZER_PIN, speeds=acfg.BUZZER_SPEEDS)
servo = Servo(acfg.SERVO_PIN, min_pulse=acfg.SERVO_MIN_PULSE, max_pulse=acfg.SERVO_MAX_PULSE)
switch = Switch(scfg.SWITCH_PIN)
adc = PCF8591(bus_number=scfg.I2C_BUS)

# 2) try 안에서 동작시키기
try:
    while True:
        gas = adc.read(scfg.GAS_CHANNEL)  # 가스 센서 값 (0~255)

        if gas > GAS_LIMIT:
            # 위험: 빨강 깜빡임 + 빠른 부저
            led.blink("red")
            buzzer.beep("fast")
        elif switch.was_pressed():
            # 버튼을 누르면: 초록 켜짐 + 서보 90도
            led.on("green")
            buzzer.off()
            servo.move(90)
            sleep(1)  # 서보가 움직일 시간을 줌
        else:
            # 평상시: 노랑 깜빡임 + 서보 0도
            led.blink("yellow")
            buzzer.off()
            servo.move(0)

        print(gas, led.status(), servo.status())
        sleep(0.5)  # CPU를 다 쓰지 않게 잠깐 쉼

except KeyboardInterrupt:  # Ctrl+C로 멈출 때
    print("중단했습니다.")

# 3) 무슨 일이 있어도 마지막에 핀을 반납
finally:
    led.close()
    buzzer.close()
    servo.close()
    switch.close()
    adc.close()
