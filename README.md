# 신호등 LED + 부저 + 워터펌프 + 환풍기 + 가스 센서 프로젝트

**라즈베리파이 4 한 대**에 센서와 출력 장치를 모두 연결하는 프로젝트입니다.

- **센서부**: 가스 센서(MQ-2)의 값을 읽어서 정상 / 주의 / 위험을 판정합니다. (`sensor/` 폴더)
- **장치부**: 상태(정상 / 주의 / 위험)에 따라 신호등 LED(빨강, 노랑, 초록)와
  능동 부저를 동작시킵니다. 워터펌프(릴레이 모듈)와 환풍기(DC 모터 + L293D)도 장치로 추가되어 있습니다. (`devices/` 폴더)

센서와 장치가 같은 파이에 있으므로 MQTT가 꼭 필요하지는 않습니다. MQTT를 쓸지는 **아직 정하지 않았습니다.**

현재는 **1단계: 장치부** 와 **센서부** 까지 완성된 상태입니다.
(워터펌프와 환풍기를 언제 켤지는 아직 정하지 않았고, 2단계 제어부에서 정할 예정입니다.)

| 상태 | LED | 부저 |
|---|---|---|
| 정상 | 초록 계속 켜짐 | 끔 |
| 주의 | 노랑 계속 켜짐 | 느리게 반복 (`slow`) |
| 위험 | 빨강 계속 켜짐 | 빠르게 반복 (`fast`) |

---

## 1. 파일 구조

```
project/
├── README.md              # 이 파일
├── ADD_DEVICE.md          # 새 하드웨어 추가하는 방법
├── devices_config.py      # 출력 장치 설정값 (핀 번호, 부저 속도표, 펌프 릴레이 방식)
├── sensor_config.py       # 센서 설정값 (채널, 기준값, 예열 시간 등)
├── device_check.py        # 실제 LED, 부저, 워터펌프, 환풍기를 확인하는 스크립트
├── sensor_check.py        # 가스 센서 값과 상태를 확인하는 스크립트
├── devices/               # 장치 클래스 모음
│   ├── __init__.py        # devices 폴더를 패키지로 만들어 주는 파일
│   ├── base.py            # 공통 부모 클래스 (Device)
│   ├── traffic_light.py   # 신호등 LED 클래스 (TrafficLight)
│   ├── buzzer.py          # 부저 클래스 (Buzzer)
│   ├── water_pump.py      # 워터펌프 클래스 (WaterPump)
│   └── fan.py             # 환풍기 클래스 (Fan)
├── sensor/                # 센서 코드 모음
│   ├── __init__.py        # sensor 폴더를 패키지로 만들어 주는 파일
│   ├── pcf8591.py         # PCF8591 값 읽기 클래스 (PCF8591)
│   └── gas_sensor.py      # 가스 센서 상태 판정 클래스 (GasSensor)
└── tests/
    ├── test_devices.py    # 장치 자동 테스트 (가짜 핀 사용)
    └── test_sensor.py     # 센서 자동 테스트 (가짜 버스, 가짜 시계 사용)
```

> ⚠️ 파일 이름이 `_test.py`로 끝나면 pytest가 테스트 파일로 착각합니다.
> 실제 하드웨어를 움직이는 스크립트에는 이런 이름을 쓰지 마세요.

---

## 2. 배선

| 부품 | GPIO (BCM) | 물리 핀 번호 |
|---|---|---|
| 빨강 LED | GPIO17 | 11번 |
| 노랑 LED | GPIO27 | 13번 |
| 초록 LED | GPIO22 | 15번 |
| 부저 | GPIO23 | 16번 |
| 워터펌프 릴레이 (IN) | GPIO18 | 12번 |
| 환풍기 L293D (IN1) | GPIO24 | 18번 |
| 가스 센서 PCF8591 (SDA / SCL) | GPIO2 / GPIO3 | 3번 / 5번 |

