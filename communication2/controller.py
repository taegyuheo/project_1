# 분석 결과를 받아서 처리하는 클래스
# MQTT도, JSON 해석도 이 파일은 모릅니다. (받는 일은 main2.py, 분석은 analyzer.py가 합니다.)
# main2.py가 넘겨준 분석 결과를 받아 두고, 화면에 보여 줍니다.
# (장치를 동작시키는 규칙은 아직 없습니다.)
#
# 사용 방법
#   controller = Controller()
#   controller.update(result)     analyzer.analyze()가 돌려준 결과를 넘김
#   controller.show()             받아 둔 결과를 화면에 보여 줌
#
# 보여 주는 모양
#   [분석] 2026-12-02 14:30:05  평균 41.7도  최고 132.4도  작업자 2명  불 1건
#     ROI roi_1: 132.4도  좌표 [412.5, 288.0]
#     경고: avg_temp가 없거나 숫자가 아닙니다


class Controller:
    """분석 결과를 받아서 처리하는 클래스. 통신 방식은 모릅니다."""

    def __init__(self):
        self.result = None   # 마지막으로 받은 분석 결과 (아직 못 받았으면 None)

    def update(self, result):
        """분석 결과(analyzer.analyze()가 돌려준 딕셔너리)를 받아 둔다."""
        self.result = result

    def show(self):
        """받아 둔 분석 결과를 화면에 보여 준다."""
        result = self.result
        if result is None:
            print("[분석] 아직 받은 결과가 없습니다.")
            return

        if not result["ok"]:
            print("[분석] 해석 실패: " + str(result["error"]))
            return

        print("[분석] {}  평균 {}  최고 {}  작업자 {}명  불 {}건".format(
            result["time"],
            self.temp_text(result["avg_temp"]),
            self.temp_text(result["max_temp"]),
            result["worker_count"],
            result["fire_count"],
        ))
        for candidate in result["candidates"]:
            print("  ROI {}: {}  좌표 {}".format(
                candidate["roi_id"], self.temp_text(candidate["max_temp"]), candidate["bbox"]))
        for warning in result["warnings"]:
            print("  경고: " + warning)

    def temp_text(self, temp):
        """온도를 화면에 보여 줄 글자로 바꾼다. 값이 없으면 "-"."""
        if temp is None:
            return "-"
        return str(temp) + "도"
