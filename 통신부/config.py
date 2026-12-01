# 통신 설정값 모음. 브로커 주소나 판단 기준을 바꿀 때는 이 파일만 고치면 됩니다.
# (A: 브로커 파이 = judge_receiver.py, B: 카메라 파이 = camera_sender.py 가 함께 씁니다.)

# 브로커(A 라즈베리파이)의 IP 주소. A에서 hostname -I 로 확인한 값을 넣으세요.
# A에서 judge_receiver.py를 돌릴 때는 "localhost"여도 됩니다.
BROKER_HOST = "192.168.20.44"
BROKER_PORT = 1883

# 카메라 데이터를 주고받는 토픽
TOPIC_CAMERA = "camera/status"

# B(카메라)가 몇 초마다 가짜 데이터를 보낼지
SEND_INTERVAL = 0.5

# 상태를 나누는 온도 기준 (섭씨). B(카메라)가 이 기준으로 상태를 정해서 보냅니다.
#   정상: WARNING_TEMP 미만
#   경고: WARNING_TEMP 이상 DANGER_TEMP 미만
#   위험: DANGER_TEMP 이상
WARNING_TEMP = 60
DANGER_TEMP = 100

# 가짜 온도가 오르내리는 범위와 한 번에 변하는 크기 (섭씨)
TEMP_MIN = 20
TEMP_MAX = 150
TEMP_STEP = 5

# 받은 상태(A가 LED를 켤 때 사용): {상태: LED 색}
STATE_TO_COLOR = {
    "normal": "green",
    "warning": "yellow",
    "danger": "red",
}
