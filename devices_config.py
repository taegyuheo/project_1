# 출력 장치(신호등, 부저, 워터펌프, 환풍기) 설정값 모음. 핀 번호나 부저 속도를 바꿀 때는 이 파일만 고치면 됩니다.
# (센서 라즈베리파이에서 쓰는 설정은 sensor_config.py에 있습니다.)

# 신호등 LED 핀 (BCM 번호)
RED_PIN = 17
YELLOW_PIN = 27
GREEN_PIN = 22

# 부저 핀 (BCM 번호)
BUZZER_PIN = 23

# 워터펌프 릴레이 핀 (BCM 번호): {펌프 이름: 핀}
# 펌프를 더 쓰려면 한 줄을 추가하세요. (이름은 communication/config.py의 PUMP_RULES와 같아야 함)
PUMPS = {
    "pump1": 18,
    "pump2": 25,
}

# 릴레이 모듈이 HIGH일 때 켜지면 True, LOW일 때 켜지면 False (모든 펌프에 똑같이 적용)
# 펌프가 반대로 동작하면(켜라는데 꺼지고, 끄라는데 켜지면) 이 값을 바꾸세요.
PUMP_ACTIVE_HIGH = True

# 환풍기 핀 (BCM 번호): L293D의 IN1에 연결
FAN_PIN = 24

# 부저 속도표: {속도 이름: (울리는 시간, 쉬는 시간)}  단위는 초
# 직접 들어 보면서 숫자를 조정하세요.
BUZZER_SPEEDS = {
    "slow": (0.2, 0.8),  # 노랑(주의)일 때
    "fast": (0.1, 0.2),  # 빨강(위험)일 때
}
