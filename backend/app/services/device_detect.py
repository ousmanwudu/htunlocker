import usb.core
from dataclasses import dataclass

# (vid, pid) -> (chipset_family, mode)
USB_MAP = {
    # MediaTek
    (0x0E8D, 0x0003): ("MTK",  "brom"),
    (0x0E8D, 0x2000): ("MTK",  "preloader"),
    (0x0E8D, 0x2001): ("MTK",  "preloader"),
    (0x0E8D, 0x201C): ("MTK",  "preloader"),
    # Qualcomm EDL
    (0x05C6, 0x9008): ("QCOM", "edl"),
    # Unisoc (common PIDs)
    (0x1782, 0x4D00): ("SPD",  "brom"),
    (0x1782, 0x5D01): ("SPD",  "fdl1"),
    (0x1782, 0x5D02): ("SPD",  "fdl2"),
    # Android fastboot / adb
    (0x18D1, 0xD00D): ("UNKNOWN", "fastboot"),
    (0x18D1, 0x4EE7): ("UNKNOWN", "adb"),
}


@dataclass
class DetectedDevice:
    vid: int
    pid: int
    family: str
    mode: str
    port_path: str


def scan_usb() -> list[DetectedDevice]:
    hits: list[DetectedDevice] = []
    for dev in usb.core.find(find_all=True):
        key = (dev.idVendor, dev.idPid)
        if key not in USB_MAP:
            continue
        family, mode = USB_MAP[key]
        hits.append(DetectedDevice(
            vid=dev.idVendor,
            pid=dev.idPid,
            family=family,
            mode=mode,
            port_path=_port_path(dev),
        ))
    return hits


def _port_path(dev) -> str:
    # usb.core doesn't expose bus/port portably; fall back to address
    try:
        return f"bus{dev.bus}/addr{dev.address}"
    except Exception:
        return "unknown"