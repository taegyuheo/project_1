# 카메라 상태와 가스 센서 상태를 받아, 규칙에 따라 장치 4개(LED, 부저, 환풍기, 워터펌프)를 제어합니다.
# 규칙은 communication_config.py에 있고, 이 파일은 그 규칙을 적용만 합니다.
#
# 사용 방법
#   controller = Controller(light, buzzer, fan, pump)
#   result = controller.update(camera_state, camera_age, gas_state, gas_age)   0.5초마다 같은 식으로 부르면 됨
#   controller.close()
#
# 규칙 요약 (자세한 설명은 communication_config.py)
#   - 최종 단계 = 카메라 단계와 가스 단계 중 더 높은 것
#   - LED, 부저: 최종 단계를 따름
#   - 환풍기: 가스 단계가 위험이면 켬
#   - 워터펌프: 카메라가 '위험'을 PUMP_DANGER_SECONDS 이상 계속 보내면 켬
#   - 카메라 메시지가 CAMERA_TIMEOUT_SECONDS 이상 없으면 카메라 단계를 '위험'으로 봄 (펌프는 켜지 않음)
#   - 가스 메시지가 GAS_TIMEOUT_SECONDS 이상 없으면 가스 단계를 '위험'으로 봄

import time

import communication_config as cfg

# 단계의 높낮이. 숫자가 클수록 위험합니다.
LEVEL_ORDER = {"normal": 0, "danger": 1}


def higher(a, b):
    """두 단계 중 더 위험한 것을 돌려준다."""
    return a if LEVEL_ORDER[a] >= LEVEL_ORDER[b] else b


class Controller:
    """규칙에 따라 장치를 제어하는 클래스. 장치는 밖에서 만들어서 넘겨받습니다."""

    def __init__(self, light, buzzer, fan, pump, clock=None):
        self.light = light
        self.buzzer = buzzer
        self.fan = fan
        self.pump = pump

        # clock: 현재 시간을 주는 함수 (평소에는 실제 시간, 테스트에서는 가짜 시계)
        self.clock = time.monotonic if clock is None else clock

        # 카메라가 '위험'을 보내기 시작한 시각 (위험이 아니면 None)
        self.pump_since = None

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

    def gas_level(self, gas_state, gas_age):
        """가스 단계를 돌려준다.

        - 메시지가 너무 오래 안 오면: "danger"  (gas_sender가 꺼졌거나 연결이 끊긴 경우)
        - 아직 한 번도 못 받았어도 시간 안이면: "normal"  시작 직후 잠깐
        - 그 외: 받은 상태를 표(GAS_TO_LEVEL)로 바꿈. 표에 없는 상태는 안전하게 "danger"
        """
        if gas_age > cfg.GAS_TIMEOUT_SECONDS:
            return "danger"
        if gas_state is None:
            return "normal"
        return cfg.GAS_TO_LEVEL.get(gas_state, "danger")

    def update(self, camera_state, camera_age, gas_state, gas_age):
        """상태를 받아 장치를 제어하고, 지금 상태를 딕셔너리로 돌려준다.

        camera_state: "normal"/"danger" 또는 None(아직 못 받음)
        camera_age:   카메라 메시지를 마지막으로 받은 뒤 지난 초
        gas_state:    가스 센서 메시지의 상태 "normal"/"danger" 또는 None(아직 못 받음)
        gas_age:      가스 메시지를 마지막으로 받은 뒤 지난 초
        """
        cam_level, cam_fresh = self.camera_level(camera_state, camera_age)

        gas_level = self.gas_level(gas_state, gas_age)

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
