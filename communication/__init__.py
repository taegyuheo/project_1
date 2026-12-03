# 이 파일이 있으면 communication 폴더를 하나의 묶음(패키지)으로 쓸 수 있습니다.
#
# 폴더 안의 파일
#   camera_sender.py          카메라 파이용: 가짜 데이터를 만들어 MQTT로 보냄
#   gas_sender.py             센서 파이용: 가스 센서 값을 읽어 MQTT로 보냄 (판단은 하지 않음)
#   receiver.py               카메라와 가스 센서가 보낸 데이터를 MQTT로 받음 (CameraReceiver, GasReceiver)
#   gas_judge.py              가스 값으로 정상/위험을 판단 (평균, 예열, 오류 처리)
#   controller.py             카메라 상태 + 가스 판단으로 actuators의 장치를 동작시킴
#   communication_config.py   브로커 주소, 온도 기준, 제어 규칙
#
# 참고: 폴더 안의 파일들이 서로 `import communication_config`처럼 짧은 이름으로
#       가져오고 있어서, 여기에서는 아무것도 미리 가져오지 않습니다.
#       (main.py가 communication 폴더를 검색 경로에 추가해서 불러옵니다.)
#
# 가스 센서를 읽는 코드(PCF8591 등)는 sensor 폴더에 있고, gas_sender.py가 그것을 가져다 씁니다.
