# 센서 라즈베리파이에서 PCF8591 값을 눈으로 확인하는 스크립트
# 실행: python3 sensor_check.py
# 멈추려면 Ctrl+C를 누르세요.
#
# 공기 중일 때, 손소독제나 가스를 가까이 댔을 때 값이 어떻게 변하는지 봅니다.
# (나중에 '주의', '위험' 기준값을 정할 때 이 값을 참고합니다.)

from time import sleep

from sensor import PCF8591, value_to_voltage

CHANNEL = 0      # 가스 센서를 연결한 채널 (IN0)
INTERVAL = 1     # 몇 초마다 읽을지
VREF = 3.3       # PCF8591 전원 전압 (3.3V로 연결했으므로 3.3)

adc = PCF8591()

print("채널 IN" + str(CHANNEL) + " 값을 " + str(INTERVAL) + "초마다 읽습니다. (Ctrl+C로 멈춤)")
print("처음 몇 분은 센서가 예열되는 중이라 값이 높거나 흔들릴 수 있습니다.")

try:
    while True:
        try:
            value = adc.read(CHANNEL)
        except OSError:
            # 선이 빠졌거나 연결이 불안정할 때
            print("읽기 실패: SDA/SCL 선과 전원 연결을 확인하세요.")
            sleep(INTERVAL)
            continue

        voltage = value_to_voltage(value, VREF)
        bar = "#" * (value // 8)  # 값이 클수록 막대가 길어짐
        print("값: {:3d}  전압: {:.2f}V  {}".format(value, voltage, bar))
        sleep(INTERVAL)

except KeyboardInterrupt:
    # Ctrl+C를 누르면 여기로 옴
    print("\n중단했습니다.")

finally:
    # 어떻게 끝나든 항상 실행됨
    adc.close()
    print("I2C 버스를 닫았습니다.")
