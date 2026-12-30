# engines/mtk/scripts/adb_bypass.py
import subprocess

def adb_frp_bypass():
    """
    Bypass FRP using ADB commands (requires USB debugging enabled).
    """
    
    steps = [
        "adb shell settings put secure captive_portal_detection_enabled 0",
        "adb shell content insert --uri content://settings/secure --bind name:s:secure_settings_bypass --bind value:s:1",
        "adb shell am start -n com.google.android.gms/.auth.GoogleLoginService",
        "adb shell am start -a android.intent.action.MAIN -n com.android.settings/.Settings",
        "adb shell input keyevent 4",  # Back
        "adb shell input keyevent 3",  # Home
    ]
    
    logs = []
    for cmd in steps:
        result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
        logs.append(f"{cmd}: {result.stdout}{result.stderr}")
        print(f"Executed: {cmd}")
        if result.returncode != 0:
            print(f"Warning: Command failed: {cmd}")
    
    return True, logs

if __name__ == "__main__":
    success, logs = adb_frp_bypass()
    print(f"Success: {success}")
    for log in logs:
        print(log)