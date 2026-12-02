# 통신 설정값 모음. 브로커 주소나 판단 기준을 바꿀 때는 이 파일만 고치면 됩니다.
# (A: 브로커 파이 = main.py, gas_sender.py / B: 카메라 파이 = camera_sender.py 가 함께 씁니다.)

# 브로커(A 라즈베리파이)의 IP 주소. A에서 hostname -I 로 확인한 값을 넣으세요.
# A에서 main.py를 돌릴 때는 "localhost"여도 됩니다.
BROKER_HOST = "192.168.20.44"
BROKER_PORT = 1883

# 카메라 데이터를 주고받는 토픽
TOPIC_CAMERA = "camera/status"

# 가스 센서 데이터를 주고받는 토픽 (gas_sender.py가 보내고, main.py가 받음. 나중에 모니터링도 여기를 구독)
TOPIC_GAS = "gas/status"

# B(카메라)가 몇 초마다 가짜 데이터를 보낼지
SEND_INTERVAL = 0.5

# 상태를 나누는 온도 기준 (섭씨). B(카메라)가 이 기준으로 상태를 정해서 보냅니다.
#   정상: DANGER_TEMP 미만
#   위험: DANGER_TEMP 이상
DANGER_TEMP = 100

# 가짜 온도가 오르내리는 범위와 한 번에 변하는 크기 (섭씨)
TEMP_MIN = 20
TEMP_MAX = 150
TEMP_STEP = 5

# ============================================================
# A(브로커 파이)의 장치 제어 규칙 (controller.py가 사용)
# ============================================================
#
# 위험 단계는 두 가지입니다: "normal"(정상) / "danger"(위험)
# 카메라와 가스 센서 중 하나라도 위험이면 '최종 단계'가 위험이 됩니다.
# LED와 부저는 최종 단계를 따르고, 환풍기는 가스, 워터펌프는 카메라(온도)만 봅니다.

# 가스 센서 상태 -> 위험 단계
# gas_sender.py가 센서 상태를 이 표로 바꿔서 보내고, controller.py도 같은 표로 받은 상태를 봅니다.
#   warming_up(예열 중)은 끝나는 정상적인 상황이라 정상으로 봅니다.
#   error(센서 오류)는 값을 믿을 수 없으므로 위험으로 봅니다.
#   표에 없는 상태가 오면 controller.py가 안전하게 위험으로 봅니다.
GAS_TO_LEVEL = {
    "warming_up": "normal",
    "normal": "normal",
    "danger": "danger",
    "error": "danger",
}

# 최종 단계 -> LED 색
LEVEL_TO_COLOR = {
    "normal": "green",
    "danger": "red",
}

# 최종 단계 -> 부저 속도 (None이면 울리지 않음). 속도 이름은 devices_config.BUZZER_SPEEDS 참고
LEVEL_TO_BUZZER = {
    "normal": None,
    "danger": "fast",
}

# 가스 단계가 여기에 들어 있으면 환풍기를 켭니다.
FAN_ON_GAS_LEVELS = ("danger",)

# 카메라가 '위험'을 이 시간(초) 이상 계속 보내면 워터펌프를 켭니다.
# (물이 나가는 장치라서, 순간적으로 튄 값에는 반응하지 않게 함)
# 카메라가 위험이 아니게 되면 바로 끕니다.
PUMP_DANGER_SECONDS = 3

# 카메라에서 이 시간(초) 동안 메시지가 없으면 카메라 단계를 '위험'으로 봅니다. (연결이 끊긴 경우 대비)
# 이때도 워터펌프는 켜지 않습니다. (신호가 끊긴 것이지 온도 위험이 확인된 것은 아니므로)
CAMERA_TIMEOUT_SECONDS = 10

# 가스 센서 메시지가 이 시간(초) 동안 없으면 가스 단계를 '위험'으로 봅니다.
# (gas_sender.py가 꺼졌거나 브로커가 멈춘 경우 경보가 조용히 사라지지 않게 함)
GAS_TIMEOUT_SECONDS = 10
