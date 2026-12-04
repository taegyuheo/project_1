"""
alarm_sound.py - 블루투스 스피커로 소리를 재생하는 모듈

사용법:
    from alarm_sound import play, play_sound, stop, is_playing
    (프로젝트 폴더의 다른 파일에서는: from source.alarm_sound import play_sound)

    play_sound("danger")                    # 이름으로 재생 (alarm, danger, fix, battery, pump)
    play_sound("danger", interrupt=False)   # 이미 재생 중이면 끊지 않음 (반복 루프에서 사용)
    play()                                  # 기본 경보음 (alarm.wav)
    play(wait=True)                         # 끝날 때까지 기다림
    play("/home/ri-b/other.mp3", volume=50) # 파일 경로로 직접 재생, 볼륨 50%
    stop()                                  # 재생 중지

주의: sudo 없이 일반 사용자로 실행해야 블루투스 스피커에서 소리가 납니다.
mp3 파일을 재생하려면 mpg123이 필요합니다:  sudo apt install -y mpg123
"""

import os
import shutil
import subprocess
import threading

# ===== 설정 =====
SOUND_DIR = os.path.dirname(os.path.abspath(__file__))   # 이 파일이 있는 폴더 (소리 파일도 여기에 둠)
DEFAULT_SOUND = os.path.join(SOUND_DIR, "alarm.wav")     # 기본으로 재생할 파일
SPEAKER_MAC = "E8:26:CF:95:D7:94"                        # 블루투스 스피커 주소 (JBL Go 4)

# 소리 이름 -> 파일 이름 (play_sound("danger")처럼 이름으로 재생할 때 사용)
SOUNDS = {
    "alarm": "alarm.wav",
    "danger": "Danger_Alert.mp3",
    "fix": "Please_Fix_Part.mp3",
    "battery": "Warn_Battery.mp3",
    "pump": "WaterPump_Warning.mp3",
}
# ================

_proc = None
_lock = threading.Lock()


def is_connected(mac=SPEAKER_MAC):
    """스피커가 연결되어 있으면 True."""
    try:
        out = subprocess.run(
            ["bluetoothctl", "info", mac],
            capture_output=True, text=True, timeout=5,
        ).stdout
        return "Connected: yes" in out
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def connect_speaker(mac=SPEAKER_MAC, timeout=15):
    """스피커에 연결을 시도하고, 성공하면 True."""
    if is_connected(mac):
        return True
    try:
        subprocess.run(
            ["bluetoothctl", "connect", mac],
            capture_output=True, text=True, timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return is_connected(mac)


def _build_command(path, volume):
    volume = max(0, min(100, volume))
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        return ["paplay", f"--volume={int(65536 * volume / 100)}", path]
    if ext == ".mp3":
        if shutil.which("mpg123") is None:
            raise RuntimeError("mp3 재생에는 mpg123이 필요합니다: sudo apt install -y mpg123")
        return ["mpg123", "-q", "-f", str(int(32768 * volume / 100)), path]
    raise ValueError(f"지원하지 않는 형식입니다 (wav, mp3만 가능): {path}")


def is_playing():
    """지금 소리가 재생 중이면 True."""
    return _proc is not None and _proc.poll() is None


def stop():
    """재생 중인 소리를 멈춥니다."""
    global _proc
    if is_playing():
        _proc.terminate()
        try:
            _proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _proc.kill()
    _proc = None


def wait():
    """재생이 끝날 때까지 기다립니다."""
    if _proc is not None:
        _proc.wait()


def play(path=DEFAULT_SOUND, volume=100, wait=False, interrupt=True, reconnect=True):
    """
    소리를 재생합니다.

    path      : 재생할 파일 (wav 또는 mp3). 생략하면 DEFAULT_SOUND
    volume    : 0~100 (%)
    wait      : True면 다 재생될 때까지 기다림, False면 바로 다음 코드로 넘어감
    interrupt : 이미 재생 중일 때 True면 끊고 새로 재생, False면 무시
    reconnect : 스피커 연결이 끊겨 있으면 다시 연결을 시도

    재생을 시작했으면 True, 이미 재생 중이라 건너뛰었으면 False를 돌려줍니다.
    """
    global _proc
    if not os.path.isfile(path):
        raise FileNotFoundError(f"소리 파일이 없습니다: {path}")

    cmd = _build_command(path, volume)

    with _lock:
        if is_playing():
            if not interrupt:
                return False
            stop()
        if reconnect and not is_connected():
            connect_speaker()
        _proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc = _proc

    if wait:
        proc.wait()
    return True


def play_sound(name, **kwargs):
    """SOUNDS에 등록한 이름으로 재생합니다. 예: play_sound("danger", wait=True)

    kwargs는 play()와 같습니다 (volume, wait, interrupt, reconnect).
    """
    if name not in SOUNDS:
        raise ValueError(f"등록되지 않은 소리입니다: {name} (가능: {', '.join(SOUNDS)})")
    return play(os.path.join(SOUND_DIR, SOUNDS[name]), **kwargs)


if __name__ == "__main__":
    # 이 파일을 직접 실행하면 테스트로 한 번 재생합니다:  python3 alarm_sound.py
    print("스피커 연결:", "OK" if connect_speaker() else "실패")
    print("재생 시작")
    play(wait=True)
    print("재생 끝")
