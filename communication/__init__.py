# 이 파일이 있으면 communication 폴더를 하나의 묶음(패키지)으로 쓸 수 있습니다.
#
# 폴더 안의 파일
#   camera_sender.py          카메라 파이용: 가짜 데이터를 만들어 MQTT로 보냄
#   gas_sender.py             A 파이용: 가스 센서를 읽어 MQTT로 보냄
#   camera_receiver.py        카메라와 가스 센서가 보낸 데이터를 MQTT로 받음 (CameraReceiver, GasReceiver)
#   controller.py             카메라 + 가스 상태로 devices의 장치를 동작시킴
#   communication_config.py   브로커 주소, 온도 기준, 제어 규칙
#
# 참고: 폴더 안의 파일들이 서로 `import communication_config`처럼 짧은 이름으로
#       가져오고 있어서, 여기에서는 아무것도 미리 가져오지 않습니다.
#       (main.py가 communication 폴더를 검색 경로에 추가해서 불러옵니다.)
