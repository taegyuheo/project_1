# 프로젝트 현황 (Claude 인수인계용)

> 이 문서는 다른 컴퓨터나 새 대화에서 Claude가 이 프로젝트를 이어서 작업할 수 있도록
> **폴더 구성, 설계 결정 사항, 파일 위치**를 정리한 것입니다.
> Claude가 `project` 폴더를 읽을 수 있는 상태에서 "PROJECT_STATUS.md를 읽고 이 프로젝트를 이어서 하자"라고 하면 됩니다.
>
> 작성일: 2026-11-29 (워터펌프 추가 반영: 2026-11-30)

---

## 1. 프로젝트 개요

- **하드웨어**: Raspberry Pi 4
- **언어**: Python 3 (객체 지향으로 작성)
- **목표**: 다른 라즈베리파이에서 **MQTT**로 받은 상태 데이터에 따라
  신호등 LED(빨강·노랑·초록)와 능동(Active) 부저를 동작시킴
- **워터펌프**: 릴레이 모듈(GPIO18)로 켜고 끄는 장치로 추가됨. **언제 켤지는 미정** (아래 참고)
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

---

## 2. 진행 상황

- [x] **1단계: 장치부** (신호등 LED, 부저, 워터펌프) ← 완료
- [ ] 2단계: 제어부 (상태별 규칙: 초록/노랑/빨강 → LED + 부저)
- [ ] 3단계: 임시 수신부 (키보드 입력으로 테스트, 나중에 MQTT 수신부와 같은 방식으로 제어부에 전달)
- [ ] 4단계: 메시지 형식 + 해석부
- [ ] 5단계: MQTT 수신부

개발 방향: **안쪽(장치부)부터 만들고 바깥쪽(통신)으로** 넓혀 감.
통신 세부 사항과 메시지 형식은 아직 정하지 않음.

> ⚠️ 이 코드는 작업 환경에서 gpiozero를 흉내 낸 가짜 모듈로만 검증했고,
> **실제 라즈베리파이에서는 아직 실행해 보지 않음**.
>
> ⚠️ 워터펌프 코드와 테스트 5개(총 16개)는 **작성만 했고 한 번도 실행하지 않음**.
> (작성한 Windows PC에는 gpiozero가 없어서 pytest가 시작되지 못함. 라즈베리파이에서 `python3 -m pytest`로 확인 필요)
> 특히 `active_high=False` 테스트가 가짜 핀 동작에 기대고 있어 실패할 가능성이 있음.

---

## 3. 폴더 구조

```
project/
├── README.md              # 실행·테스트 방법 안내
├── ADD_DEVICE.md          # 새 하드웨어 추가하는 방법 (릴레이 예시)
├── PROJECT_STATUS.md      # 이 파일 (Claude 인수인계용)
├── config.py              # 설정값 (핀 번호, 부저 속도표, 펌프 릴레이 방식)
├── hardware_check.py      # 실제 LED, 부저, 워터펌프를 확인하는 스크립트
├── devices/               # 장치부: 하드웨어를 감싸는 클래스 모음
│   ├── __init__.py        # 패키지 표시 + 클래스 내보내기
│   ├── base.py            # 공통 부모 클래스 (Device)
│   ├── traffic_light.py   # 신호등 LED 클래스 (TrafficLight)
│   ├── buzzer.py          # 부저 클래스 (Buzzer)
│   └── water_pump.py      # 워터펌프 클래스 (WaterPump)
└── tests/
    └── test_devices.py    # 자동 테스트 (gpiozero MockFactory 사용, 16개)
```

앞으로 추가될 예정: `controller/`, `parser/`, `receiver/` 폴더와 전체 실행용 `main.py`

### 파일 간 관계

```
config.py ──────────┐
                    ▼
hardware_check.py ──▶ devices/ ◀── tests/test_devices.py
                        │
                        ├── traffic_light.py ─┐
                        ├── buzzer.py ────────┼──▶ base.py (부모 클래스 Device)
                        └── water_pump.py ────┘
```

- `devices/` 안의 파일은 `config.py`를 **직접 읽지 않음**. 필요한 값은 생성자로 넘겨받음.
- 명령은 항상 `project` 폴더 안에서 실행 (`python3 hardware_check.py`, `python3 -m pytest`).

### 배선 (config.py 기준)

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
릴레이 모듈이 LOW일 때 켜지는 제품이면 `config.py`의 `PUMP_ACTIVE_HIGH = False`.

---

## 4. 설계 결정 사항

### 전체 구조 (계획)

```
[다른 라즈베리파이] ─MQTT─▶ [수신부] ─▶ [해석부] ─▶ [제어부] ─▶ [장치부: 신호등, 부저]
```

| 층 | 역할 |
|---|---|
| 수신부 | MQTT로 데이터 받기만 함 (LED/부저 모름). 방식이 바뀌어도 여기만 수정 |
| 해석부 | 받은 데이터(JSON 등)를 검사해서 명령/상태로 변환 |
| 제어부 | 상태별 규칙 적용 (초록/노랑/빨강 → LED + 부저 묶어서 동작) |
| 장치부 | gpiozero를 감싸서 의미 있는 기능만 제공 |
| main.py | 객체를 만들고 연결하는 조립 담당 |

