# 프로젝트 현황 (Claude 인수인계용)

> 이 문서는 다른 컴퓨터나 새 대화에서 Claude가 이 프로젝트를 이어서 작업할 수 있도록
> **폴더 구성, 설계 결정 사항, 파일 위치**를 정리한 것입니다.
> Claude가 `project` 폴더를 읽을 수 있는 상태에서 "PROJECT_STATUS.md를 읽고 이 프로젝트를 이어서 하자"라고 하면 됩니다.
>
> 작성일: 2026-11-29 (워터펌프, 가스 센서 추가 반영: 2026-11-30)

---

## 1. 프로젝트 개요

- **하드웨어**: Raspberry Pi 4 (출력 파이) + Raspberry Pi 4 (센서 파이). 센서 파이의 OS는 기록하지 않음
- **언어**: Python 3 (객체 지향으로 작성)
- **목표**: 다른 라즈베리파이에서 **MQTT**로 받은 상태 데이터에 따라
  신호등 LED(빨강·노랑·초록)와 능동(Active) 부저를 동작시킴
- **워터펌프**: 릴레이 모듈(GPIO18)로 켜고 끄는 장치로 추가됨. **언제 켤지는 미정** (아래 참고)
- **가스 센서**: **센서 파이**에 MQ-2 + PCF8591(I2C A/D 변환 모듈)을 연결. 센서 파이가 값을 읽어
  정상/주의/위험으로 **판정**하고, 그 상태를 MQTT로 출력 파이에 보낼 계획 (**MQTT 전송은 아직 없음**)
- **사용 라이브러리**: `gpiozero` (Raspberry Pi OS 기본 설치), 테스트는 `pytest`
- **개발자 수준**: Python 초보 → **코드는 초보자용으로 쉽게** 작성하기로 함

### 상태별 동작 규칙 (확정)

| 상태 | LED | 부저 |
|---|---|---|
| 초록 (정상) | green 계속 켜짐 | 끔 |
| 노랑 (주의) | yellow 계속 켜짐 | 반복, `slow` |
| 빨강 (위험) | red 계속 켜짐 | 반복, `fast` |

- 부저는 **초록으로 바뀔 때까지 계속 울림** (최대 울림 시간 없음)
- LED는 **깜빡이지 않고 계속 켜짐**, 한 번에 **한 색만** 켜짐
- **워터펌프는 위 표에 없음**: 어떤 상태일 때 켤지는 아직 정하지 않음. 제어부(2단계)를 만들 때 함께 정할 것
  - 펌프가 계속 켜진 채 남는 사고를 막기 위해 **최대 작동 시간(자동 꺼짐)** 도입을 권장하는 중 (부저와 달리 시간 제한을 두는 쪽이 안전)
- **센서 파이의 상태 이름**은 `normal` / `caution` / `danger` (+ `warming_up`, `error`)이고,
  제어부에서 초록 / 노랑 / 빨강으로 대응시킬 계획. **`warming_up`과 `error`를 받았을 때의 동작은 미정** (제어부에서 정할 것)

---

## 2. 진행 상황

- [x] **1단계: 장치부** (신호등 LED, 부저, 워터펌프) ← 완료
- [x] **센서부** (센서 파이: PCF8591 읽기, MQ-2 상태 판정, 확인 스크립트, 자동 테스트) ← 코드 완료, 실제 센서 판정 확인은 남음
- [ ] 2단계: 제어부 (상태별 규칙: 초록/노랑/빨강 → LED + 부저)
- [ ] 3단계: 임시 수신부 (키보드 입력으로 테스트, 나중에 MQTT 수신부와 같은 방식으로 제어부에 전달)
- [ ] 4단계: 메시지 형식 + 해석부
- [ ] 5단계: MQTT 수신부

개발 방향: **안쪽(장치부)부터 만들고 바깥쪽(통신)으로** 넓혀 감.
통신 세부 사항과 메시지 형식은 아직 정하지 않음.

> 🔍 **검증 상태 (2026-11-30 기준)**
>
> - 작성한 Windows PC에서 `pytest` **42개 통과** (장치 16 + 센서 26). 가짜 핀, 가짜 I2C 버스, 가짜 시계로만 검증한 것
> - **출력 파이**: 워터펌프 **릴레이는 실제로 딸깍 동작하는 것을 확인함**. 펌프 자체는 외부 전원이 없어 **미확인**.
>   신호등과 부저를 실제 하드웨어로 확인한 결과는 이 문서에 기록되어 있지 않음
> - **센서 파이**: PCF8591 인식(`i2cdetect`에서 48), 값 읽기, 손소독제 반응(평소 32~33 → 최대 180)까지 확인함.
>   **`GasSensor` 판정 코드와 새 `sensor_check.py`를 실제 센서에서 돌려 본 결과는 아직 없음**

