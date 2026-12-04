# project_1

라즈베리파이에서 LED, 부저, 환풍기, 워터펌프, 서보모터를 제어하고, 가스 센서(MQ-2)와 스위치(버튼) 값을 읽는 클래스 모음입니다.
`main.py`는 이 클래스들을 사용한 예제 실행 파일입니다.

## 폴더 구성

```
project_1/
├── main.py                        # 가스 센서·버튼으로 LED, 부저, 서보를 제어하는 실행 파일
├── .gitignore
│
├── actuators/                     # 출력 장치 클래스
│   ├── __init__.py
│   ├── actuators_config.py        # 핀 번호, 부저 속도표, 펌프 설정, 서보 펄스 폭
│   ├── base.py                    # 공통 부모 클래스 (Device)
│   ├── led.py                     # LED (Led)
│   ├── buzzer.py                  # 부저 (Buzzer)
│   ├── water_pump.py              # 워터펌프 (WaterPump)
│   ├── fan.py                     # 환풍기 (Fan)
│   └── servo.py                   # 서보모터 (Servo)
│
├── sensor/                        # 입력 장치(센서) 클래스
│   ├── __init__.py
│   ├── sensor_config.py           # I2C 버스, 가스 채널, 스위치 핀
│   ├── pcf8591.py                 # A/D 변환 모듈 읽기 (PCF8591)
│   └── switch.py                  # 스위치(버튼) (Switch)
│
└── tests/                         # 실제 하드웨어 확인 스크립트
    ├── led_test.py
    ├── buzzer_test.py
    ├── water_pump_test.py
    ├── fan_test.py
    ├── servo_test.py
    ├── switch_test.py
    └── gas_test.py
```

## 필요한 환경

라즈베리파이에서 실행해야 합니다. 실제 GPIO 핀을 제어하기 때문입니다.

- `gpiozero`: 장치 제어 (Raspberry Pi OS에 기본 설치됨)
- `smbus`: PCF8591 읽기 (`sudo apt install python3-smbus i2c-tools`, I2C 켜기 필요)

## 실행

모든 명령은 프로젝트 폴더에서 실행합니다. 멈추려면 Ctrl+C를 누르세요.

```bash
python3 main.py                    # 전체 실행

python3 tests/led_test.py          # 신호등 LED 확인
python3 tests/buzzer_test.py       # 부저 확인
python3 tests/water_pump_test.py   # 워터펌프 확인 (반드시 물에 잠긴 상태로!)
python3 tests/fan_test.py          # 환풍기 확인
python3 tests/servo_test.py        # 서보모터 확인
python3 tests/switch_test.py       # 스위치(버튼) 확인
python3 tests/gas_test.py          # 가스 센서 값과 전압 확인
```

## 설정 파일

배선이 다르면 아래 파일만 고치면 됩니다.

| 파일 | 내용 |
|---|---|
| `actuators/actuators_config.py` | LED·부저·펌프·환풍기·서보 핀 번호, 부저 속도표, 펌프 릴레이 극성, 서보 펄스 폭 |
| `sensor/sensor_config.py` | I2C 버스 번호, 가스 센서 채널, 스위치 핀 |

핀 번호는 모두 BCM 번호입니다.

## 사용법

### 기본 규칙

모든 출력 장치와 스위치는 `actuators/base.py`의 `Device`를 상속하므로 사용법이 같습니다.

| 메서드 | 설명 |
|---|---|
| `off()` | 장치를 끔 |
| `status()` | 현재 상태를 딕셔너리로 반환 |
| `close()` | 끄고 핀을 반납함. **사용이 끝나면 반드시 호출** |

- `close()` 후에 그 장치를 쓰면 `RuntimeError`가 납니다. `close()`는 두 번 불러도 안전합니다.
- `on()`, `beep()`, `blink()`는 바로 반환되고 `off()`를 부를 때까지 유지됩니다. 시간을 재려면 `sleep()`을 쓰세요.
- 같은 상태로 다시 호출하면 아무것도 하지 않으므로, 루프 안에서 반복 호출해도 안전합니다.
- 잘못된 값(없는 색, 없는 속도, 범위 밖 각도)은 `ValueError`가 납니다.
- 프로젝트 폴더 밖이나 하위 폴더의 스크립트에서 쓰려면 프로젝트 폴더를 `sys.path`에 추가해야 합니다. (`tests/*_test.py` 참고)
- 오류나 Ctrl+C로 멈춰도 핀이 반납되도록 `try/finally`에서 `close()`를 부르는 것을 권장합니다.

