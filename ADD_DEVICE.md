# 새 하드웨어 추가하는 방법

새 하드웨어도 신호등(`TrafficLight`)과 부저(`Buzzer`)를 만든 방식 그대로 추가하면 됩니다.
이 문서는 **출력 장치**(LED, 부저, 릴레이, 모터 등) 기준입니다.

> 💡 켜고 끄기만 하는 장치는 이미 만든 `devices/water_pump.py`(릴레이)와 `devices/fan.py`(L293D + DC 모터)가
> 가장 쉬운 실제 예시입니다. 아래 릴레이 예시와 함께 보세요.

---

## 1. 추가하는 순서 (5단계)

| 단계 | 할 일 | 파일 |
|---|---|---|
| 1 | 새 장치 클래스 만들기 | `devices/새장치.py` |
| 2 | 핀 번호 등 설정값 추가 | `devices_config.py` |
| 3 | 밖으로 내보내기 | `devices/__init__.py` |
| 4 | 실제로 동작 확인 | `device_check.py` |
| 5 | 자동 테스트 추가 (선택) | `tests/test_devices.py` |

---

## 2. 장치 클래스의 기본 틀

모든 장치는 이 틀을 따릅니다. `traffic_light.py`, `buzzer.py`도 똑같은 모양입니다.

```python
from gpiozero import 사용할_gpiozero_클래스

from devices.base import Device


class 새장치(Device):                      # ① Device를 물려받기

    def __init__(self, pin, pin_factory=None):
        super().__init__()                 # ② 부모 준비 작업 실행 (꼭 맨 처음에)
        self.장치 = 사용할_gpiozero_클래스(pin, pin_factory=pin_factory)  # ③ gpiozero를 안에 넣기
        self.상태 = None                    # ④ 지금 상태를 기억할 변수

    def 내가_만들_기능(self, 값):            # ⑤ 이 장치만의 기능
        self.check_open()                  #    반납한 장치인지 먼저 확인
        # 잘못된 값이면 ValueError
        # gpiozero로 실제 동작
        # self.상태 업데이트

    # ⑥ 아래 3개는 반드시 만들기 (Device와의 약속)
    def off(self):
        self.check_open()
        self.장치.off()
        self.상태 = None

    def status(self):
        return {"device": "새장치", "상태": self.상태}

    def release(self):
        self.장치.close()
```

### 꼭 지킬 것

1. **`Device`를 물려받고**, `__init__` 맨 처음에 `super().__init__()`을 부릅니다.
2. **`off()`, `status()`, `release()` 세 개는 반드시 만듭니다.**
   안 만들면 `close()`를 부를 때 `NotImplementedError`가 납니다.
3. **핀 번호는 클래스 안에 직접 쓰지 않고** 생성자로 넘겨받습니다. (값은 `devices_config.py`에)
4. **`pin_factory=None` 매개변수를 받아서** gpiozero에 넘겨줍니다. (자동 테스트용)
5. 장치를 움직이는 메서드는 **맨 앞에서 `self.check_open()`**을 부릅니다.
6. 허용하지 않은 값이 들어오면 **`ValueError`**를 냅니다.

> 💡 `close()`는 만들 필요가 없습니다. 부모 클래스 `Device`에 이미 있어서
> 자동으로 `off()` → `release()` 순서로 실행됩니다.

---

## 3. 예시: 릴레이 추가하기

위험 상태일 때 릴레이로 팬이나 경광등을 켜는 경우입니다.
gpiozero에서는 단순히 켜고 끄는 장치에 `OutputDevice`를 씁니다.

### ① `devices/relay.py` (새 파일)

```python
# 릴레이 (팬, 경광등 등을 켜고 끄기)
#
# ============================================================
# [참고] gpiozero OutputDevice 사용법 정리
# 공식 문서: https://gpiozero.readthedocs.io/en/stable/api_output.html
# ============================================================
#   OutputDevice(24, active_high=True, initial_value=False, pin_factory=None)
#   relay.on()      켜기
#   relay.off()     끄기
#   relay.close()   핀 반납
# ============================================================

from gpiozero import OutputDevice

from devices.base import Device


class Relay(Device):
    """릴레이. 켜기/끄기만 합니다."""

    def __init__(self, pin, pin_factory=None):
        super().__init__()
        self.relay = OutputDevice(pin, pin_factory=pin_factory)
        self.is_on = False

    def on(self):
        """릴레이를 켭니다."""
        self.check_open()
        self.relay.on()
        self.is_on = True

    def off(self):
        """릴레이를 끕니다."""
        self.check_open()
        self.relay.off()
        self.is_on = False

    def status(self):
        return {"device": "relay", "on": self.is_on}

    def release(self):
        self.relay.close()
```