---

## 3. 폴더 구조

```
project/
├── README.md              # 실행·테스트 방법 안내
├── ADD_DEVICE.md          # 새 하드웨어 추가하는 방법 (릴레이 예시)
├── PROJECT_STATUS.md      # 이 파일 (Claude 인수인계용)
├── devices_config.py      # 출력 파이 설정값 (핀 번호, 부저 속도표, 펌프 릴레이 방식)
├── sensor_config.py       # 센서 파이 설정값 (채널, 간격, 기준값 등)
├── device_check.py        # [출력 파이] 실제 LED, 부저, 워터펌프를 확인하는 스크립트
├── sensor_check.py        # [센서 파이] 가스 센서 값과 상태를 확인하는 스크립트
├── devices/               # 장치부: 하드웨어를 감싸는 클래스 모음
│   ├── __init__.py        # 패키지 표시 + 클래스 내보내기
│   ├── base.py            # 공통 부모 클래스 (Device)
│   ├── traffic_light.py   # 신호등 LED 클래스 (TrafficLight)
│   ├── buzzer.py          # 부저 클래스 (Buzzer)
│   └── water_pump.py      # 워터펌프 클래스 (WaterPump)
├── sensor/                # 센서부: 센서 파이에서 쓰는 코드 모음
│   ├── __init__.py        # 패키지 표시 + 클래스 내보내기
│   ├── pcf8591.py         # PCF8591 값 읽기 (PCF8591, value_to_voltage)
│   └── gas_sensor.py      # MQ-2 상태 판정 (GasSensor)
└── tests/
    ├── test_devices.py    # 장치 자동 테스트 (gpiozero MockFactory 사용, 16개)
    └── test_sensor.py     # 센서 자동 테스트 (가짜 버스, 가짜 센서값, 가짜 시계 사용, 26개)
```

앞으로 추가될 예정: `controller/`, `parser/`, `receiver/` 폴더와 전체 실행용 `main.py`

### 파일 간 관계

```
devices_config.py ──┐
                    ▼
device_check.py ────▶ devices/ ◀── tests/test_devices.py
                        │
                        ├── traffic_light.py ─┐
                        ├── buzzer.py ────────┼──▶ base.py (부모 클래스 Device)
                        └── water_pump.py ────┘

sensor_config.py ───┐
                    ▼
sensor_check.py ────▶ sensor/ ◀── tests/test_sensor.py
                        │
                        ├── pcf8591.py ───────── PCF8591: 채널 값을 0~255로 읽음
                        └── gas_sensor.py ────── GasSensor: PCF8591 객체를 받아서 상태 판정
```

- `devices/` 안의 파일은 `devices_config.py`를 **직접 읽지 않음**. 필요한 값은 생성자로 넘겨받음.
- `sensor/gas_sensor.py`도 `sensor_config.py`를 **직접 읽지 않음**. 값은 생성자로 넘겨받음.
- 설정 파일은 **코드 폴더 밖(맨 위)** 에 두고 이름을 폴더와 맞춤: `devices/` ↔ `devices_config.py`, `sensor/` ↔ `sensor_config.py`.
  읽는 쪽은 `device_check.py`, `sensor_check.py` (그리고 나중에 `main.py`)
- 명령은 항상 `project` 폴더 안에서 실행 (`python3 device_check.py`, `python3 -m pytest`).

### 배선 (devices_config.py 기준)

| 부품 | GPIO (BCM) | 물리 핀 |
|---|---|---|
| 빨강 LED | GPIO17 | 11 |
| 노랑 LED | GPIO27 | 13 |
| 초록 LED | GPIO22 | 15 |
| 부저 | GPIO23 | 16 |
| 워터펌프 릴레이 (IN) | GPIO18 | 12 |

LED 배선: `GPIO → 저항(220~330Ω) → LED(+) → LED(−) → GND` (active high)