파이 한 대에 모두 연결할 때 전원 핀은 아래처럼 나눠 씁니다. GND 핀은 5개라서 부품마다 하나씩 배정했고,
브레드보드의 GND 레일에 파이 GND를 한 줄 연결해서 같이 써도 됩니다.

| 전원 | 파이 핀 | 연결할 부품 |
|---|---|---|
| 3.3V | 1번 | PCF8591 VCC |
| 5V | 2번 | MQ-2 VCC |
| 5V | 4번 | 릴레이 모듈 VCC (L293D의 VCC1, EN1도 같은 5V에 연결) |
| GND | 6번 | PCF8591 GND |
| GND | 9번 | MQ-2 GND와 분압 저항 R2 |
| GND | 14번 | LED 3개의 짧은 다리(−) |
| GND | 20번 | 부저 − |
| GND | 25번 | 릴레이 모듈 GND |
| GND | 30번 (또는 GND 레일) | L293D GND와 환풍기 외부 전원 − |

> 💡 5V 핀 2번과 4번은 같은 5V 선입니다. MQ-2 히터와 릴레이가 5V를 같이 쓰므로 5V 3A 어댑터를 권장합니다.

**LED 연결 방법** (LED마다)

```
GPIO 핀 → 저항(220~330Ω) → LED 긴 다리(+) → LED 짧은 다리(−) → GND
```

**부저 연결 방법**

```
GPIO23 → 부저 (+)
GND    → 부저 (−)
```

**워터펌프 연결 방법** (릴레이 모듈 사용)

```
GPIO18 → 릴레이 모듈 IN (신호선)
5V     → 릴레이 모듈 VCC
GND    → 릴레이 모듈 GND
```

펌프 전원은 **파이와 별도의 전원**을 쓰고, 릴레이의 접점(COM / NO)으로 연결합니다.
(파이의 GPIO 핀으로 펌프를 직접 돌리면 안 됩니다. 핀이 망가질 수 있습니다.)
릴레이 모듈마다 연결 방법이 조금 다르니 사용하는 모듈의 설명서도 확인하세요.

> ⚠️ 릴레이 모듈 중에는 **LOW일 때 켜지는 제품**이 많습니다.
> 켜라고 했는데 꺼지거나 반대로 동작하면 `devices_config.py`의 `PUMP_ACTIVE_HIGH`를 `False`로 바꾸세요.

**환풍기 연결 방법** (DC 모터 + L293D 16핀 칩, 한 방향으로 일정한 속도)

칩을 위에서 볼 때 반원 홈이 있는 쪽을 위로 두면 왼쪽 위가 1번, 오른쪽 위가 16번입니다.

| L293D 핀 | 연결 대상 | 이유 |
|---|---|---|
| 16 (VCC1) | 파이 5V | 칩 로직 전원 |
| 8 (VCC2) | 외부 전원 + | 모터 전원 |
| 4, 5, 12, 13 (GND) | 파이 GND와 외부 전원 − | 모두 같은 GND |
| 1 (EN1) | 5V (16번 핀과 같은 선) | 항상 켜 둠. 속도 조절이 필요 없어서 |
| 2 (IN1) | GPIO24 (물리 핀 18) | 파이가 켜고 끄는 신호 |
| 7 (IN2) | GND | 방향 고정 |
| 3 (OUT1), 6 (OUT2) | 모터 양 끝 | |
| 9, 10, 15 (안 쓰는 두 번째 채널 입력) | GND | 핀이 떠 있으면 오작동할 수 있어서 |

- IN1이 켜지면(HIGH) 모터가 돌고, 꺼지면(LOW) 멈춥니다. 바람이 거꾸로 불면 **코드가 아니라 모터 선 두 가닥을 서로 바꾸세요.**
- 외부 전원은 모터가 돌 때 필요한 전압에 약 1.5V를 더해서 준비하세요. L293D 안에서 그만큼 깎입니다.
- L293D는 채널당 약 600mA까지 쓸 수 있습니다. 더 큰 모터는 MOSFET 같은 다른 방법이 필요합니다.
- 모터가 돌 때 전원이 흔들리면 VCC2(8번)와 GND 사이에 0.1μF 캐패시터를 달면 도움이 됩니다. (선택)

