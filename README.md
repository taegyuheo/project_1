# 신호등 LED + 부저 + 워터펌프 프로젝트

다른 라즈베리파이에서 받은 상태(정상 / 주의 / 위험)에 따라
신호등 LED(빨강, 노랑, 초록)와 능동 부저를 동작시키는 프로젝트입니다.
워터펌프(릴레이 모듈)도 장치로 추가되어 있습니다.

현재는 **1단계: 장치부**까지 완성된 상태입니다.
(워터펌프를 언제 켤지는 아직 정하지 않았고, 2단계 제어부에서 정할 예정입니다.)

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
├── config.py              # 설정값 (핀 번호, 부저 속도표, 펌프 릴레이 방식)
├── hardware_check.py      # 실제 LED, 부저, 워터펌프를 확인하는 스크립트
├── devices/               # 장치 클래스 모음
│   ├── __init__.py        # devices 폴더를 패키지로 만들어 주는 파일
│   ├── base.py            # 공통 부모 클래스 (Device)
│   ├── traffic_light.py   # 신호등 LED 클래스 (TrafficLight)
│   ├── buzzer.py          # 부저 클래스 (Buzzer)
│   └── water_pump.py      # 워터펌프 클래스 (WaterPump)
└── tests/
    └── test_devices.py    # 자동 테스트 (가짜 핀 사용)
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
| GND | GND | 6, 9, 14번 등 |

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
> 켜라고 했는데 꺼지거나 반대로 동작하면 `config.py`의 `PUMP_ACTIVE_HIGH`를 `False`로 바꾸세요.

다른 핀을 쓰고 싶으면 `config.py`의 숫자만 바꾸면 됩니다.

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

---

## 4. 실행하기

> 💡 모든 명령은 **반드시 `project` 폴더 안에서** 실행하세요.

```bash
cd ~/project
```

### 4-1. 실제 하드웨어 확인

```bash
python3 hardware_check.py
```

5초씩 아래 순서로 바뀌면 성공입니다.

1. 초록 LED, 부저 없음
2. 노랑 LED, 부저 느리게
3. 빨강 LED, 부저 빠르게
4. 다시 초록 LED, 부저 멈춤
5. 워터펌프 2초 켜기
6. 워터펌프 끄기

중간에 멈추려면 **Ctrl+C**를 누르세요. 어떻게 끝나든 LED, 부저, 워터펌프는 꺼집니다.

> 💡 펌프는 물 없이 오래 돌리면 고장 날 수 있습니다.
> 처음 확인할 때는 펌프에 물을 연결하지 말고 릴레이의 딸깍 소리나 표시등만 확인하세요.

### 4-2. 자동 테스트

하드웨어 없이 가짜 핀(`MockFactory`)으로 코드가 제대로 동작하는지 검사합니다.

```bash
python3 -m pytest
```

**모두 통과했을 때**

```
................                [100%]
16 passed in 0.10s
```

점(`.`) 하나가 테스트 하나입니다.

**실패했을 때**

```
..F.............                [100%]
FAILED tests/test_devices.py::test_신호등_색을_바꾸면_이전_색은_꺼짐
1 failed, 15 passed
```

`F`가 실패한 테스트입니다. 아래쪽에 어떤 줄에서 왜 실패했는지 자세히 나옵니다.

**테스트 결과를 더 자세히 보고 싶을 때**

```bash
python3 -m pytest -v
```

> 💡 코드를 고친 뒤에는 항상 `python3 -m pytest`를 한 번 돌려서
> 예전 기능이 망가지지 않았는지 확인하세요.

---

## 5. 설정 바꾸기 (`config.py`)

### 핀 번호

```python
RED_PIN = 17
YELLOW_PIN = 27
GREEN_PIN = 22
BUZZER_PIN = 23
PUMP_PIN = 18
```

### 워터펌프 릴레이 방식

릴레이 모듈이 HIGH일 때 켜지면 `True`, LOW일 때 켜지면 `False`입니다.

```python
PUMP_ACTIVE_HIGH = True
```

### 부저 속도

`(울리는 시간, 쉬는 시간)` 형태이고 단위는 초입니다.
`hardware_check.py`로 직접 들어 보면서 조정하세요.