워터펌프 배선: `GPIO18 → 릴레이 IN`, `5V → 릴레이 VCC`, `GND → 릴레이 GND`.
펌프 전원은 파이와 **별도 전원**을 쓰고 릴레이 접점(COM/NO)으로 연결 (GPIO로 펌프 직접 구동 금지).
릴레이 모듈이 LOW일 때 켜지는 제품이면 `devices_config.py`의 `PUMP_ACTIVE_HIGH = False`.

### 센서 파이 배선 (MQ-2 + PCF8591)

| 부품 | 연결 |
|---|---|
| PCF8591 Vcc | 3.3V (1번 핀) |
| PCF8591 Gnd | GND (9번 핀) |
| PCF8591 Sda / Scl | GPIO2 (3번 핀) / GPIO3 (5번 핀) |
| MQ-2 VCC / GND | 5V (2번 핀) / GND (6번 핀) |
| MQ-2 DO | 연결 안 함 |
| MQ-2 AO | 분압 저항(R1, R2) → PCF8591 IN0 |

- 분압: `MQ-2 AO ─[R1]─┬─ IN0`, `IN0 ─[R2]─ GND`. **R1:R2 비율은 약 1:2**를 쓰는 중이고 **정확한 저항값은 기록하지 않음**
- PCF8591(Keyestudio 모듈)은 I2C 풀업 저항이 달려 있어서 **반드시 3.3V**로 연결 (5V면 SDA/SCL이 5V가 되어 파이 손상 위험)
- 분압 저항이 필요한 이유: MQ-2는 5V 동작이라 AO가 최대 약 5V, PCF8591 입력은 전원 전압(3.3V)을 넘으면 안 됨
- **저항을 바꾸면 기준값을 다시 측정해야 함** (저항이 작으면 센서 출력을 끌어당겨 값이 낮게 읽힘, 큰 값 권장)
- PCF8591 사진상 핀 헤더가 납땜되어 있지 않은 것처럼 보였음 → 접촉 불량 주의 (I2C 인식이 되고 값이 읽히는 것은 확인함)

---

## 4. 설계 결정 사항

### 전체 구조 (계획)

```
[센서 파이: MQ-2 → PCF8591 → GasSensor(상태 판정)]
        │
        └─MQTT─▶ [수신부] ─▶ [해석부] ─▶ [제어부] ─▶ [장치부: 신호등, 부저, 워터펌프]
                 └──────────────── 출력 파이 ────────────────┘
```

(센서 파이에서 `GasSensor`까지는 만들었고, MQTT 전송부터 오른쪽은 아직 만들지 않음. 장치부는 완료.)

| 층 | 역할 |
|---|---|
| 수신부 | MQTT로 데이터 받기만 함 (LED/부저 모름). 방식이 바뀌어도 여기만 수정 |
| 해석부 | 받은 데이터(JSON 등)를 검사해서 명령/상태로 변환 |
| 제어부 | 상태별 규칙 적용 (초록/노랑/빨강 → LED + 부저 묶어서 동작) |
| 장치부 | gpiozero를 감싸서 의미 있는 기능만 제공 |
| main.py | 객체를 만들고 연결하는 조립 담당 |
| 센서부 (센서 파이) | 가스 센서 값을 읽어 정상/주의/위험으로 판정 (`sensor/`). 판정한 상태를 MQTT로 보내는 부분은 아직 없음 |

### 장치부 설계 원칙

- 모든 장치는 `Device`를 상속하고 `off()`, `status()`, `release()`를 반드시 구현
- `close()`는 `Device`에 공통으로 있음: `off()` → `release()` 순서, 두 번 불러도 안전
- gpiozero는 **상속하지 않고 내부에 감쌈** (컴포지션)
- 핀 번호와 설정값은 생성자로 받음 (의존성 주입), 테스트용 `pin_factory=None` 매개변수 있음
- 색상과 속도는 **문자열**로 받음 (`"red"`, `"yellow"`, `"green"` / `"slow"`, `"fast"`). 허용하지 않은 값은 `ValueError`
- 같은 명령이 다시 오면 아무것도 하지 않음 (부저 주기가 끊기지 않게)
- `WaterPump`는 gpiozero `OutputDevice`를 감쌈. 릴레이 극성은 `active_high` 매개변수(기본 `True`)로 받고, 값은 `devices_config.py`의 `PUMP_ACTIVE_HIGH`
- `status()`는 딕셔너리 반환 → 나중에 MQTT `status` 토픽으로 JSON 전송 예정
- gpiozero `TrafficLights`에는 `active_high` 옵션이 없어서 사용하지 않음. 노랑은 `amber=`로 생성, `.amber`로 접근