> ⚠️ **워터펌프(릴레이)와 달리, 환풍기의 외부 전원 −는 파이 GND와 반드시 연결해야 합니다.**
> L293D는 파이의 신호를 직접 받기 때문입니다. 펌프와 같은 외부 전원을 쓰면 펌프 회로의 −도 파이 GND와 이어집니다.
> 릴레이 접점은 그 상태에서도 문제없이 동작합니다.

다른 핀을 쓰고 싶으면 `devices_config.py`의 숫자만 바꾸면 됩니다.

### 센서 배선 (가스 센서 MQ-2 + PCF8591)

가스 센서(MQ-2)와 A/D 변환 모듈(PCF8591)을 연결합니다.
라즈베리파이에는 아날로그 입력이 없어서, 센서의 전압을 PCF8591이 0~255 숫자로 바꿔 줍니다.

| 부품 | 연결 |
|---|---|
| PCF8591 Vcc | 3.3V (1번 핀) |
| PCF8591 Gnd | GND (6번 핀) |
| PCF8591 Sda | GPIO2 (3번 핀) |
| PCF8591 Scl | GPIO3 (5번 핀) |
| MQ-2 VCC | 5V (2번 핀) |
| MQ-2 GND | GND (9번 핀) |
| MQ-2 DO | 연결 안 함 |
| MQ-2 AO | 분압 저항을 거쳐 PCF8591 IN0 |

**분압 저항 연결 방법** (지금은 R1과 R2의 비율 약 1 : 2로 사용 중, 권장 값은 아래 참고)

```
MQ-2 AO ──[R1]──┬── PCF8591 IN0
                │
              [R2]
                │
               GND
```

> ⚠️ **PCF8591은 반드시 3.3V로 연결하세요.** 모듈에 I2C 풀업 저항이 달려 있어서
> 5V로 연결하면 SDA/SCL 선이 5V가 되어 라즈베리파이가 손상될 수 있습니다.
>
> ⚠️ **분압 저항이 꼭 필요합니다.** MQ-2는 5V로 동작해서 AO 출력이 최대 약 5V까지 나오는데,
> PCF8591 입력은 전원 전압(3.3V)을 넘으면 안 됩니다.
> 저항이 너무 작으면 센서 출력을 끌어당겨 값이 낮게 읽히므로, 큰 저항(예: 10kΩ + 15kΩ)을 권장합니다.
> **저항을 바꾸면 `sensor_config.py`의 기준값을 다시 측정해야 합니다.**
>
> - 센서, PCF8591, 라즈베리파이의 **GND는 모두 같은 GND**에 연결합니다.
> - PCF8591 모듈에 핀 헤더가 납땜되어 있어야 접촉이 안정적입니다.
> - MQ-2는 히터가 있어서 **따뜻해지고, 처음 켤 때 약한 냄새**가 날 수 있습니다. 냄새가 강하거나
>   연기가 나거나 기판이 뜨거우면 바로 전원을 끄세요.
> - MQ-2는 취미용 센서입니다. **실제 가스 누출 경보 장치를 대신할 수 없습니다.**

---

## 3. 라즈베리파이에 설치하기

### 3-1. 파일 복사

`project` 폴더를 **폴더 구조 그대로** 라즈베리파이의 홈 폴더(`~/project`)에 복사합니다.

- **USB 메모리**: `project` 폴더를 통째로 옮기기
- **scp** (PC 터미널에서 실행):
  ```bash
  scp -r project 사용자이름@라즈베리파이IP:~/
  ```
- **VS Code Remote-SSH**: 라즈베리파이에 접속해서 파일을 끌어다 놓기
- **git** (GitHub에서 받기): `git clone <저장소 주소>`
  - 폴더 이름이 저장소 이름(`project_1`)이 되므로, 아래 명령의 `~/project`는 `~/project_1`로 읽으세요.
  - 코드를 고친 뒤에는 `project_1` 폴더에서 `git pull`로 최신 코드를 받습니다.

