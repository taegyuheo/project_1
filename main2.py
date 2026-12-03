# MQTT로 카메라 메시지를 받아서, 분석하고, controller에 넘기는 실행 파일 (communication2 폴더를 사용)
# 실행: python3 main2.py   (프로젝트 폴더에서)
# 멈추려면 Ctrl+C를 누르세요.
#
# 하는 일
#   1. MqttClient가 브로커에서 토픽(communication2_config.py의 TOPIC)을 받는다.
#   2. 새 메시지가 오면 analyzer가 분석한다.
#   3. 분석 결과를 controller에 넘긴다.
#
# 브로커 주소와 토픽은 communication2/communication2_config.py를 따릅니다.
# 필요한 라이브러리: pip install paho-mqtt

from time import sleep

from communication2.analyzer import analyze
from communication2.controller import Controller
from communication2.mqtt_client import MqttClient

# 몇 초마다 새 메시지가 왔는지 확인할지
CHECK_INTERVAL = 0.5

# 메시지를 아직 못 받았을 때 몇 초마다 안내할지
WAITING_NOTICE_SECONDS = 5


def main():
    mqtt = MqttClient()
    controller = Controller()

    try:
        mqtt.start()
    except OSError as e:
        print("접속 실패: " + str(e))
        print("communication2/communication2_config.py의 BROKER_HOST가 맞는지, 브로커(mosquitto)가 실행 중인지 확인하세요.")
        raise SystemExit(1)

    print("메시지를 기다립니다. (Ctrl+C로 멈춤)")

    last_count = 0   # 지금까지 처리한 메시지 수 (새 메시지가 왔는지 알아내려고)
    waited = 0.0     # 메시지를 기다린 시간 (안내를 가끔만 하려고)
    try:
        while True:
            count = mqtt.count()
            if count != last_count:
                last_count = count
                waited = 0.0

                # 1. 받은 메시지 가져오기  2. 분석  3. controller에 넘기기
                payload, age = mqtt.latest()
                result = analyze(payload)
                controller.update(result)

                print("[받음 {}] {:.1f}초 전".format(count, age))
                controller.show()

            elif count == 0:
                waited += CHECK_INTERVAL
                if waited >= WAITING_NOTICE_SECONDS:
                    print("아직 메시지를 못 받았습니다. 토픽 '" + mqtt.topic + "'을 확인하세요.")
                    waited = 0.0

            sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print("\n중단했습니다.")

    finally:
        # 어떻게 끝나든 항상 실행됨: 받기를 멈춤
        mqtt.stop()
        print("연결을 닫았습니다. 총 " + str(mqtt.count()) + "건을 받았습니다.")


if __name__ == "__main__":
    main()