### 센서부 설계 원칙

- `sensor/`는 **값을 읽는 쪽**이라 `Device`를 상속하지 않음 (`off()` 같은 약속이 맞지 않음). 출력 장치(`devices/`)와 폴더를 분리
- `PCF8591(address=0x48, bus_number=1, bus=None)`: `read(channel)`이 0~255를 돌려줌. 테스트용으로 가짜 `bus`를 넣을 수 있음
  - `smbus`는 **실제로 필요할 때만 import** → smbus가 없는 PC에서도 테스트 가능
  - 읽을 때 제어 바이트는 `0x40 | 채널`, 첫 번째 읽은 값은 버리고 **두 번째 값을 사용**
- `GasSensor(adc, channel, thresholds, average_count, warmup_seconds, max_failures, clock=None)`
  - 설정 파일을 직접 읽지 않고 생성자로 받음. `clock`은 테스트에서 가짜 시계를 넣는 자리
  - `update()`가 한 번 읽고 상태를 돌려줌 (**기다리는 일은 호출하는 쪽이 함**), `status()`는 `{"device": "gas_sensor", "state": ..., "value": 평균}`
  - `GasSensor`는 `adc`를 닫지 않음 (만든 쪽이 `adc.close()`)
- 상태 이름은 문자열 5가지: `"warming_up"`, `"normal"`, `"caution"`, `"danger"`, `"error"`
- **기준값** (`sensor_config.py`): 주의 60 이상이면 진입, 50 이하가 되어야 해제 / 위험 130 이상이면 진입, 100 이하가 되어야 해제
  - 근거: 평소 32~33, 손소독제 최대 180, 180에서 70까지 빠르게 내려온 뒤 평소까지 1씩 천천히 내려옴 (그래서 손소독제를 치운 뒤 "주의"가 약 20초 남음)
  - 진입/해제 기준을 다르게 둔 이유: 기준선 근처에서 상태가 깜빡이는 것을 막기 위해 (히스테리시스)
- **위험으로 올라갈 때는 기다리지 않고 즉시**, 내려올 때는 해제 기준 아래로 내려가야 함 (위험 → 주의 → 정상 순서로 한 단계씩)
- 평균은 최근 3개, 읽는 간격은 0.5초, 예열은 60초 (예열 중에는 값이 높아도 `"warming_up"`이고 판정하지 않음)
- **읽기 실패는 정상으로 처리하지 않음**: 1~2번은 이전 상태 유지, 연속 3번이면 `"error"`. 한 번 성공하면 횟수 초기화, 오류에서 돌아오면 평균 목록을 비움

### 초보자용으로 의도적으로 뺀 것

`ABC`/`@abstractmethod`, `@dataclass`, `Enum`, `@property`, 타입 힌트, `threading.Lock`
→ 처음에 이런 문법을 쓴 버전을 만들었다가, 사용자가 어렵다고 해서 쉬운 버전으로 다시 작성함.
→ **`threading.Lock`은 MQTT 수신부를 붙일 때 다시 추가 예정** (MQTT 콜백 스레드와 메인 스레드가 동시에 장치에 명령할 수 있기 때문)

### MQTT 관련 논의 내용 (아직 미확정)

- 메시지는 **상태 방식** 추천: 보내는 쪽은 "정상/주의/위험"만 알리고, LED·부저 동작은 받는 쪽 제어부가 결정
- 형식은 JSON 추천, `version`, `timestamp` 항목 넣기 권장
- 토픽 예: `myproject/alarm01/cmd` (받는 쪽 구독), `myproject/alarm01/status` (상태 보고)
- QoS 1, 상태 방식이면 Retain 켜기, LWT로 연결 끊김 감지
- 브로커: Mosquitto를 받는 쪽 라즈베리파이에 설치하는 방안
- 라이브러리: `paho-mqtt`
- **미결정**: 연결이 끊겼을 때 부저와 LED를 어떻게 할지 (빨강 상태에서 끊기면 부저가 계속 울림)
  - 워터펌프가 켜진 채 연결이 끊기면 물이 계속 나오거나 공회전할 수 있어 더 위험함 → 자동 꺼짐과 함께 정할 것
