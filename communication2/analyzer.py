# MQTT로 받은 카메라 메시지를 분석하는 파일
# 받은 메시지(bytes)를 JSON으로 해석하고, 필요한 값을 꺼내서 정리해 돌려줍니다.
# (위험하다고 볼지 정하는 규칙은 아직 없습니다. 값을 정리하는 데까지만 합니다.)
#
# 메시지(JSON) 예:
#   {
#     "time": "2026-12-02 14:30:05",
#     "candidates": [{"roi_id": "roi_1", "bbox": [412.5, 288.0], "max_temp": 132.4}],
#     "avg_temp": 41.7,
#     "gas": 33,
#     "workers": [{"bbox": [305.2, 410.8], "conf": 0.91, "label": "worker"}],
#     "fires":   [{"bbox": [415.0, 290.3], "conf": 0.87, "label": "fire"}]
#   }
#
# 사용 방법
#   result = analyze(payload)         payload는 MqttClient.latest()가 준 메시지(bytes)
#   result["ok"]                      해석에 성공했으면 True
#   result["max_temp"]                ROI 후보들의 최고 온도 중 가장 높은 값 (없으면 None)
#   result["gas"]                     가스 센서 값 (숫자. 없거나 숫자가 아니면 None)
#   result["worker_count"]            작업자 수
#
# 메시지의 일부 항목이 없거나 형식이 틀려도 메시지 전체를 버리지 않습니다.
# 그 항목만 비워 두고(None 또는 빈 목록), 이유를 result["warnings"]에 적어 둡니다.
# JSON이 아니거나 딕셔너리가 아닐 때만 result["ok"]가 False입니다.
#
# 메시지 형식이 바뀌면 이 파일만 고치면 됩니다.

import json


def to_number(value):
    """숫자(정수, 소수)면 그대로, 아니면 None을 돌려준다. (True/False도 숫자로 보지 않음)"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def to_bbox(value):
    """좌표 목록(숫자들의 리스트)이면 리스트로, 아니면 None을 돌려준다.

    숫자가 몇 개인지는 검사하지 않습니다. (좌표 형식이 정해지면 여기서 검사하면 됩니다.)
    """
    if not isinstance(value, (list, tuple)) or len(value) == 0:
        return None
    for item in value:
        if to_number(item) is None:
            return None
    return list(value)


def parse_candidates(items, warnings):
    """ROI 후보 목록을 정리한다. 형식이 틀린 후보는 건너뛰고 warnings에 이유를 적는다."""
    candidates = []
    if not isinstance(items, list):
        warnings.append("candidates가 목록이 아닙니다")
        return candidates

    for index, item in enumerate(items):
        if not isinstance(item, dict):
            warnings.append("candidates[" + str(index) + "]가 객체가 아닙니다")
            continue
        candidates.append({
            "roi_id": item.get("roi_id"),
            "bbox": to_bbox(item.get("bbox")),
            "max_temp": to_number(item.get("max_temp")),
        })
    return candidates


def parse_detections(items, name, warnings):
    """작업자/불 목록(Detection 목록)을 정리한다. 형식이 틀린 항목은 건너뛰고 warnings에 이유를 적는다."""
    detections = []
    if not isinstance(items, list):
        warnings.append(name + "가 목록이 아닙니다")
        return detections

    for index, item in enumerate(items):
        if not isinstance(item, dict):
            warnings.append(name + "[" + str(index) + "]가 객체가 아닙니다")
            continue
        # 표에 "lable"이라고 적혀 있어서 label과 lable 둘 다 받아 줌
        label = item.get("label", item.get("lable"))
        detections.append({
            "bbox": to_bbox(item.get("bbox")),
            "conf": to_number(item.get("conf")),
            "label": label,
        })
    return detections


def empty_result(error):
    """해석하지 못했을 때 돌려줄 결과 (모든 값이 비어 있음)"""
    return {
        "ok": False,
        "error": error,
        "warnings": [],
        "time": None,
        "avg_temp": None,
        "gas": None,
        "candidates": [],
        "max_temp": None,
        "workers": [],
        "worker_count": 0,
        "fires": [],
        "fire_count": 0,
    }


def analyze(payload):
    """받은 메시지(bytes)를 분석해서 결과 딕셔너리로 돌려준다."""
    # 1. JSON으로 해석
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, AttributeError):
        return empty_result("JSON이 아닌 메시지: " + repr(payload)[:100])

    if not isinstance(data, dict):
        return empty_result("JSON 객체가 아닌 메시지: " + repr(payload)[:100])

    # 2. 항목별로 꺼내기. 문제가 있는 항목은 비워 두고 warnings에 이유를 적음
    warnings = []

    avg_temp = to_number(data.get("avg_temp"))
    if avg_temp is None:
        warnings.append("avg_temp가 없거나 숫자가 아닙니다")

    # 가스 센서 값 (카메라 값과 같은 메시지에 들어 있음. 판단은 하지 않고 값만 꺼냄)
    gas = to_number(data.get("gas"))
    if gas is None:
        warnings.append("gas가 없거나 숫자가 아닙니다")

    candidates = parse_candidates(data.get("candidates", []), warnings)
    workers = parse_detections(data.get("workers", []), "workers", warnings)
    fires = parse_detections(data.get("fires", []), "fires", warnings)

    # 3. 후보들의 최고 온도 중 가장 높은 값 (온도가 있는 후보가 하나도 없으면 None)
    temps = []
    for candidate in candidates:
        if candidate["max_temp"] is not None:
            temps.append(candidate["max_temp"])
    max_temp = max(temps) if temps else None

    return {
        "ok": True,
        "error": None,
        "warnings": warnings,
        "time": data.get("time"),
        "avg_temp": avg_temp,
        "gas": gas,
        "candidates": candidates,
        "max_temp": max_temp,
        "workers": workers,
        "worker_count": len(workers),
        "fires": fires,
        "fire_count": len(fires),
    }
