# 자동 테스트: 실제 하드웨어 없이 '가짜 핀(MockFactory)'으로 확인합니다.
# 실행 (project 폴더에서): python3 -m pytest
#
# pytest는 이름이 test_로 시작하는 함수를 자동으로 찾아 실행합니다.
# assert 뒤의 조건이 거짓이면 그 테스트는 실패로 표시됩니다.

import time

import pytest
from gpiozero.pins.mock import MockFactory

from devices import Buzzer, Fan, TrafficLight, WaterPump

RED, YELLOW, GREEN, BUZZER, PUMP, FAN = 17, 27, 22, 23, 18, 24


def is_on(factory, pin):
    # 가짜 핀이 켜져 있으면 True
    return bool(factory.pin(pin).state)


# ---------------- 신호등 테스트 ----------------

def test_신호등_처음에는_모두_꺼짐():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    assert not is_on(factory, RED)
    assert not is_on(factory, YELLOW)
    assert not is_on(factory, GREEN)
    assert light.status()["color"] is None

    light.close()


def test_신호등_빨강만_켜짐():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    light.on("red")
    assert is_on(factory, RED)
    assert not is_on(factory, YELLOW)
    assert not is_on(factory, GREEN)
    assert light.status()["color"] == "red"

    light.close()


def test_신호등_색을_바꾸면_이전_색은_꺼짐():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    light.on("red")
    light.on("yellow")
    assert not is_on(factory, RED)
    assert is_on(factory, YELLOW)

    light.on("green")
    assert not is_on(factory, YELLOW)
    assert is_on(factory, GREEN)

    light.close()


def test_신호등_끄기():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    light.on("green")
    light.off()
    assert not is_on(factory, GREEN)
    assert light.status()["color"] is None

    light.close()


def test_신호등_없는_색은_오류():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    # pytest.raises: 이 안에서 ValueError가 나야 테스트 통과
    with pytest.raises(ValueError):
        light.on("blue")

    light.close()


def test_신호등_반납_후에는_사용_불가():
    factory = MockFactory()
    light = TrafficLight(RED, YELLOW, GREEN, pin_factory=factory)

    light.close()
    with pytest.raises(RuntimeError):
        light.on("red")

    light.close()  # 두 번 불러도 오류가 나지 않아야 함


# ---------------- 부저 테스트 ----------------

def test_부저_처음에는_꺼짐():
    factory = MockFactory()
    buzzer = Buzzer(BUZZER, pin_factory=factory)

    assert not is_on(factory, BUZZER)
    assert buzzer.status()["speed"] is None

    buzzer.close()


def test_부저_울리면_핀이_켜졌다_꺼졌다_함():
    factory = MockFactory()
    # 테스트가 빨리 끝나도록 아주 짧은 속도표 사용
    buzzer = Buzzer(BUZZER, speeds={"slow": (0.05, 0.05), "fast": (0.02, 0.02)},
                    pin_factory=factory)

    buzzer.beep("fast")

    # 0.5초 동안 핀 상태를 여러 번 확인해서, 켜짐과 꺼짐을 둘 다 봤는지 검사
    seen = set()
    end = time.time() + 0.5
    while time.time() < end and len(seen) < 2:
        seen.add(is_on(factory, BUZZER))
        time.sleep(0.005)
    assert seen == {True, False}
    assert buzzer.status()["speed"] == "fast"

    buzzer.close()


def test_부저_끄기():
    factory = MockFactory()
    buzzer = Buzzer(BUZZER, pin_factory=factory)

    buzzer.beep("slow")
    buzzer.off()
    time.sleep(0.05)
    assert not is_on(factory, BUZZER)
    assert buzzer.status()["speed"] is None

    buzzer.close()


def test_부저_속도_바꾸기():
    factory = MockFactory()
    buzzer = Buzzer(BUZZER, pin_factory=factory)

    buzzer.beep("slow")
    buzzer.beep("fast")
    assert buzzer.status()["speed"] == "fast"

    buzzer.close()


def test_부저_없는_속도는_오류():
    factory = MockFactory()
    buzzer = Buzzer(BUZZER, pin_factory=factory)

    with pytest.raises(ValueError):
        buzzer.beep("very_fast")

    buzzer.close()


# ---------------- 워터펌프 테스트 ----------------

def test_펌프_처음에는_꺼짐():
    factory = MockFactory()
    pump = WaterPump(PUMP, pin_factory=factory)

    assert not is_on(factory, PUMP)
    assert pump.status()["on"] is False

    pump.close()


def test_펌프_켜고_끄기():
    factory = MockFactory()
    pump = WaterPump(PUMP, pin_factory=factory)

    pump.on()
    assert is_on(factory, PUMP)
    assert pump.status()["on"] is True

    pump.off()
    assert not is_on(factory, PUMP)
    assert pump.status()["on"] is False

    pump.close()


def test_펌프_두_번_켜도_계속_켜져_있음():
    factory = MockFactory()
    pump = WaterPump(PUMP, pin_factory=factory)

    pump.on()
    pump.on()
    assert is_on(factory, PUMP)
    assert pump.status()["on"] is True

    pump.close()


def test_펌프_LOW일_때_켜지는_릴레이():
    factory = MockFactory()
    # active_high=False: 켜라는 명령에 핀이 LOW(꺼진 값)가 됨
    pump = WaterPump(PUMP, active_high=False, pin_factory=factory)

    # 처음(꺼진 상태)에는 핀이 HIGH
    assert is_on(factory, PUMP)

    pump.on()
    assert not is_on(factory, PUMP)
    assert pump.status()["on"] is True

    pump.off()
    assert is_on(factory, PUMP)
    assert pump.status()["on"] is False

    pump.close()


def test_펌프_반납하면_꺼지고_사용_불가():
    factory = MockFactory()
    pump = WaterPump(PUMP, pin_factory=factory)

    pump.on()
    pump.close()
    assert not is_on(factory, PUMP)

    with pytest.raises(RuntimeError):
        pump.on()

    pump.close()  # 두 번 불러도 오류가 나지 않아야 함


# ---------------- 환풍기 테스트 ----------------

def test_환풍기_처음에는_꺼짐():
    factory = MockFactory()
    fan = Fan(FAN, pin_factory=factory)

    assert not is_on(factory, FAN)
    assert fan.status() == {"device": "fan", "on": False}

    fan.close()


def test_환풍기_켜고_끄기():
    factory = MockFactory()
    fan = Fan(FAN, pin_factory=factory)

    fan.on()
    assert is_on(factory, FAN)
    assert fan.status()["on"] is True

    fan.off()
    assert not is_on(factory, FAN)
    assert fan.status()["on"] is False

    fan.close()


def test_환풍기_두_번_켜도_계속_켜져_있음():
    factory = MockFactory()
    fan = Fan(FAN, pin_factory=factory)

    fan.on()
    fan.on()
    assert is_on(factory, FAN)
    assert fan.status()["on"] is True

    fan.close()


def test_환풍기_반납하면_꺼지고_사용_불가():
    factory = MockFactory()
    fan = Fan(FAN, pin_factory=factory)

    fan.on()
    fan.close()
    assert not is_on(factory, FAN)

    with pytest.raises(RuntimeError):
        fan.on()

    fan.close()  # 두 번 불러도 오류가 나지 않아야 함
