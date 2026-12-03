# 통신 설정값 모음. 브로커 주소나 판단 기준을 바꿀 때는 이 파일만 고치면 됩니다.
# (A: 브로커 파이 = main.py / B: 카메라·센서 파이 = camera_sender.py, gas_sender.py 가 함께 씁니다.)

# 브로커(A 라즈베리파이)의 IP 주소. A에서 hostname -I 로 확인한 값을 넣으세요.
# A에서 main.py를 돌릴 때는 "localhost"여도 됩니다.
BROKER_HOST = "192.168.20.44"
BROKER_PORT = 1883

# 카메라 데이터를 주고받는 토픽
TOPIC_CAMERA = "camera/status"

# 가스 센서 데이터를 주고받는 토픽 (gas_sender.py가 값을 보내고, main.py가 받음. 나중에 모니터링도 여기를 구독)
TOPIC_GAS = "gas/status"

# B(카메라)가 몇 초마다 가짜 데이터를 보낼지
SEND_INTERVAL = 0.5

# B(센서 파이)가 몇 초마다 가스 센서를 읽어서 보낼지 (gas_sender.py)
GAS_SEND_INTERVAL = 0.5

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

# 가스 센서는 값만 보내고, 위험한지는 A 파이의 controller.py가 gas_judge.py로 판단합니다.
# 판단 기준은 아래 GAS_* 설정입니다. (센서 값은 PCF8591 값, 0~255)

# 위험 기준값
# 평소 값은 약 32~33, 손소독제를 가까이 대면 최대 약 180까지 올라갔음
# 올라갈 때(on)와 내려올 때(off)의 기준을 다르게 둡니다. (기준선 근처에서 상태가 깜빡이지 않게)
#   위험: danger_on 이상이면 들어가고, danger_off 이하가 되어야 풀림
GAS_THRESHOLDS = {
    "danger_on": 100,
    "danger_off": 90,
}

# 최근 몇 개의 값을 평균 낼지 (값이 순간적으로 튀는 것을 줄여 줌)
GAS_AVERAGE_COUNT = 3

# 처음 가스 값을 받은 뒤 몇 초 동안은 판정하지 않을지 (예열 시간)
# 가스 메시지가 GAS_TIMEOUT_SECONDS 넘게 끊겼다 다시 오면 센서가 다시 켜진 것으로 보고 예열을 다시 합니다.
GAS_WARMUP_SECONDS = 120

# 값을 못 읽었다는 메시지(null)가 연속으로 몇 번 오면 "error"로 볼지
GAS_MAX_READ_FAILURES = 3

# gas_judge.py의 상태 -> 위험 단계
#   warming_up(예열 중)은 끝나는 정상적인 상황이라 정상으로 봅니다.
#   error(값을 못 읽음)는 값을 믿을 수 없으므로 위험으로 봅니다.
#   표에 없는 상태가 오면 안전하게 위험으로 봅니다.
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

# 최종 단계 -> 부저 속도 (None이면 울리지 않음). 속도 이름은 actuators_config.BUZZER_SPEEDS 참고
LEVEL_TO_BUZZER = {
    "normal": None,
    "danger": "fast",
}

# 가스 단계가 여기에 들어 있으면 환풍기를 켭니다.
FAN_ON_GAS_LEVELS = ("danger",)

# 카메라가 '위험'을 이 시간(초) 이상 계속 보내면 워터펌프를 켭니다.
# (물이 나가는 장치라서, 순간적으로 튄 값에는 반응하지 않게 함)
# 카메라가 위험이 아니게 되면 바로 끕니다.
PUMP_DANGER_SECONDS = 1

# 카메라에서 이 시간(초) 동안 메시지가 없으면 카메라 단계를 '위험'으로 봅니다. (연결이 끊긴 경우 대비)
# 이때도 워터펌프는 켜지 않습니다. (신호가 끊긴 것이지 온도 위험이 확인된 것은 아니므로)
CAMERA_TIMEOUT_SECONDS = 10

# 가스 센서 메시지가 이 시간(초) 동안 없으면 가스 단계를 '위험'으로 봅니다.
# (gas_sender.py가 꺼졌거나 브로커가 멈춘 경우 경보가 조용히 사라지지 않게 함)
GAS_TIMEOUT_SECONDS = 10

# main.py가 상태를 확인하고 장치를 제어하는 간격(초)
LOOP_INTERVAL = 0.5