### 3-2. gpiozero 확인

Raspberry Pi OS에는 보통 기본으로 설치되어 있습니다.

```bash
python3 -c "import gpiozero; print('gpiozero OK')"
```

`gpiozero OK`가 안 나오면 설치합니다.

```bash
sudo apt update
sudo apt install python3-gpiozero
```

### 3-3. pytest 설치 (자동 테스트용, 처음 한 번만)

```bash
sudo apt install python3-pytest
```

### 3-4. 센서(I2C) 준비 (처음 한 번만)

**1) I2C 켜기**

```bash
sudo raspi-config
```

`Interface Options` → `I2C` → `Yes`를 선택하고 `Finish`를 누릅니다. 재부팅하라고 하면 재부팅하세요.

**2) 필요한 도구 설치**

```bash
sudo apt update
sudo apt install i2c-tools python3-smbus
```

**3) PCF8591이 인식되는지 확인**

```bash
i2cdetect -y 1
```

표에 **`48`** 이 보이면 PCF8591이 인식된 것입니다.

> 💡 센서 코드 자체는 `gpiozero`가 필요 없지만, 장치 코드와 `python3 -m pytest`에는 필요합니다.
> Raspberry Pi OS에는 보통 기본으로 설치되어 있습니다.

---

## 4. 실행하기

> 💡 모든 명령은 **반드시 `project` 폴더 안에서** 실행하세요.

```bash
cd ~/project
```

### 4-1. 실제 하드웨어 확인

```bash
python3 device_check.py
```

5초씩 아래 순서로 바뀌면 성공입니다.

1. 초록 LED, 부저 없음
2. 노랑 LED, 부저 느리게
3. 빨강 LED, 부저 빠르게
4. 다시 초록 LED, 부저 멈춤
5. 워터펌프 2초 켜기
6. 워터펌프 끄기
7. 환풍기 3초 켜기
8. 환풍기 끄기

중간에 멈추려면 **Ctrl+C**를 누르세요. 어떻게 끝나든 LED, 부저, 워터펌프, 환풍기는 꺼집니다.

> 💡 펌프는 물 없이 오래 돌리면 고장 날 수 있습니다.
> 처음 확인할 때는 펌프에 물을 연결하지 말고 릴레이의 딸깍 소리나 표시등만 확인하세요.
>
> 💡 환풍기가 반대 방향으로 돌아 바람이 거꾸로 불면, 코드를 고치지 말고 모터 선 두 가닥을 서로 바꾸세요.

### 4-2. 센서 확인

```bash
python3 sensor_check.py
```

0.5초마다 상태와 값이 나옵니다. 멈추려면 **Ctrl+C**를 누르세요.

```
[예열 중] 평균:  45.3  전압: 0.59V  #####  (예열 남은 시간 41초)
[정상] 평균:  32.7  전압: 0.42V  ####
>>> 상태 변화: 정상 -> 주의
[주의] 평균:  72.3  전압: 0.94V  #########
```

확인하는 순서

1. 처음 60초는 `[예열 중]`으로 나오고, 이 동안은 값이 높아도 판정하지 않습니다.
2. 예열이 끝나면 `[정상]`이 나옵니다. (평소 값은 약 32~33이었습니다.)
3. 손소독제를 센서에 가까이 대면 `주의`, `위험`으로 올라갑니다. (최대 약 180까지 올랐습니다.)
4. 치우면 `위험 → 주의 → 정상` 순서로 풀립니다. 값이 평소로 천천히 내려와서 **"주의"가 약 20초 남는 것은 정상**입니다.

> 💡 센서 코드를 쓰기 전에 직접 읽어 봤을 때는 위 값이 나왔지만, 배선(분압 저항)이 다르면 값도 달라집니다.
> 기준값은 `sensor_config.py`에서 바꿀 수 있습니다.

