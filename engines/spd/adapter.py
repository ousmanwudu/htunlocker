import subprocess, re, os, shutil, logging
from engines.base import FlashEngine, PartitionInfo

class SpdEngine(FlashEngine):
    """
    Wraps `spreadtrum_flash` (or `sfd_tool`) CLI.
    FDL1 initializes external RAM, FDL2 performs flash ops.
    """

    def __init__(self, fdl1_path: str | None, fdl1_addr: int | None,
                 fdl2_path: str | None, fdl2_addr: int | None,
                 tool: str = "spd_dump",
                 pac_path: str | None = None,
                 loglevel=logging.INFO):
        self.fdl1 = (fdl1_path, fdl1_addr)
        self.fdl2 = (fdl2_path, fdl2_addr)
        self.tool = tool
        self.pac_path = pac_path
        self.log = logging.getLogger("SpdEngine")
        self.log.setLevel(loglevel)

        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} not found in PATH")
        has_fdls = all((fdl1_path, fdl1_addr is not None,
                        fdl2_path, fdl2_addr is not None))
        if not has_fdls and not pac_path:
            raise ValueError("Provide FDL1/FDL2 details or a complete PAC package.")

    def _run(self, args: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
        cmd = [self.tool] + args
        self.log.info("SPD cmd: %s", " ".join(cmd))
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

    def _load_fdl(self):
        """Load FDL1 (SRAM) then FDL2 (external RAM), then exec."""
        args = [
            "fdl", self.fdl1[0], hex(self.fdl1[1]),
            "fdl", self.fdl2[0], hex(self.fdl2[1]),
            "exec"
        ]
        r = self._run(args, timeout=120)
        if r.returncode != 0:
            raise RuntimeError(f"FDL load failed: {r.stderr}")
        return True

    def connect(self) -> bool:
        # BootROM -> FDL1 -> FDL2 handshake
        if not all((self.fdl1[0], self.fdl1[1] is not None,
                    self.fdl2[0], self.fdl2[1] is not None)):
            return bool(self.pac_path)
        try:
            return self._load_fdl()
        except Exception as e:
            self.log.error("SPD connect failed: %s", e)
            return False

    def list_partitions(self) -> list[PartitionInfo]:
        # PAC contains partition table; use `partlist` if supported
        r = self._run(["partlist"], timeout=60)
        parts = []
        for line in r.stdout.splitlines():
            m = re.match(r"\s*(\S+)\s+0x([0-9A-Fa-f]+)\s+0x([0-9A-Fa-f]+)", line)
            if m:
                parts.append(PartitionInfo(
                    name=m.group(1),
                    address=int(m.group(2), 16),
                    size=int(m.group(3), 16),
                ))
        if not parts:
            raise RuntimeError("Could not parse SPD partition list")
        return parts

    def _lookup(self, name: str) -> PartitionInfo:
        for p in self.list_partitions():
            if p.name == name:
                return p
        raise ValueError(f"SPD partition {name} not found")

    def read_partition(self, name: str, out_path: str) -> bool:
        p = self._lookup(name)
        r = self._run([
            "readflash", hex(p.address), hex(p.size), out_path
        ])
        return r.returncode == 0 and os.path.exists(out_path)

    def write_partition(
        self, name: str, image_path: str, resume_offset: int = 0
    ) -> bool:
        if not os.path.exists(image_path):
            raise FileNotFoundError(image_path)
        p = self._lookup(name)
        image_size = os.path.getsize(image_path)
        if p.size > 0 and image_size > p.size:
            raise ValueError(
                f"Image for {name} is larger than the target partition."
            )
        r = self._run([
            "writeflash", hex(p.address), hex(p.size), image_path
        ])
        return r.returncode == 0

    def flash_pac(self, pac_path: str) -> bool:
        """Preferred full flow: let tool handle FDL + PAC internally."""
        r = self._run(["pac", pac_path], timeout=1800)
        return r.returncode == 0

    def reboot(self) -> bool:
        r = self._run(["reset"], timeout=60)
        return r.returncode == 0
# # engines/spd/adapter.py
# import subprocess
# import os

# class SpdEngine:
#     def __init__(self, flash_tool_path: str = "spd_flash_tool"):
#         self.flash_tool_path = flash_tool_path

#     def detect_device(self) -> dict:
#         """Detect SPD device in EDL mode"""
#         result = subprocess.run(
#             [self.flash_tool_path, "detect"],
#             capture_output=True, text=True, timeout=10
#         )
#         if result.returncode != 0:
#             return None
#         return {"platform": "spd", "chip": "unknown", "mode": "edl"}

#     def flash_firmware(self, firmware_dir: str,
#                        progress_callback=None) -> bool:
#         """Flash firmware using SPD FlashTool"""
#         cmd = [
#             self.flash_tool_path,
#             "flash",
#             "--firmware", firmware_dir,
#             "--serial", "auto"  # or specific serial
#         ]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
#         return result.returncode == 0

#     def erase_frp(self, chip: str) -> bool:
#         """Erase FRP partition on SPD devices"""
#         cmd = [
#             self.flash_tool_path,
#             "erase",
#             "--partition", "frp",
#             "--chip", chip
#         ]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
#         return result.returncode == 0
    