### 장치부 설계 원칙

- 모든 장치는 `Device`를 상속하고 `off()`, `status()`, `release()`를 반드시 구현
- `close()`는 `Device`에 공통으로 있음: `off()` → `release()` 순서, 두 번 불러도 안전
- gpiozero는 **상속하지 않고 내부에 감쌈** (컴포지션)
- 핀 번호와 설정값은 생성자로 받음 (의존성 주입), 테스트용 `pin_factory=None` 매개변수 있음
- 색상과 속도는 **문자열**로 받음 (`"red"`, `"yellow"`, `"green"` / `"slow"`, `"fast"`). 허용하지 않은 값은 `ValueError`
- 같은 명령이 다시 오면 아무것도 하지 않음 (부저 주기가 끊기지 않게)
- `WaterPump`는 gpiozero `OutputDevice`를 감쌈. 릴레이 극성은 `active_high` 매개변수(기본 `True`)로 받고, 값은 `config.py`의 `PUMP_ACTIVE_HIGH`
- `status()`는 딕셔너리 반환 → 나중에 MQTT `status` 토픽으로 JSON 전송 예정
- gpiozero `TrafficLights`에는 `active_high` 옵션이 없어서 사용하지 않음. 노랑은 `amber=`로 생성, `.amber`로 접근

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

### 기타 주의 사항

- 실제 하드웨어를 움직이는 스크립트 이름을 `*_test.py`나 `test_*.py`로 짓지 말 것 (pytest가 자동으로 실행해 버림). 그래서 `manual_test.py` → `hardware_check.py`로 이름을 바꿈
- 최신 Raspberry Pi OS에서 pip 설치 시 `externally-managed-environment` 오류 → `apt` 사용 또는 `python3 -m venv --system-site-packages`

---

## 5. 파일 안내

코드는 이 문서에 넣지 않았습니다. **항상 실제 파일을 직접 읽어서** 확인하세요.
(모든 경로는 `project/` 폴더 기준)

| 파일 | 역할 | 들어 있는 것 |
|---|---|---|
| `config.py` | 설정값 | `RED_PIN`, `YELLOW_PIN`, `GREEN_PIN`, `BUZZER_PIN`, `PUMP_PIN`, `PUMP_ACTIVE_HIGH`, `BUZZER_SPEEDS` (`{"slow": (울림, 쉼), "fast": (...)}`, 단위 초) |
| `hardware_check.py` | 실제 하드웨어 확인 | 초록 → 노랑+slow → 빨강+fast → 초록을 5초씩 실행한 뒤, 워터펌프 2초 켜기 → 끄기. `try`/`finally`로 항상 `close()` |
| `devices/__init__.py` | 패키지 + 내보내기 | `Device`, `Buzzer`, `TrafficLight`, `WaterPump`를 `from devices import ...`로 쓸 수 있게 함 |
| `devices/base.py` | 공통 부모 클래스 | `Device`: `off()`, `status()`, `release()` (자식이 구현, 안 하면 `NotImplementedError`), `close()`, `check_open()`, `closed` 변수 |
| `devices/traffic_light.py` | 신호등 LED | `COLORS` 목록, `TrafficLight(red_pin, yellow_pin, green_pin, pin_factory=None)`: `on(color)`, `off()`, `status()`, `release()`. 윗부분에 gpiozero `TrafficLights` 사용법 주석 |
| `devices/buzzer.py` | 능동 부저 | `DEFAULT_SPEEDS`, `Buzzer(pin, speeds=None, pin_factory=None)`: `beep(speed)`, `off()`, `status()`, `release()`. 윗부분에 gpiozero `Buzzer` 사용법 주석 |
| `devices/water_pump.py` | 워터펌프 | `WaterPump(pin, active_high=True, pin_factory=None)`: `on()`, `off()`, `status()`, `release()`. 이미 켜져 있으면 `on()`은 아무것도 안 함. 윗부분에 gpiozero `OutputDevice` 사용법 주석 |
| `tests/test_devices.py` | 자동 테스트 | `MockFactory`로 가짜 핀 사용, 테스트 16개 (신호등 6, 부저 5, 워터펌프 5) (함수 이름은 한국어) |
| `README.md` | 사용자용 안내 | 설치, 실행, 테스트, 오류 해결 방법 |
| `ADD_DEVICE.md` | 확장 가이드 | 새 장치 클래스 기본 틀, 릴레이 예시, 체크리스트 |

### 실행 명령 (`project` 폴더에서)

```bash
python3 hardware_check.py   # 실제 LED와 부저 확인
python3 -m pytest           # 자동 테스트
```

---

## 6. 다음에 할 일

**2단계: 제어부**를 만들 차례입니다.

- 신호등과 부저(그리고 워터펌프) 객체를 생성자로 넘겨받음
- 상태(초록/노랑/빨강)를 받아서 위 1장의 규칙대로 LED와 부저를 함께 동작
- **워터펌프를 어떤 상태/명령에서 켤지 먼저 정하기** (자동 꺼짐 시간 포함)
- 모든 장치를 한 번에 끄는 기능
- 초보자용 문법으로 작성하고, 한국어 주석을 자세히 달기