### 4-3. 자동 테스트

하드웨어 없이 가짜 핀(`MockFactory`), 가짜 I2C 버스, 가짜 시계로 코드가 제대로 동작하는지 검사합니다.
(센서 테스트는 센서가 없는 컴퓨터에서도 돌아갑니다.)

```bash
python3 -m pytest
```

**모두 통과했을 때**

```
..............................................   [100%]
46 passed in 0.20s
```

점(`.`) 하나가 테스트 하나입니다.

**실패했을 때**

```
..F...........................................   [100%]
FAILED tests/test_devices.py::test_신호등_색을_바꾸면_이전_색은_꺼짐
1 failed, 45 passed
```

`F`가 실패한 테스트입니다. 아래쪽에 어떤 줄에서 왜 실패했는지 자세히 나옵니다.

**테스트 결과를 더 자세히 보고 싶을 때**

```bash
python3 -m pytest -v
```

**센서 테스트만 돌리고 싶을 때**

```bash
python3 -m pytest tests/test_sensor.py
```

> 💡 코드를 고친 뒤에는 항상 `python3 -m pytest`를 한 번 돌려서
> 예전 기능이 망가지지 않았는지 확인하세요.

---

## 5. 설정 바꾸기 (`devices_config.py`, `sensor_config.py`)

### 핀 번호

```python
RED_PIN = 17
YELLOW_PIN = 27
GREEN_PIN = 22
BUZZER_PIN = 23
PUMP_PIN = 18
FAN_PIN = 24
```

### 워터펌프 릴레이 방식

릴레이 모듈이 HIGH일 때 켜지면 `True`, LOW일 때 켜지면 `False`입니다.

```python
PUMP_ACTIVE_HIGH = True
```

### 부저 속도

`(울리는 시간, 쉬는 시간)` 형태이고 단위는 초입니다.
`device_check.py`로 직접 들어 보면서 조정하세요.

```python
BUZZER_SPEEDS = {
    "slow": (0.2, 0.8),  # 노랑(주의)일 때
    "fast": (0.1, 0.2),  # 빨강(위험)일 때
}
```

### 센서 설정 (`sensor_config.py`)

```python
GAS_CHANNEL = 0         # 가스 센서를 연결한 PCF8591 채널 (IN0)
READ_INTERVAL = 0.5     # 몇 초마다 읽을지
AVERAGE_COUNT = 3       # 최근 몇 개의 값을 평균 낼지
WARMUP_SECONDS = 60     # 켠 직후 판정하지 않는 예열 시간(초)
MAX_READ_FAILURES = 3   # 읽기에 연속으로 몇 번 실패하면 "error"로 볼지
```

**상태를 나누는 기준값** (PCF8591 값 0~255)

```python
GAS_THRESHOLDS = {
    "caution_on": 60,    # 이 값 이상이면 주의로 들어감
    "caution_off": 50,   # 이 값 이하가 되어야 주의가 풀림
    "danger_on": 130,    # 이 값 이상이면 위험으로 들어감
    "danger_off": 100,   # 이 값 이하가 되어야 위험이 풀림
}
```

- 올라갈 때와 내려올 때 기준을 다르게 두는 이유는, 기준선 근처에서 값이 흔들려도 상태가 계속 바뀌지 않게 하기 위해서입니다.
- 이 값은 평소 값(약 32~33)과 손소독제를 댔을 때의 값(최대 약 180)을 직접 재서 정했습니다.
  분압 저항을 바꾸거나 실제로 감지할 가스가 정해지면 `sensor_check.py`로 다시 재서 고치세요.
- `caution_off < caution_on < danger_on`, `danger_off < danger_on` 순서가 맞지 않으면 `ValueError`가 납니다.

---

## 6. 코드에서 장치 사용하기