- 센서 파이는 `GasSensor`가 판정한 **상태만** 보내는 방식으로 정리됨 (위의 "상태 방식 추천"과 같은 방향). `status()` 딕셔너리를 JSON으로 보낼 수 있음
- **미결정**: `warming_up`, `error` 상태를 메시지로 보낼지, 보낸다면 받는 쪽이 어떻게 처리할지
- **미결정**: 센서 파이 쪽 MQTT 전송 코드의 위치 (아직 없음)

### 기타 주의 사항

- 실제 하드웨어를 움직이는 스크립트 이름을 `*_test.py`나 `test_*.py`로 짓지 말 것 (pytest가 자동으로 실행해 버림). 그래서 `manual_test.py` → `hardware_check.py` → `device_check.py`로 이름을 바꿈 (센서 쪽 `sensor_check.py`와 이름을 맞춤)
- 최신 Raspberry Pi OS에서 pip 설치 시 `externally-managed-environment` 오류 → `apt` 사용 또는 `python3 -m venv --system-site-packages`
- 센서 파이 설치: I2C 켜기(`raspi-config`) + `sudo apt install i2c-tools python3-smbus`, 확인은 `i2cdetect -y 1`에서 `48`
- **PCF8591 제어 바이트에 `0x40`이 필요함**: 채널 번호만 보냈더니 변환 결과가 안 오고 **128(0x80, 1.65V)만 계속 읽혔음**
  (IN0을 3.3V에 직접 연결해도 128). `0x40 | 채널`로 고친 뒤 정상 동작. 값이 128로 고정되면 이 문제를 먼저 의심할 것
- MQ-2는 히터가 있어서 따뜻해지고 **처음 켤 때 약한 냄새**가 남. 처음 쓰는 센서는 몇 시간 켜 두면(번인) 값이 안정됨. 켠 직후에는 값이 높게 나옴
- MQ-2는 취미용 센서라 **실제 가스 누출 경보 장치를 대신할 수 없음**. 값은 상대적인 값이고 온도/습도/예열에 따라 달라짐
- 기준값은 손소독제(알코올 증기)로 잰 것이라 **실제로 감지할 가스(LPG 등)가 정해지면 다시 재야 함**
- 센서 코드는 `smbus`가 없는 PC에서도 테스트할 수 있지만, `sensor_check.py`는 센서 파이에서만 실행 가능
- 이름 변경 이력: `config.py` → `devices_config.py`, `sensor/sensor_config.py` → `sensor_config.py` (맨 위로 이동). 옛 이름을 쓰는 코드나 문서가 남아 있으면 고칠 것
- GitHub에서 `git clone`하면 폴더 이름이 `project_1`이 됨 (README의 `~/project`는 `~/project_1`로 읽을 것)

---

## 5. 파일 안내

코드는 이 문서에 넣지 않았습니다. **항상 실제 파일을 직접 읽어서** 확인하세요.
(모든 경로는 `project/` 폴더 기준)

