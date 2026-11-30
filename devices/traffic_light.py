# 빨강, 노랑, 초록 LED 3개로 된 신호등

# ============================================================
# [참고] gpiozero TrafficLights 사용법 정리
# 공식 문서: https://gpiozero.readthedocs.io/en/stable/api_boards.html
# ============================================================
#
# 만드는 방법
#   TrafficLights(red=17, amber=27, green=22, pin_factory=None)
#   - red, green: 필수
#   - amber: 노랑 LED 핀. yellow라고 써도 되지만 amber와 같이 쓸 수는 없음
#   - pwm=True로 만들면 밝기 조절, pulse() 사용 가능 (기본값 False)
#   - active_high 옵션은 없음 (핀이 HIGH일 때 켜지는 배선만 지원)
#
# 이 파일에서 쓰는 것
#   lights.off()          모든 LED 끄기 (깜빡이는 중이면 멈춤)
#   lights.red            빨강 LED 객체 → lights.red.on() / lights.red.off()
#   lights.amber          노랑 LED 객체 (amber로 만들었을 때만 이 이름이 생김)
#   lights.green          초록 LED 객체
#   lights.close()        핀 반납
#
# 이 파일에서 안 쓰지만 있는 것
#   lights.on()           모든 LED 켜기
#   lights.toggle()       켜짐/꺼짐 뒤집기
#   lights.blink(on_time=1, off_time=1, n=None, background=True)
#                         켜짐/꺼짐 반복 (n=None이면 계속, 시간 단위는 초)
#   lights.pulse()        서서히 밝아졌다 어두워지기 (pwm=True일 때만)
#
# 각 색 LED 객체(lights.red 등)도 on(), off(), toggle(), blink(), is_lit 을 가짐
# ============================================================

from gpiozero import TrafficLights

from devices.base import Device

# 사용할 수 있는 색상 목록. 이 세 가지 외의 값은 받지 않습니다.
COLORS = ["red", "yellow", "green"]


class TrafficLight(Device):
    """신호등 LED. 한 번에 하나의 색만 켜집니다."""

    def __init__(self, red_pin, yellow_pin, green_pin, pin_factory=None):
        # 부모 클래스(Device)의 준비 작업을 먼저 실행 (self.closed = False)
        super().__init__()

        # gpiozero의 TrafficLights를 안에 넣어 두고 사용합니다.
        # (gpiozero는 노랑을 amber라는 이름으로 부릅니다.)
        # pin_factory는 테스트할 때만 쓰고, 평소에는 None(생략)입니다.
        self.lights = TrafficLights(
            red=red_pin,
            amber=yellow_pin,
            green=green_pin,
            pin_factory=pin_factory,
        )

        # 지금 켜져 있는 색. 처음에는 아무것도 안 켜져 있으니 None
        self.color = None

    def on(self, color):
        """지정한 색의 LED만 켜고 나머지는 끕니다. 예: light.on("red")"""
        self.check_open()

        # 허용하지 않은 색이면 오류
        if color not in COLORS:
            raise ValueError("허용되지 않은 색상입니다: " + str(color))

        # 같은 색이 이미 켜져 있으면 아무것도 하지 않음
        if color == self.color:
            return

        # 먼저 전부 끄고, 원하는 색 하나만 켜기
        self.lights.off()
        if color == "red":
            self.lights.red.on()
        elif color == "yellow":
            self.lights.amber.on()
        elif color == "green":
            self.lights.green.on()

        self.color = color

    def off(self):
        """모든 LED를 끕니다."""
        self.check_open()
        self.lights.off()
        self.color = None

    def status(self):
        """현재 켜진 색을 알려 줍니다. 예: {"device": "traffic_light", "color": "red"}"""
        return {"device": "traffic_light", "color": self.color}

    def release(self):
        """gpiozero 핀을 반납합니다. (close()가 대신 불러 줍니다)"""
        self.lights.close()
