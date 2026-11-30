# 센서 자동 테스트: 실제 센서 없이 '가짜 버스', '가짜 센서값', '가짜 시계'로 확인합니다.
# 실행 (project 폴더에서): python3 -m pytest
#
# 이 테스트는 smbus나 gpiozero가 없어도 돌아갑니다. (센서 라즈베리파이에서도, PC에서도 실행 가능)
# 기준값은 sensor_config.py가 바뀌어도 테스트가 깨지지 않도록 이 파일 안에 따로 적어 둡니다.

import pytest

import sensor_config
from sensor import GasSensor, PCF8591, value_to_voltage

# 테스트에서 쓰는 기준값 (sensor_config.py의 값과 같지만 따로 적어 둠)
THRESHOLDS = {
    "caution_on": 60,
    "caution_off": 50,
    "danger_on": 130,
    "danger_off": 100,
}


# ---------------- 가짜 부품들 ----------------

class FakeBus:
    """가짜 I2C 버스. 첫 번째 read는 '직전 값'(0), 두 번째 read는 '현재 값'(87)을 돌려줌."""

    def __init__(self):
        self.calls = []        # 어떤 명령이 오갔는지 기록
        self.reads = 0
        self.closed_count = 0  # close가 몇 번 불렸는지

    def write_byte(self, address, value):
        self.calls.append(("write", address, value))
        self.reads = 0

    def read_byte(self, address):
        self.reads += 1
        self.calls.append(("read", address))
        if self.reads == 1:
            return 0
        return 87

    def close(self):
        self.closed_count += 1


class FakeAdc:
    """가짜 PCF8591. 넣어 둔 값을 read()할 때마다 하나씩 돌려줌. "E"를 넣으면 읽기 실패(OSError)."""

    def __init__(self):
        self.queue = []

    def put(self, *values):
        self.queue.extend(values)

    def read(self, channel):
        value = self.queue.pop(0)
        if value == "E":
            raise OSError("가짜 읽기 실패")
        return value