| 파일 | 역할 | 들어 있는 것 |
|---|---|---|
| `devices_config.py` | 출력 파이 설정값 (구 `config.py`) | `RED_PIN`, `YELLOW_PIN`, `GREEN_PIN`, `BUZZER_PIN`, `PUMP_PIN`, `PUMP_ACTIVE_HIGH`, `BUZZER_SPEEDS` (`{"slow": (울림, 쉼), "fast": (...)}`, 단위 초) |
| `device_check.py` | 실제 하드웨어 확인 | 초록 → 노랑+slow → 빨강+fast → 초록을 5초씩 실행한 뒤, 워터펌프 2초 켜기 → 끄기. `try`/`finally`로 항상 `close()` |
| `devices/__init__.py` | 패키지 + 내보내기 | `Device`, `Buzzer`, `TrafficLight`, `WaterPump`를 `from devices import ...`로 쓸 수 있게 함 |
| `devices/base.py` | 공통 부모 클래스 | `Device`: `off()`, `status()`, `release()` (자식이 구현, 안 하면 `NotImplementedError`), `close()`, `check_open()`, `closed` 변수 |
| `devices/traffic_light.py` | 신호등 LED | `COLORS` 목록, `TrafficLight(red_pin, yellow_pin, green_pin, pin_factory=None)`: `on(color)`, `off()`, `status()`, `release()`. 윗부분에 gpiozero `TrafficLights` 사용법 주석 |
| `devices/buzzer.py` | 능동 부저 | `DEFAULT_SPEEDS`, `Buzzer(pin, speeds=None, pin_factory=None)`: `beep(speed)`, `off()`, `status()`, `release()`. 윗부분에 gpiozero `Buzzer` 사용법 주석 |
| `devices/water_pump.py` | 워터펌프 | `WaterPump(pin, active_high=True, pin_factory=None)`: `on()`, `off()`, `status()`, `release()`. 이미 켜져 있으면 `on()`은 아무것도 안 함. 윗부분에 gpiozero `OutputDevice` 사용법 주석 |
| `sensor_check.py` | 센서 확인 (센서 파이) | `GasSensor`로 0.5초마다 `[정상] 평균: 32.7  전압: 0.42V ####`처럼 출력. 상태가 바뀌면 `>>> 상태 변화` 출력. `try`/`finally`로 항상 `adc.close()` |
| `sensor/__init__.py` | 패키지 + 내보내기 | `GasSensor`, `PCF8591`, `value_to_voltage`를 `from sensor import ...`로 쓸 수 있게 함. 설정 파일 `sensor_config.py`는 `sensor/` 밖(맨 위)에 있고 `import sensor_config`로 가져옴 |
| `sensor/pcf8591.py` | A/D 변환 모듈 | `CHANNELS`, `CONTROL_BASE`(0x40), `value_to_voltage(value, vref=3.3)`, `PCF8591(address=0x48, bus_number=1, bus=None)`: `read(channel)`, `close()`. 윗부분에 PCF8591/smbus 사용법 주석 |
| `sensor/gas_sensor.py` | 가스 센서 판정 | `GasSensor(...)`: `update()`, `judge(average)`, `warmup_remaining()`, `status()`. 윗부분에 상태 이름과 판정 규칙 주석 |
| `sensor_config.py` | 센서 파이 설정값 | `GAS_CHANNEL`, `VREF`, `READ_INTERVAL`, `AVERAGE_COUNT`, `WARMUP_SECONDS`, `MAX_READ_FAILURES`, `GAS_THRESHOLDS` (`caution_on/off`, `danger_on/off`) |
| `tests/test_devices.py` | 장치 자동 테스트 | `MockFactory`로 가짜 핀 사용, 테스트 16개 (신호등 6, 부저 5, 워터펌프 5) (함수 이름은 한국어) |
| `tests/test_sensor.py` | 센서 자동 테스트 | 가짜 버스(`FakeBus`), 가짜 센서(`FakeAdc`), 가짜 시계(`FakeClock`) 사용, 테스트 26개 (PCF8591 5, 예열 3, 판정 8, 읽기 실패 6, 설정 검사 4). smbus/gpiozero 없이 실행 가능 |
| `README.md` | 사용자용 안내 | 설치, 실행, 테스트, 오류 해결 방법 |
| `ADD_DEVICE.md` | 확장 가이드 | 새 장치 클래스 기본 틀, 릴레이 예시, 체크리스트 |

### 실행 명령 (`project` 폴더에서)

```bash
python3 device_check.py     # [출력 파이] 실제 LED, 부저, 워터펌프 확인
python3 sensor_check.py     # [센서 파이] 가스 센서 값과 상태 확인
python3 -m pytest           # 자동 테스트 전체 (42개)
python3 -m pytest tests/test_sensor.py   # 센서 테스트만
```

---

## 6. 다음에 할 일

**2단계: 제어부**를 만들 차례입니다.

- 신호등과 부저(그리고 워터펌프) 객체를 생성자로 넘겨받음
- 상태(초록/노랑/빨강)를 받아서 위 1장의 규칙대로 LED와 부저를 함께 동작
- **워터펌프를 어떤 상태/명령에서 켤지 먼저 정하기** (자동 꺼짐 시간 포함)
- 모든 장치를 한 번에 끄는 기능
- 센서 파이의 상태(`normal`/`caution`/`danger`)를 받아 초록/노랑/빨강으로 대응시키기
- `warming_up`, `error` 상태를 받았을 때의 동작 정하기 (특히 `error`를 정상처럼 취급하지 않기)
- 초보자용 문법으로 작성하고, 한국어 주석을 자세히 달기

**그 전에 남은 확인**: 센서 파이에서 `python3 sensor_check.py`로 `GasSensor` 판정(예열 → 정상 → 주의 → 위험 → 풀림)이
실제 센서에서 의도대로 바뀌는지 확인하기. 워터펌프는 외부 전원을 준비해서 펌프 자체를 연결해 확인하기.