### 출력 장치

```python
from actuators import Led, Buzzer, Fan, WaterPump, Servo, actuators_config as acfg

# LED: 한 번에 한 색만 켜짐 ("red" / "yellow" / "green")
led = Led(acfg.RED_PIN, acfg.GREEN_PIN, acfg.YELLOW_PIN)   # 순서: 빨강, 초록, 노랑
led.on("red")
led.blink("yellow", on_time=0.2, off_time=0.8)             # 간격을 생략하면 0.5초 / 0.5초
led.off()

# 부저: "slow" / "fast"
buzzer = Buzzer(acfg.BUZZER_PIN, speeds=acfg.BUZZER_SPEEDS)
buzzer.beep("fast")
buzzer.off()

# 환풍기: 켜기/끄기만 (속도 조절 없음)
fan = Fan(acfg.FAN_PIN)
fan.on()
fan.off()

# 워터펌프: 여러 개면 name으로 구분
pump = WaterPump(acfg.PUMPS["pump1"], active_high=acfg.PUMP_ACTIVE_HIGH, name="pump1")
pump.on()
pump.off()

# 서보모터: -90 ~ +90도
servo = Servo(acfg.SERVO_PIN, min_pulse=acfg.SERVO_MIN_PULSE, max_pulse=acfg.SERVO_MAX_PULSE)
servo.move(45)
servo.off()
```

### 서보모터 (Servo)

신호선만 GPIO(`SERVO_PIN`)에 연결하고, 전원은 외부 어댑터 5V, GND는 라즈베리파이와 공통으로 연결합니다.

| 메서드 | 설명 |
|---|---|
| `move(angle)` | 지정한 각도로 이동. 이동 시간은 기다려 주지 않으므로 필요하면 `sleep()` 사용 |
| `off()` | 신호를 끊음. 떨림·발열은 없어지지만 힘이 풀려 손으로 돌릴 수 있음 |
| `status()` | 현재 각도 (신호를 끊었으면 `None`) |

끝 각도에서 "지지직" 소리가 나면 `actuators_config.py`의 `SERVO_MIN_PULSE`, `SERVO_MAX_PULSE` 범위를 좁히세요.

### 센서

```python
from sensor import PCF8591, Switch, value_to_voltage, sensor_config as scfg

# A/D 변환 모듈: 아날로그 센서(MQ-2 가스 센서 등)의 값을 0~255로 읽음
adc = PCF8591(bus_number=scfg.I2C_BUS)
value = adc.read(scfg.GAS_CHANNEL)        # 0~255
voltage = value_to_voltage(value, 3.3)    # 전압으로 변환
adc.close()

# 스위치: 방법 1) 눌리면 함수 실행
switch = Switch(scfg.SWITCH_PIN, on_press=lambda: print("눌렸습니다"))

# 방법 2) 메인 루프에서 눌린 적이 있는지 확인
if switch.was_pressed():   # 마지막으로 확인한 뒤 눌렸으면 True (확인하면 초기화)
    ...

switch.is_pressed()        # 지금 눌려 있으면 True
switch.close()
```

### 스위치 (Switch)

버튼 한쪽은 GPIO(`SWITCH_PIN`), 다른 쪽은 GND에 연결합니다. 내부 풀업 저항을 쓰므로 외부 저항은 필요 없습니다.

- `on_press`로 넘긴 함수는 메인 루프와 **다른 스레드**에서 실행됩니다. 오래 걸리는 일은 넣지 마세요.
- 신호가 여러 번 튀는 현상(채터링)은 `bounce_time`(기본 0.05초)으로 걸러 줍니다.
- `Switch`는 `actuators/base.py`의 `Device`를 상속하므로, 센서만 쓰는 파이에도 `actuators/` 폴더가 있어야 합니다.

### PCF8591 (A/D 변환 모듈)

- 라즈베리파이에는 아날로그 입력이 없어서, 센서 전압을 읽으려면 이 모듈이 필요합니다.
- 입력 채널은 IN0~IN3 4개이고, 값은 0~255입니다. VCC를 3.3V로 쓰면 255가 3.3V입니다.
- I2C 버스 번호는 `sensor_config.py`의 `I2C_BUS`로 정합니다. (연결 방법은 같은 파일 아래쪽 주석 참고)
- 가스 센서 기준값은 `tests/gas_test.py`로 공기 중일 때와 가스를 가까이 댔을 때의 값을 확인한 뒤 정하세요.
