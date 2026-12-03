# 가스 값(0~255)으로 상태(정상 / 위험)를 판정 (A 파이의 controller.py가 사용)
# 센서 파이(B)는 값만 보내고, 위험한지는 여기서 판단합니다.

# ============================================================
# [참고] 이 파일의 동작 방식
# ============================================================
#
# 상태 이름 (문자열 4가지)
#   "warming_up"  예열 중이라 아직 판정하지 않음 (정상이 아님!)
#   "normal"      정상
#   "danger"      위험
#   "error"       값을 못 읽은 상태가 연속으로 이어짐
#
# 사용 방법
#   judge = GasJudge(thresholds=기준값표)
#   state = judge.update(값)   값 하나를 넣고 상태를 돌려받음 (값을 못 읽었으면 None을 넣음)
#   judge.reset()              처음부터 다시 시작 (예열도 다시 시작)
#
# 판정 규칙 (기준선 근처에서 상태가 깜빡이지 않게 올라갈 때와 내려올 때 기준이 다름)
#   최근 값들의 평균 >= danger_on                -> 위험
#   이전이 위험이고 평균 > danger_off            -> 위험 유지
#   그 외                                        -> 정상
#
# 예열: 시작(또는 reset)한 뒤 warmup_seconds 동안은 판정하지 않고 "warming_up"으로 알림
#
# 값을 못 읽음 (None)
#   - 1~2번: 이전 상태를 그대로 유지
#   - 연속 max_failures번: "error"
#   - 못 읽은 것을 "정상"으로 착각하지 않는 것이 중요함
# ============================================================

import time

# 기준값표에 꼭 있어야 하는 이름
THRESHOLD_KEYS = ("danger_on", "danger_off")


class GasJudge:
    """가스 값으로 상태를 정하는 클래스. update()를 부를 때마다 상태를 새로 정합니다."""

    def __init__(
        self,
        thresholds,             # 기준값 딕셔너리
        average_count=3,        # 평균을 낼 값의 개수
        warmup_seconds=120,     # 예열 시간(초)
        max_failures=3,         # 몇 번 연속 못 읽으면 error로 볼지
        clock=None,             # 현재 시간을 주는 함수
    ):
        # 기준값표 검사: 빠진 이름이 있으면 오류
        for key in THRESHOLD_KEYS:
            if key not in thresholds:
                raise ValueError("기준값이 빠져 있습니다: " + key)

        # 기준값 순서 검사: 풀리는 기준은 들어가는 기준보다 낮아야 함
        if thresholds["danger_off"] >= thresholds["danger_on"]:
            raise ValueError("danger_off는 danger_on보다 작아야 합니다.")

        if average_count < 1:
            raise ValueError("average_count는 1 이상이어야 합니다.")
        if max_failures < 1:
            raise ValueError("max_failures는 1 이상이어야 합니다.")

        self.thresholds = thresholds
        self.average_count = average_count
        self.warmup_seconds = warmup_seconds
        self.max_failures = max_failures

        # clock: 지금 시간을 알려 주는 함수 (평소에는 실제 시간, 테스트에서는 가짜 시계)
        if clock is None:
            clock = time.monotonic
        self.clock = clock

        self.reset()

    def reset(self):
        """처음 상태로 되돌립니다. 예열도 지금부터 다시 시작합니다."""
        self.start_time = self.clock()
        self.values = []            # 최근에 받은 값들 (평균 낼 때 사용)
        self.average = None         # 최근 평균 (아직 못 받았으면 None)
        self.failures = 0           # 연속으로 못 읽은 횟수
        self.level = "normal"       # 정상/위험 중 마지막 판정 (내려올 때 기준 확인용)
        self.state = "warming_up"   # 지금 알려 줄 상태

    def update(self, value):
        """값 하나를 받아 상태를 정해서 돌려줍니다. 값을 못 읽었으면 None을 넣으세요."""
        if value is None:
            # 센서 선이 빠졌거나 연결이 불안정할 때
            self.failures += 1
            if self.failures >= self.max_failures:
                self.state = "error"
                self.average = None
            # 아직 횟수가 모자라면 이전 상태를 그대로 둠
            return self.state

        # 값을 받음
        self.failures = 0

        # 오류 상태였다가 돌아왔다면, 오래된 값이 섞이지 않게 비움
        if self.state == "error":
            self.values = []

        # 최근 값 목록에 넣고, 정해진 개수보다 많으면 가장 오래된 것을 버림
        self.values.append(value)
        if len(self.values) > self.average_count:
            self.values.pop(0)

        # 평균 계산
        self.average = sum(self.values) / len(self.values)
        self.level = self.judge(self.average)

        # 예열 시간 동안은 상태를 알리지 않음 (평균과 판정은 계속 쌓아 둠)
        if self.warmup_remaining() > 0:
            self.state = "warming_up"
        else:
            self.state = self.level

        return self.state

    def judge(self, average):
        """평균값으로 정상/위험을 정합니다. 이전 판정(self.level)도 함께 봅니다."""
        t = self.thresholds

        # 평균이 danger_on 이상 -> danger
        if average >= t["danger_on"]:
            return "danger"
        # 이전이 danger이고 평균이 danger_off 보다 큼 -> danger 유지
        if self.level == "danger" and average > t["danger_off"]:
            return "danger"
        # 그 외 -> normal
        return "normal"

    def warmup_remaining(self):
        """예열이 끝나기까지 남은 시간(초). 끝났으면 0."""
        remaining = self.warmup_seconds - (self.clock() - self.start_time)
        if remaining < 0:
            return 0
        return remaining

    def status(self):
        """상태와 최근 평균을 알려 줍니다.
        예: {"device": "gas_judge", "state": "danger", "value": 120.3}"""
        if self.average is None:
            value = None
        else:
            value = round(self.average, 1)
        return {"device": "gas_judge", "state": self.state, "value": value}