```python
from devices import TrafficLight, Buzzer, WaterPump, Fan
import devices_config

light = TrafficLight(
    devices_config.RED_PIN, devices_config.YELLOW_PIN, devices_config.GREEN_PIN
)
buzzer = Buzzer(devices_config.BUZZER_PIN, speeds=devices_config.BUZZER_SPEEDS)
pump = WaterPump(
    devices_config.PUMP_PIN, active_high=devices_config.PUMP_ACTIVE_HIGH
)
fan = Fan(devices_config.FAN_PIN)

light.on("red")        # 빨강만 켜기 ("red", "yellow", "green")
buzzer.beep("fast")    # 빠르게 반복 ("slow", "fast")

print(light.status())  # {'device': 'traffic_light', 'color': 'red'}
print(buzzer.status()) # {'device': 'buzzer', 'speed': 'fast'}

pump.on()              # 워터펌프 켜기 (off()를 부를 때까지 계속 돌아감)
print(pump.status())   # {'device': 'water_pump', 'on': True}

fan.on()               # 환풍기 켜기 (off()를 부를 때까지 일정한 속도로 돌아감)
print(fan.status())    # {'device': 'fan', 'on': True}

buzzer.off()           # 부저 끄기
light.off()            # LED 모두 끄기
pump.off()             # 워터펌프 끄기
fan.off()              # 환풍기 끄기

light.close()          # 끄고 핀 반납 (프로그램 끝날 때)
buzzer.close()
pump.close()
fan.close()
```

### 가스 센서 사용하기

```python
from time import sleep

import sensor_config as cfg
from sensor import GasSensor, PCF8591

adc = PCF8591()
gas = GasSensor(
    adc,
    channel=cfg.GAS_CHANNEL,
    thresholds=cfg.GAS_THRESHOLDS,
    average_count=cfg.AVERAGE_COUNT,
    warmup_seconds=cfg.WARMUP_SECONDS,
    max_failures=cfg.MAX_READ_FAILURES,
)

try:
    while True:
        state = gas.update()   # 한 번 읽고 상태를 돌려줌
        print(gas.status())    # {'device': 'gas_sensor', 'state': 'normal', 'value': 32.7}
        sleep(cfg.READ_INTERVAL)
finally:
    adc.close()                # GasSensor는 adc를 닫지 않으므로 직접 닫기
```

| 상태 | 뜻 |
|---|---|
| `"warming_up"` | 예열 중이라 아직 판정하지 않음 (**정상이 아님**) |
| `"normal"` | 정상 |
| `"caution"` | 주의 |
| `"danger"` | 위험 (올라갈 때는 기다리지 않고 바로 바뀜) |
| `"error"` | 읽기에 연속으로 실패함 (**정상으로 처리하지 않음**) |

---

## 7. 오류가 날 때

