# 이 파일이 있으면 communication2 폴더를 하나의 묶음(패키지)으로 쓸 수 있습니다.
# 프로젝트 폴더에서 실행하면 아래처럼 가져올 수 있습니다.
#   from communication2.mqtt_client import MqttClient
#
# 폴더 안의 파일
#   communication2_config.py   브로커 주소, 받을 토픽 등 통신 설정값
#   mqtt_client.py             브로커에서 토픽 하나를 받아 최근 메시지를 보관하는 클래스 (MqttClient)
#   analyzer.py                받은 카메라 메시지를 JSON으로 해석하고 값을 정리하는 함수 (analyze)
#   controller.py              분석 결과를 받아서 처리하는 클래스 (Controller). MQTT는 모름
#
# 흐름: main2.py가 MqttClient로 받고 -> analyzer로 분석하고 -> Controller에 넘깁니다.
# 실행은 프로젝트 폴더의 main2.py에서 합니다.   python3 main2.py
