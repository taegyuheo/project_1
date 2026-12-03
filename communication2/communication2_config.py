# 통신 설정값 모음 (communication2 폴더).
# 브로커 주소나 받을 토픽을 바꿀 때는 이 파일만 고치면 됩니다.

# 브로커(MQTT 서버)의 IP 주소와 포트. 브로커가 있는 라즈베리파이에서 hostname -I 로 확인한 값을 넣으세요.
# 브로커와 같은 파이에서 실행할 때는 "localhost"여도 됩니다.
BROKER_HOST = "192.168.20.44"
# BROKER_HOST = "localhost"   # 테스트 용도
BROKER_PORT = 1883

# 받을 토픽 이름 (하나)
TOPIC = "camera/status"

# 브로커와 연결이 살아 있는지 확인하는 간격(초)
KEEPALIVE_SECONDS = 60

# 메시지 전달 품질: 0(한 번만, 놓칠 수 있음), 1(최소 한 번은 전달)
QOS = 1
