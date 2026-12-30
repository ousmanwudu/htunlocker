import usb.core
from PySide6.QtCore import QThread, Signal


USB_MAP = {
    (0x0E8D, 0x0003): ("MTK",  "brom"),
    (0x0E8D, 0x2000): ("MTK",  "preloader"),
    (0x0E8D, 0x2001): ("MTK",  "preloader"),
    (0x0E8D, 0x201C): ("MTK",  "preloader"),
    (0x05C6, 0x9008): ("QCOM", "edl"),
    (0x1782, 0x4D00): ("SPD",  "brom"),
    (0x1782, 0x5D01): ("SPD",  "fdl1"),
    (0x1782, 0x5D02): ("SPD",  "fdl2"),
    (0x18D1, 0xD00D): ("UNKNOWN", "fastboot"),
    (0x18D1, 0x4EE7): ("UNKNOWN", "adb"),
}


class UsbScanWorker(QThread):
    devices = Signal(list)
    error = Signal(str)

    def run(self):
        try:
            hits = []
            for dev in usb.core.find(find_all=True):
                key = (dev.idVendor, dev.idProduct)
                if key not in USB_MAP:
                    continue
                family, mode = USB_MAP[key]
                hits.append({
                    "vid": dev.idVendor,
                    "pid": dev.idPid,
                    "family": family,
                    "mode": mode,
                    "bus": getattr(dev, "bus", None),
                    "address": getattr(dev, "address", None),
                })
            self.devices.emit(hits)
        except Exception as e:
            self.error.emit(str(e))