> ⚠️ 릴레이 모듈 중에는 **LOW일 때 켜지는 것**이 많습니다.
> 켜라고 했는데 꺼지면 `OutputDevice(pin, active_high=False, ...)`로 바꾸세요.

### ② `devices_config.py`에 추가

```python
# 릴레이 핀 (BCM 번호)
RELAY_PIN = 24
```

### ③ `devices/__init__.py`에 추가

```python
from devices.relay import Relay
```

### ④ `device_check.py`에서 확인

```python
from devices import Buzzer, Relay, TrafficLight

relay = Relay(devices_config.RELAY_PIN)

try:
    ...
    print("릴레이 켜기")
    relay.on()
    print("  ", relay.status())
    sleep(3)

    print("릴레이 끄기")
    relay.off()
    ...

finally:
    light.close()
    buzzer.close()
    relay.close()     # 새 장치도 반드시 close()
```

### ⑤ `tests/test_devices.py`에 테스트 추가 (선택)

```python
from devices import Relay

RELAY = 24


def test_릴레이_켜고_끄기():
    factory = MockFactory()
    relay = Relay(RELAY, pin_factory=factory)

    relay.on()
    assert is_on(factory, RELAY)
    assert relay.status()["on"] is True

    relay.off()
    assert not is_on(factory, RELAY)
    assert relay.status()["on"] is False

    relay.close()
```

---

## 4. 어떤 gpiozero 클래스를 쓸지 고르는 법

| 추가할 하드웨어 | gpiozero 클래스 | 종류 |
|---|---|---|
| LED 하나 | `LED` (밝기 조절은 `PWMLED`) | 출력 |
| 여러 LED 묶음 | `LEDBoard` | 출력 |
| 릴레이, 단순 켜고 끄는 장치 | `OutputDevice` | 출력 |
| DC 모터 | `Motor` | 출력 |
| 서보 모터 | `Servo`, `AngularServo` | 출력 |
| 수동 부저 (음 높이 조절) | `TonalBuzzer` | 출력 |
| 버튼 | `Button` | 입력 |
| 동작 감지 센서 (PIR) | `MotionSensor` | 입력 |
| 초음파 거리 센서 | `DistanceSensor` | 입력 |
| 빛 감지 센서 | `LightSensor` | 입력 |

**추천 작업 순서**

1. [gpiozero 공식 문서](https://gpiozero.readthedocs.io/)에서 해당 클래스를 찾습니다.
2. 새 파일 윗부분에 사용법을 주석으로 정리합니다. (위 릴레이 예시처럼)
3. 기본 틀에 맞춰 클래스를 만듭니다.
4. `device_check.py`로 실제 동작을 확인합니다.
5. `python3 -m pytest`로 기존 기능이 망가지지 않았는지 확인합니다.

---

## 5. 입력 장치(버튼, 센서)는 조금 다릅니다

지금 구조는 **출력 장치**에 맞춰져 있습니다.
버튼이나 센서 같은 **입력 장치**는 "끄기"가 자연스럽지 않고,
대신 **"값 읽기"**나 **"눌렸을 때 알려 주기"** 기능이 중심입니다.

입력 장치를 추가하게 되면 구조를 따로 정해야 합니다.

---

## 6. 체크리스트

새 장치를 추가한 뒤 아래를 확인하세요.

- [ ] `devices/새장치.py`에서 `Device`를 물려받았나요?
- [ ] `__init__` 맨 처음에 `super().__init__()`을 불렀나요?
- [ ] `off()`, `status()`, `release()`를 모두 만들었나요?
- [ ] `pin_factory=None`을 받아서 gpiozero에 넘겼나요?
- [ ] 핀 번호를 `devices_config.py`에 넣었나요? (다른 장치와 겹치지 않나요?)
- [ ] `devices/__init__.py`에 `from devices.새장치 import 새장치`를 추가했나요?
- [ ] `device_check.py`의 `finally`에 `새장치.close()`를 추가했나요?
- [ ] `python3 -m pytest`가 모두 통과하나요?