class FakeClock:
    """가짜 시계. now 값을 직접 바꿔서 시간이 흐른 것처럼 만듦."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make_sensor(warmup=0, average_count=3, max_failures=3):
    """테스트용 GasSensor를 만들어 (가짜센서, 가짜시계, 가스센서)로 돌려줌."""
    adc = FakeAdc()
    clock = FakeClock()
    gas = GasSensor(
        adc,
        0,
        THRESHOLDS,
        average_count=average_count,
        warmup_seconds=warmup,
        max_failures=max_failures,
        clock=clock,
    )
    return adc, clock, gas


def feed(adc, gas, *values):
    """값을 하나씩 넣으면서 update()를 부르고, 그때마다의 상태를 목록으로 돌려줌."""
    states = []
    for value in values:
        adc.put(value)
        states.append(gas.update())
    return states


# ---------------- PCF8591 테스트 ----------------

def test_PCF8591_두_번째_읽은_값을_사용():
    bus = FakeBus()
    adc = PCF8591(bus=bus)

    assert adc.read(0) == 87

    # 제어 바이트(0x40 + 채널)를 보내고, 두 번 읽는지 확인
    assert bus.calls == [("write", 0x48, 0x40), ("read", 0x48), ("read", 0x48)]

    adc.close()


def test_PCF8591_채널_번호가_제어_바이트에_반영됨():
    bus = FakeBus()
    adc = PCF8591(bus=bus)

    adc.read(3)
    assert bus.calls[0] == ("write", 0x48, 0x43)

    adc.close()


def test_PCF8591_없는_채널은_오류():
    adc = PCF8591(bus=FakeBus())

    for channel in (-1, 4, "0", None):
        with pytest.raises(ValueError):
            adc.read(channel)

    adc.close()


def test_PCF8591_반납_후에는_사용_불가():
    bus = FakeBus()
    adc = PCF8591(bus=bus)

    adc.close()
    with pytest.raises(RuntimeError):
        adc.read(0)

    adc.close()  # 두 번 불러도 오류가 나지 않아야 함
    assert bus.closed_count == 1  # 버스는 한 번만 닫혀야 함


def test_전압_변환():
    assert value_to_voltage(0, 3.3) == 0
    assert value_to_voltage(255, 3.3) == pytest.approx(3.3)
    assert value_to_voltage(128, 3.3) == pytest.approx(1.657, abs=0.01)


# ---------------- 가스 센서: 예열 ----------------

def test_가스센서_처음에는_예열_중():
    adc, clock, gas = make_sensor(warmup=60)

    assert gas.status() == {"device": "gas_sensor", "state": "warming_up", "value": None}
    assert gas.warmup_remaining() == 60


def test_가스센서_예열_중에는_값이_높아도_판정하지_않음():
    adc, clock, gas = make_sensor(warmup=60)

    assert feed(adc, gas, 200, 200, 200) == ["warming_up"] * 3

    clock.now = 59.9
    assert feed(adc, gas, 200) == ["warming_up"]


def test_가스센서_예열이_끝나면_바로_판정():
    adc, clock, gas = make_sensor(warmup=60)

    feed(adc, gas, 200, 200, 200)
    clock.now = 60
    assert feed(adc, gas, 200) == ["danger"]
    assert gas.warmup_remaining() == 0


# ---------------- 가스 센서: 상태 판정 ----------------

def test_가스센서_평소_값은_정상():
    adc, clock, gas = make_sensor()

    assert feed(adc, gas, 33, 32, 33, 33) == ["normal"] * 4
    assert gas.status()["state"] == "normal"


def test_가스센서_평균을_내서_판정():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 32, 33)
    assert gas.status()["value"] == pytest.approx(32.7, abs=0.1)

    # 값 하나만 튀어도 평균이 기준 아래면 정상 (33, 33, 90의 평균은 52)
    assert feed(adc, gas, 33, 33, 90)[-1] == "normal"


def test_가스센서_정상에서_주의_위험으로_올라감():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 33, 33)
    # 평균 (33+33+120)/3 = 62 -> 주의
    assert feed(adc, gas, 33, 33, 120)[-1] == "caution"
    # 평균 (120+200+200)/3 = 173 -> 위험
    assert feed(adc, gas, 200, 200)[-1] == "danger"


def test_가스센서_위험은_기다리지_않고_바로_올라감():
    adc, clock, gas = make_sensor(average_count=1)

    assert feed(adc, gas, 33, 180) == ["normal", "danger"]


def test_가스센서_위험은_100_이하가_되어야_풀림():
    adc, clock, gas = make_sensor(average_count=1)

    assert feed(adc, gas, 180)[-1] == "danger"
    # 100을 넘으면 위험 유지
    assert feed(adc, gas, 101)[-1] == "danger"
    # 정확히 100이면 풀려서 주의
    assert feed(adc, gas, 100)[-1] == "caution"


def test_가스센서_주의는_50_이하가_되어야_풀림():
    adc, clock, gas = make_sensor(average_count=1)

    assert feed(adc, gas, 70)[-1] == "caution"
    # 50을 넘으면 주의 유지
    assert feed(adc, gas, 55, 51)[-1] == "caution"
    # 정확히 50이면 풀려서 정상
    assert feed(adc, gas, 50)[-1] == "normal"


def test_가스센서_위험에서_정상까지_한_단계씩_풀림():
    adc, clock, gas = make_sensor(average_count=1)

    # 손소독제를 치웠을 때처럼 180에서 70까지 빠르게, 그 뒤 천천히 내려오는 값
    states = feed(adc, gas, 180, 120, 95, 70, 60, 51, 50, 40)
    assert states == [
        "danger", "danger", "caution", "caution", "caution", "caution", "normal", "normal",
    ]


def test_가스센서_기준선_근처에서_상태가_깜빡이지_않음():
    adc, clock, gas = make_sensor(average_count=1)

    # 주의로 들어간 뒤 55~62 사이를 오가도 계속 주의
    assert feed(adc, gas, 61) == ["caution"]
    assert feed(adc, gas, 58, 62, 55, 59, 52) == ["caution"] * 5

    # 정상으로 돌아온 뒤에는 59까지는 정상 유지
    assert feed(adc, gas, 50) == ["normal"]
    assert feed(adc, gas, 59, 55) == ["normal"] * 2


# ---------------- 가스 센서: 읽기 실패 ----------------

def test_가스센서_읽기_실패_1_2번은_이전_상태_유지():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 33, 33)
    assert feed(adc, gas, "E") == ["normal"]
    assert feed(adc, gas, "E") == ["normal"]


def test_가스센서_읽기_실패가_연속_3번이면_오류():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 33, 33)
    assert feed(adc, gas, "E", "E", "E")[-1] == "error"
    assert gas.status() == {"device": "gas_sensor", "state": "error", "value": None}

    # 계속 실패하면 계속 오류
    assert feed(adc, gas, "E") == ["error"]


def test_가스센서_위험_중_읽기_실패는_정상으로_바뀌지_않음():
    adc, clock, gas = make_sensor(average_count=1)

    feed(adc, gas, 180)
    assert feed(adc, gas, "E", "E") == ["danger", "danger"]
    assert feed(adc, gas, "E") == ["error"]


def test_가스센서_성공하면_실패_횟수가_초기화됨():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 33, 33)
    # 실패 - 성공 - 실패 - 실패 - 성공: 연속 3번이 아니므로 오류가 아님
    states = feed(adc, gas, "E", 33, "E", "E", 33)
    assert "error" not in states


def test_가스센서_오류에서_돌아오면_평균을_새로_쌓음():
    adc, clock, gas = make_sensor()

    feed(adc, gas, 33, 33, 33)
    feed(adc, gas, "E", "E", "E")

    # 예전 값(33)이 섞이지 않고 새 값 90 하나로 평균이 계산됨
    assert feed(adc, gas, 90) == ["caution"]
    assert gas.status()["value"] == 90.0


def test_가스센서_예열_중에도_읽기_실패가_3번이면_오류():
    adc, clock, gas = make_sensor(warmup=60)

    assert feed(adc, gas, "E", "E") == ["warming_up", "warming_up"]
    assert feed(adc, gas, "E") == ["error"]


# ---------------- 가스 센서: 설정 검사 ----------------

def test_가스센서_기준값_순서가_이상하면_오류():
    bad_settings = [
        {"caution_off": 60},   # 풀리는 기준이 들어가는 기준과 같음
        {"danger_off": 130},
        {"caution_on": 130},   # 주의 기준이 위험 기준과 같음
    ]

    for change in bad_settings:
        thresholds = dict(THRESHOLDS)
        thresholds.update(change)
        with pytest.raises(ValueError):
            GasSensor(FakeAdc(), 0, thresholds)


def test_가스센서_빠진_기준값은_오류():
    thresholds = dict(THRESHOLDS)
    del thresholds["danger_on"]

    with pytest.raises(ValueError):
        GasSensor(FakeAdc(), 0, thresholds)


def test_가스센서_평균_개수와_실패_허용_횟수는_1_이상():
    with pytest.raises(ValueError):
        GasSensor(FakeAdc(), 0, THRESHOLDS, average_count=0)

    with pytest.raises(ValueError):
        GasSensor(FakeAdc(), 0, THRESHOLDS, max_failures=0)


def test_설정파일의_값으로_가스센서를_만들_수_있음():
    # sensor_config.py의 기준값이 순서가 맞는지(오류 없이 만들어지는지) 확인
    gas = GasSensor(
        FakeAdc(),
        sensor_config.GAS_CHANNEL,
        sensor_config.GAS_THRESHOLDS,
        average_count=sensor_config.AVERAGE_COUNT,
        warmup_seconds=sensor_config.WARMUP_SECONDS,
        max_failures=sensor_config.MAX_READ_FAILURES,
    )
    assert gas.status()["state"] == "warming_up"
