# 통신 설정값 모음. 브로커 주소나 판단 기준을 바꿀 때는 이 파일만 고치면 됩니다.
# (A: 브로커 파이 = judge_receiver.py, B: 카메라 파이 = camera_sender.py 가 함께 씁니다.)

# 브로커(A 라즈베리파이)의 IP 주소. A에서 hostname -I 로 확인한 값을 넣으세요.
# A에서 judge_receiver.py를 돌릴 때는 "localhost"여도 됩니다.
BROKER_HOST = "192.168.20.44"
BROKER_PORT = 1883

# 카메라 데이터를 주고받는 토픽
TOPIC_CAMERA = "camera/status"

# B(카메라)가 몇 초마다 가짜 데이터를 보낼지
SEND_INTERVAL = 2.0

# 상태를 나누는 기준값 (motion_level, 0~100)
#   정상: WARNING_LEVEL 미만
#   경고: WARNING_LEVEL 이상 DANGER_LEVEL 미만
#   위험: DANGER_LEVEL 이상
# 임시 기준입니다. 실제 카메라가 정해지면 항목과 기준을 다시 정하세요.
WARNING_LEVEL = 40
DANGER_LEVEL = 70

# 판단 결과를 CSV로 저장할 폴더 이름 (실행하는 위치와 상관없이 이 폴더 아래에 만들어짐)
LOG_DIR_NAME = "logs"
