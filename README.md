# project_1

가스 센서와 카메라(온도) 상태를 합쳐서 신호등 LED, 부저, 환풍기, 워터펌프를 제어하는 라즈베리파이 프로젝트입니다.

## 폴더 구성

```
project_1/
├── main.py                        # 전체 실행 진입점
├── pytest.ini                     # pytest 설정 (tests/test_*.py 만 실행)
├── .gitignore
│
├── communication/                 # 통신·제어
│   ├── communication_config.py    # 브로커 주소, 온도 기준, 제어 규칙
│   ├── camera_receiver.py         # MQTT로 카메라 상태 수신 (CameraReceiver)
│   ├── camera_sender.py           # 카메라 파이용: 가짜 온도 전송 (CameraSender)
│   └── controller.py              # 상태별 규칙 적용 (Controller)
│
├── actuators/                       # 출력 장치 클래스
│   ├── __init__.py
│   ├── actuators_config.py          # 핀 번호, 부저 속도표, 펌프 설정
│   ├── base.py                    # 공통 부모 클래스 (Device)
│   ├── led.py                     # LED (Led)
│   ├── buzzer.py                  # 부저 (Buzzer)
│   ├── water_pump.py              # 워터펌프 (WaterPump)
│   └── fan.py                     # 환풍기 (Fan)
│
├── sensor/                        # 센서 클래스
│   ├── __init__.py
│   ├── sensor_config.py           # 채널, 기준값, 예열 시간
│   ├── pcf8591.py                 # A/D 변환 모듈 읽기 (PCF8591)
│   └── gas_sensor.py              # MQ-2 상태 판정 (GasSensor)
│
└── tests/                         # 실제 하드웨어 확인 스크립트
    ├── led_test.py
    ├── buzzer_test.py
    ├── water_pump_test.py
    ├── fan_test.py
    └── gas_test.py
```

## 폴더별 역할

| 폴더 / 파일 | 역할 |
|---|---|
| `main.py` | 객체를 만들어 연결하고, 0.5초마다 가스·카메라 상태를 읽어 `Controller`에 넘김 |
| `communication/` | MQTT 수신, 송신, 상태별 제어 규칙 |
| `actuators/` | gpiozero를 감싼 출력 장치 클래스와 핀 설정 |
| `sensor/` | PCF8591로 MQ-2 값을 읽고 정상/주의/위험으로 판정 |
| `tests/` | 실제 장치를 움직여 눈과 귀로 확인하는 스크립트 |

## 동작 흐름

```
[MQ-2 → PCF8591 → GasSensor] ──┐
                                ├─▶ Controller ─▶ [신호등 · 부저 · 환풍기 · 펌프1]
[카메라 파이 ─MQTT─▶ CameraReceiver] ─┘
```

## 실행

모든 명령은 프로젝트 폴더에서 실행합니다.

```bash
python3 main.py                    # 전체 실행
python3 tests/led_test.py          # 신호등 LED 확인
python3 tests/buzzer_test.py       # 부저 확인
python3 tests/water_pump_test.py   # 워터펌프 확인
python3 tests/fan_test.py          # 환풍기 확인
python3 tests/gas_test.py          # 가스 센서 값과 상태 확인
```

카메라 쪽(B 파이)에서는 `communication/` 폴더 안에서 `python3 camera_sender.py`를 실행합니다.

## 설정 파일

| 파일 | 내용 |
|---|---|
| `actuators/actuators_config.py` | LED·부저·펌프·환풍기 핀 번호, 부저 속도표, 펌프 릴레이 극성 |
| `sensor/sensor_config.py` | 센서 채널, 읽는 간격, 평균 개수, 예열 시간, 주의/위험 기준값 |
| `communication/communication_config.py` | 브로커 IP, 토픽, 위험 온도 기준, 제어 규칙 |

## 필요한 라이브러리

- `gpiozero`: 장치 제어 (Raspberry Pi OS 기본 설치)
- `smbus`: PCF8591 읽기 (`sudo apt install python3-smbus`, I2C 켜기 필요)
- `paho-mqtt`: MQTT 통신 (`pip install paho-mqtt`)