| 오류 메시지 | 원인과 해결 |
|---|---|
| `ModuleNotFoundError: No module named 'devices'` | `project` 폴더 밖에서 실행했습니다. `cd ~/project` 후 다시 실행하세요. |
| `ModuleNotFoundError: No module named 'gpiozero'` | gpiozero를 설치하세요. 가상환경을 쓴다면 `--system-site-packages` 옵션으로 만들어야 합니다. |
| `ModuleNotFoundError: No module named 'pytest'` | `sudo apt install python3-pytest`로 설치하세요. |
| `GPIOPinInUse` 또는 "pin is in use" | 다른 프로그램이 그 핀을 쓰고 있습니다. 이전에 실행한 프로그램을 종료하세요. |
| `ValueError: 허용되지 않은 색상입니다` | `"red"`, `"yellow"`, `"green"` 중 하나만 쓸 수 있습니다. |
| `ValueError: 허용되지 않은 속도입니다` | `devices_config.py`의 `BUZZER_SPEEDS`에 있는 이름(`"slow"`, `"fast"`)만 쓸 수 있습니다. |
| `RuntimeError: 이미 반납(close)한 장치는...` | `close()`한 뒤에 장치를 다시 사용했습니다. 새로 만들어서 쓰세요. |
| LED가 안 켜짐 | LED 방향(긴 다리가 GPIO 쪽), 저항, GND 연결, 핀 번호를 확인하세요. |
| 부저가 안 울림 | 부저의 +/− 방향과 능동(Active) 부저인지 확인하세요. 수동 부저는 소리가 거의 안 납니다. |
| 펌프가 반대로 동작함 (켜라는데 꺼지고, 끄라는데 켜짐) | 릴레이 모듈이 LOW일 때 켜지는 제품입니다. `devices_config.py`의 `PUMP_ACTIVE_HIGH`를 `False`로 바꾸세요. |
| 릴레이는 딸깍하는데 펌프가 안 돎 | 펌프 전원 연결(별도 전원, 릴레이 COM / NO 접점)을 확인하세요. |
| 환풍기가 안 돎 | L293D의 VCC2(8번)에 외부 전원 +, EN1(1번)에 5V, IN2(7번)에 GND가 연결됐는지, 외부 전원 −가 파이 GND와 이어졌는지 확인하세요. |
| 환풍기가 약하게 돎 | L293D 안에서 전압이 약 1.5V 깎입니다. 외부 전원 전압을 모터 정격보다 높게 올려 보세요. |
| 환풍기 바람이 거꾸로 불음 | 코드를 고치지 말고 모터 선 두 가닥을 서로 바꾸세요. |
| 환풍기 신호가 이상하게 동작하거나 L293D가 뜨거움 | 안 쓰는 입력(9, 10, 15번 핀)을 GND에 연결했는지, 모터 전류가 600mA를 넘지 않는지 확인하세요. |
| `i2cdetect: command not found` | `sudo apt install i2c-tools`로 설치하세요. |
| `ModuleNotFoundError: No module named 'smbus'` | `sudo apt install python3-smbus`로 설치하세요. (센서 사용 시 필요) |
| `i2cdetect -y 1`에 `48`이 안 보임 | I2C를 켰는지(`raspi-config`), SDA(3번 핀)/SCL(5번 핀)이 바뀌지 않았는지, PCF8591의 Vcc(3.3V)와 GND, 핀 납땜과 접촉을 확인하세요. |
| 센서 값이 항상 128(약 1.65V)로 나옴 | PCF8591이 변환 결과를 돌려주지 않는 상태입니다. IN0 선 접촉과 Vcc(3.3V)를 확인하세요. (코드는 제어 바이트 `0x40`을 보내도록 되어 있습니다.) |
| `[오류] 읽기에 연속으로 실패했습니다` | SDA/SCL 선과 전원 연결을 확인하세요. 선이 빠졌거나 접촉이 불안정할 때 납니다. |
| 센서 값이 높고 계속 흔들림 | 켠 직후 예열 중일 수 있습니다. 몇 분 기다리세요. 처음 쓰는 센서는 몇 시간 켜 두면 안정됩니다. |
| `ValueError: caution_off는 caution_on보다 작아야 합니다.` | `sensor_config.py`의 `GAS_THRESHOLDS`에서 풀리는 기준(off)이 들어가는 기준(on)보다 낮아야 합니다. |

---

## 8. 새 하드웨어 추가하기

릴레이, 모터 같은 새 장치를 추가하는 방법은 [`ADD_DEVICE.md`](ADD_DEVICE.md)를 참고하세요.

---

## 9. 다음 단계

- [x] 1단계: 장치부 (신호등 LED, 부저, 워터펌프, 환풍기)
- [x] 센서부: 가스 센서 읽기 + 상태 판정
- [ ] 2단계: 제어부 (정상/주의/위험 상태별 규칙, 워터펌프와 환풍기를 켤 조건)
- [ ] 3단계: 임시 수신부 (키보드 입력으로 테스트)
- [ ] 4단계: 메시지 형식 + 해석부
- [ ] 5단계: MQTT 수신부 (파이 한 대 구성이라 꼭 필요하지 않음. 원격 모니터링이 필요할 때 다시 결정)
