# 카메라 상태와 가스 센서 상태를 받아, 규칙에 따라 장치 4개(LED, 부저, 환풍기, 워터펌프)를 제어합니다.
# 규칙은 communication_config.py에 있고, 이 파일은 그 규칙을 적용만 합니다.
#
# 사용 방법
#   controller = Controller(light, buzzer, fan, pump)
#   result = controller.update(camera_state, camera_age, gas_value, gas_age, gas_count)   0.5초마다 같은 식으로 부르면 됨
#   controller.close()
#
# 규칙 요약 (자세한 설명은 communication_config.py)
#   - 최종 단계 = 카메라 단계와 가스 단계 중 더 높은 것
#   - LED, 부저: 최종 단계를 따름
#   - 환풍기: 가스 단계가 위험이면 켬
#   - 워터펌프: 카메라가 '위험'을 PUMP_DANGER_SECONDS 이상 계속 보내면 켬
#   - 카메라 메시지가 CAMERA_TIMEOUT_SECONDS 이상 없으면 카메라 단계를 '위험'으로 봄 (펌프는 켜지 않음)
#   - 가스 메시지가 GAS_TIMEOUT_SECONDS 이상 없으면 가스 단계를 '위험'으로 봄
#   - 가스는 센서가 보낸 값(gas_value)을 gas_judge.py로 판단함 (평균, 예열, 오류 처리 포함)

import time

import communication_config as cfg
from gas_judge import GasJudge

# 단계의 높낮이. 숫자가 클수록 위험합니다.
LEVEL_ORDER = {"normal": 0, "danger": 1}


def higher(a, b):
    """두 단계 중 더 위험한 것을 돌려준다."""
    return a if LEVEL_ORDER[a] >= LEVEL_ORDER[b] else b


