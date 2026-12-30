# services/frp_bypass.py
from enum import Enum
from typing import Optional, Callable
from dataclasses import dataclass

class BypassMethod(Enum):
    MTK_DIRECT = "mtk_direct"          # Direct MTK client flash
    MTK_SCRIPt = "mtk_script"          # Custom mtkclient script
    SPD_ERASE = "spd_erase"            # SPD partition erase
    QCOM_ERASE = "qcom_erase"          # Qualcomm userdata erase
    ADB_BYPASS = "adb_bypass"          # ADB-based FRP bypass
    RECOVERY_MODE = "recovery_mode"    # Recovery-based bypass

@dataclass
class BypassResult:
    success: bool
    message: str
    method_used: str
    logs: list

class FrpBypassService:
    def __init__(self, api_service, device_db):
        self.api_service = api_service      # Your Node backend API
        self.device_db = device_db          # MySQL device/firmware lookup
        self.engines = {
            "mtk": MtkEngine(),
            "spd": SpdEngine(),
            "qcom": QcomEngine()
        }

    def detect_and_classify(self, serial: str) -> dict:
        """Detect device platform and recommend bypass method"""
        for platform, engine in self.engines.items():
            device_info = engine.detect_device()
            if device_info:
                device_info["serial"] = serial
                bypass_method = self._recommend_method(platform, device_info)
                return {
                    "detected": True,
                    "platform": platform,
                    "device_info": device_info,
                    "recommended_method": bypass_method
                }
        return {"detected": False}

    def execute_bypass(self, method: BypassMethod,
                       progress_callback: Callable = None) -> BypassResult:
        """Execute the FRP bypass using the recommended method"""

        if method == BypassMethod.MTK_DIRECT:
            return self._mtk_direct_bypass(progress_callback)
        elif method == BypassMethod.MTK_SCRIPT:
            return self._mtk_script_bypass(progress_callback)
        elif method == BypassMethod.SPD_ERASE:
            return self._spd_erase_bypass(progress_callback)
        elif method == BypassMethod.QCOM_ERASE:
            return self._qcom_erase_bypass(progress_callback)
        elif method == BypassMethod.ADB_BYPASS:
            return self._adb_bypass(progress_callback)
        else:
            return BypassResult(
                success=False,
                message=f"Unknown method: {method}",
                method_used=method.value,
                logs=[]
            )

    def _mtk_direct_bypass(self, progress_cb) -> BypassResult:
        """Direct MTK: flash clean GPT + remove FRP partition"""
        engine = self.engines["mtk"]
        device = engine.detect_device()
        if not device:
            return BypassResult(False, "No MTK device detected", "mtk_direct", [])

        chip = device["chip"]
        firmware = self.device_db.get_firmware(chip)
        if not firmware:
            return BypassResult(False, f"No firmware found for {chip}", "mtk_direct", [])

        try:
            # Step 1: Load DA
            if not engine.load_da(chip, firmware["da_path"]):
                return BypassResult(False, "DA load failed", "mtk_direct", [])

            # Step 2: Read current partitions (for backup)
            engine.readflash(chip, os.path.join(firmware["output_dir"], "backup"))

            # Step 3: Flash clean firmware
            success = engine.writeflash(
                chip,
                firmware["firmware_dir"],
                progress_callback=progress_cb
            )

            logs = [f"Flashed {chip} firmware", "FRP partition replaced with clean version"]
            return BypassResult(success, "FRP bypass completed" if success else "Flash failed",
                               "mtk_direct", logs)

        except Exception as e:
            return BypassResult(False, str(e), "mtk_direct", [str(e)])

    def _mtk_script_bypass(self, progress_cb) -> BypassResult:
        """Use custom mtkclient script for specific FRP bypass techniques"""
        engine = self.engines["mtk"]
        device = engine.detect_device()
        chip = device["chip"] if device else "unknown"

        # Get bypass script from your backend
        script_info = self.api_service.get_bypass_script(chip)
        if not script_info:
            return BypassResult(False, "No bypass script available for this chip",
                               "mtk_script", [])

        script_path = script_info["path"]  # downloaded to local temp
        result = engine.run_script(chip, script_path)

        return BypassResult(
            success="success" in result.lower(),
            message=result.strip(),
            method_used="mtk_script",
            logs=result.split("\n")
        )

    def _adb_bypass(self, progress_cb) -> BypassResult:
        """ADB-based FRP bypass (works on devices with USB debugging enabled)"""
        import subprocess

        steps = [
            "adb shell settings put secure captive_portal_detection_enabled 0",
            "adb shell content insert --uri content://settings/secure --bind name:s:secure_settings_bypass --bind value:s:1",
            "adb shell am start -n com.google.android.gms/.auth.GoogleLoginService",
            # ... more ADB commands for FRP bypass
        ]

        logs = []
        for cmd in steps:
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
            logs.append(f"{cmd}: {result.stdout}{result.stderr}")
            if progress_cb:
                progress_cb(FlashProgress(
                    current=steps.index(cmd),
                    total=len(steps),
                    speed=0, status="adb"
                ))

        return BypassResult(
            success=True,
            message="ADB bypass completed",
            method_used="adb_bypass",
            logs=logs
        )