```python
BUZZER_SPEEDS = {
    "slow": (0.2, 0.8),  # 노랑(주의)일 때
    "fast": (0.1, 0.2),  # 빨강(위험)일 때
}
```

---

## 6. 코드에서 장치 사용하기

```python
from devices import TrafficLight, Buzzer, WaterPump
import config

light = TrafficLight(config.RED_PIN, config.YELLOW_PIN, config.GREEN_PIN)
buzzer = Buzzer(config.BUZZER_PIN, speeds=config.BUZZER_SPEEDS)
pump = WaterPump(config.PUMP_PIN, active_high=config.PUMP_ACTIVE_HIGH)

light.on("red")        # 빨강만 켜기 ("red", "yellow", "green")
buzzer.beep("fast")    # 빠르게 반복 ("slow", "fast")

print(light.status())  # {'device': 'traffic_light', 'color': 'red'}
print(buzzer.status()) # {'device': 'buzzer', 'speed': 'fast'}

pump.on()              # 워터펌프 켜기 (off()를 부를 때까지 계속 돌아감)
print(pump.status())   # {'device': 'water_pump', 'on': True}

buzzer.off()           # 부저 끄기
light.off()            # LED 모두 끄기
pump.off()             # 워터펌프 끄기

light.close()          # 끄고 핀 반납 (프로그램 끝날 때)
buzzer.close()
pump.close()
```

---

## 7. 오류가 날 때

| 오류 메시지 | 원인과 해결 |
|---|---|
| `ModuleNotFoundError: No module named 'devices'` | `project` 폴더 밖에서 실행했습니다. `cd ~/project` 후 다시 실행하세요. |
| `ModuleNotFoundError: No module named 'gpiozero'` | gpiozero를 설치하세요. 가상환경을 쓴다면 `--system-site-packages` 옵션으로 만들어야 합니다. |
| `ModuleNotFoundError: No module named 'pytest'` | `sudo apt install python3-pytest`로 설치하세요. |
| `GPIOPinInUse` 또는 "pin is in use" | 다른 프로그램이 그 핀을 쓰고 있습니다. 이전에 실행한 프로그램을 종료하세요. |
| `ValueError: 허용되지 않은 색상입니다` | `"red"`, `"yellow"`, `"green"` 중 하나만 쓸 수 있습니다. |
| `ValueError: 허용되지 않은 속도입니다` | `config.py`의 `BUZZER_SPEEDS`에 있는 이름(`"slow"`, `"fast"`)만 쓸 수 있습니다. |
| `RuntimeError: 이미 반납(close)한 장치는...` | `close()`한 뒤에 장치를 다시 사용했습니다. 새로 만들어서 쓰세요. |
| LED가 안 켜짐 | LED 방향(긴 다리가 GPIO 쪽), 저항, GND 연결, 핀 번호를 확인하세요. |
| 부저가 안 울림 | 부저의 +/− 방향과 능동(Active) 부저인지 확인하세요. 수동 부저는 소리가 거의 안 납니다. |
| 펌프가 반대로 동작함 (켜라는데 꺼지고, 끄라는데 켜짐) | 릴레이 모듈이 LOW일 때 켜지는 제품입니다. `config.py`의 `PUMP_ACTIVE_HIGH`를 `False`로 바꾸세요. |
| 릴레이는 딸깍하는데 펌프가 안 돎 | 펌프 전원 연결(별도 전원, 릴레이 COM / NO 접점)을 확인하세요. |

---

## 8. 새 하드웨어 추가하기

릴레이, 모터 같은 새 장치를 추가하는 방법은 [`ADD_DEVICE.md`](ADD_DEVICE.md)를 참고하세요.

---

## 9. 다음 단계

- [x] 1단계: 장치부 (신호등 LED, 부저, 워터펌프)
- [ ] 2단계: 제어부 (정상/주의/위험 상태별 규칙)
- [ ] 3단계: 임시 수신부 (키보드 입력으로 테스트)
- [ ] 4단계: 메시지 형식 + 해석부
- [ ] 5단계: MQTT 수신부