class Controller:
    """규칙에 따라 장치를 제어하는 클래스. 장치는 밖에서 만들어서 넘겨받습니다."""

    def __init__(self, light, buzzer, fan, pump, clock=None, gas_judge=None):
        self.light = light
        self.buzzer = buzzer
        self.fan = fan
        self.pump = pump

        # clock: 현재 시간을 주는 함수 (평소에는 실제 시간, 테스트에서는 가짜 시계)
        self.clock = time.monotonic if clock is None else clock

        # 카메라가 '위험'을 보내기 시작한 시각 (위험이 아니면 None)
        self.pump_since = None

        # 가스 값으로 상태를 정하는 객체. 따로 넘기지 않으면 설정(communication_config.py)대로 만듦
        if gas_judge is None:
            gas_judge = GasJudge(
                cfg.GAS_THRESHOLDS,
                average_count=cfg.GAS_AVERAGE_COUNT,
                warmup_seconds=cfg.GAS_WARMUP_SECONDS,
                max_failures=cfg.GAS_MAX_READ_FAILURES,
                clock=self.clock,
            )
        self.gas_judge = gas_judge
        self.gas_detail = "warming_up"   # gas_judge가 알려 준 가스 상태 (화면 표시용)
        self.last_gas_count = None        # 지난번에 본 가스 메시지 수 (새 메시지가 왔는지 알아내려고)

    def camera_level(self, camera_state, camera_age):
        """카메라 단계와, 그 값을 믿을 수 있는지(fresh)를 돌려준다.

        - 메시지가 제때 왔으면: (받은 상태, True)
        - 메시지가 너무 오래 안 오면: ("danger", False)  연결이 끊긴 경우
        - 아직 한 번도 못 받았어도 시간 안이면: ("normal", False)  시작 직후 잠깐
        """
        if camera_age > cfg.CAMERA_TIMEOUT_SECONDS:
            return "danger", False
        if camera_state is None:
            return "normal", False
        return camera_state, True

    def gas_level(self, gas_value, gas_age, gas_count):
        """가스 단계를 돌려준다.

        - 메시지가 너무 오래 안 오면: "danger"  (센서 프로그램이 꺼졌거나 연결이 끊긴 경우)
          이때 판정을 처음으로 되돌려서, 메시지가 다시 오면 예열부터 다시 합니다.
        - 아직 한 번도 못 받았어도(gas_count가 0) 시간 안이면: "normal"  시작 직후 잠깐
        - 그 외: 새로 받은 값을 gas_judge에 넣어 상태를 정하고, 표(GAS_TO_LEVEL)로 단계를 바꿈.
          표에 없는 상태는 안전하게 "danger"
        """
        if gas_age > cfg.GAS_TIMEOUT_SECONDS:
            self.gas_judge.reset()
            self.last_gas_count = None
            self.gas_detail = "danger"
            return "danger"

        if gas_count == 0:
            return "normal"

        # 받은 메시지 수가 바뀌었으면 새 메시지가 온 것
        # (같은 값을 두 번 넣어서 평균이나 읽기 실패 횟수가 틀어지지 않게 함)
        if gas_count != self.last_gas_count:
            self.last_gas_count = gas_count
            self.gas_detail = self.gas_judge.update(gas_value)

        return cfg.GAS_TO_LEVEL.get(self.gas_detail, "danger")

    def update(self, camera_state, camera_age, gas_value, gas_age, gas_count):
        """상태를 받아 장치를 제어하고, 지금 상태를 딕셔너리로 돌려준다.

        camera_state: "normal"/"danger" 또는 None(아직 못 받음)
        camera_age:   카메라 메시지를 마지막으로 받은 뒤 지난 초
        gas_value:    가스 센서가 보낸 값 (0~255). 못 읽었다는 메시지면 None
        gas_age:      가스 메시지를 마지막으로 받은 뒤 지난 초
        gas_count:    지금까지 받은 가스 메시지 수 (0이면 아직 한 번도 못 받음)
        """
        cam_level, cam_fresh = self.camera_level(camera_state, camera_age)

        gas_level = self.gas_level(gas_value, gas_age, gas_count)

        level = higher(cam_level, gas_level)

        # LED, 부저: 최종 단계를 따름
        self.light.on(cfg.LEVEL_TO_COLOR[level])
        speed = cfg.LEVEL_TO_BUZZER[level]
        if speed is None:
            self.buzzer.off()
        else:
            self.buzzer.beep(speed)

        # 환풍기: 가스 단계만 봄
        if gas_level in cfg.FAN_ON_GAS_LEVELS:
            self.fan.on()
        else:
            self.fan.off()

        # 워터펌프: 카메라가 '위험'을 일정 시간 이어서 보낼 때만 켬
        pump_on = self.update_pump(cam_level == "danger" and cam_fresh)

        return {
            "level": level,
            "camera": cam_level,
            "gas": gas_level,
            "gas_detail": self.gas_detail,   # warming_up / normal / danger / error
            "fan": gas_level in cfg.FAN_ON_GAS_LEVELS,
            "pump": pump_on,
        }

    def update_pump(self, danger_now):
        """위험이 PUMP_DANGER_SECONDS 이상 이어졌으면 펌프를 켜고, 아니면 끈다. 켜졌는지 돌려준다."""
        if not danger_now:
            self.pump_since = None
            self.pump.off()
            return False

        now = self.clock()
        if self.pump_since is None:
            self.pump_since = now

        if now - self.pump_since >= cfg.PUMP_DANGER_SECONDS:
            self.pump.on()
            return True

        # 아직 위험이 충분히 오래 이어지지 않음
        self.pump.off()
        return False

    def close(self):
        """장치 4개를 모두 끄고 핀을 반납한다. 하나가 실패해도 나머지는 계속 반납한다."""
        for device in (self.pump, self.fan, self.buzzer, self.light):
            try:
                device.close()
            except Exception as e:
                print("장치를 닫는 중 오류: " + str(e))
