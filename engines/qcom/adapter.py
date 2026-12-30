import subprocess, re, os, shutil, logging, tempfile
from engines.base import FlashEngine, PartitionInfo

class QcomEngine(FlashEngine):
    """
    Wraps bkerler/edl CLI in Firehose mode.
    Requires programmer (.elf) matching device pkhash.
    """

    def __init__(self, programmer_path: str,
                 rawprogram_xml: str | None = None,
                 patch_xml: str | None = None,
                 storage_type: str = "ufs",
                 loglevel=logging.INFO):
        self.programmer = programmer_path
        self.rawprogram = rawprogram_xml
        self.patch = patch_xml
        self.storage_type = storage_type  # ufs | emmc | nand
        self.log = logging.getLogger("QcomEngine")
        self.log.setLevel(loglevel)

        if shutil.which("edl") is None:
            raise RuntimeError("edl CLI not found in PATH")

    def _run(self, args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
        cmd = ["edl"] + args
        self.log.info("QCOM cmd: %s", " ".join(cmd))
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

    def _firehose_args(self) -> list[str]:
        args = ["firehose",
                "--loader", self.programmer,
                "--memory", self.storage_type]
        if self.rawprogram:
            args += ["--rawprogram", self.rawprogram]
        if self.patch:
            args += ["--patch", self.patch]
        return args

    def connect(self) -> bool:
        # Sahara handshake -> Firehose programmer upload
        try:
            r = self._run(["printgpt"] + self._firehose_args(), timeout=180)
            return r.returncode == 0
        except Exception as e:
            self.log.error("QCOM connect failed: %s", e)
            return False

    def list_partitions(self) -> list[PartitionInfo]:
        r = self._run(["printgpt"] + self._firehose_args(), timeout=180)
        parts = []
        for line in r.stdout.splitlines():
            # Example: "0 0x00000000-0x00001000 modem ..."
            m = re.match(r"\s*\d+\s+0x([0-9A-Fa-f]+)-0x([0-9A-Fa-f]+)\s+(\S+)", line)
            if m:
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                parts.append(PartitionInfo(
                    name=m.group(3),
                    address=start,
                    size=end - start + 1,
                ))
        if not parts:
            raise RuntimeError("Could not parse QCOM GPT")
        return parts

    def _lookup(self, name: str) -> PartitionInfo:
        for p in self.list_partitions():
            if p.name == name:
                return p
        raise ValueError(f"QCOM partition {name} not found")

    def read_partition(self, name: str, out_path: str) -> bool:
        p = self._lookup(name)
        args = ["r", name, out_path] + self._firehose_args()
        r = self._run(args)
        return r.returncode == 0 and os.path.exists(out_path)

    def write_partition(
        self, name: str, image_path: str, resume_offset: int = 0
    ) -> bool:
        if not os.path.exists(image_path):
            raise FileNotFoundError(image_path)
        part = self._lookup(name)
        image_size = os.path.getsize(image_path)
        if part.size > 0 and image_size > part.size:
            raise ValueError(
                f"Image for {name} is larger than the target partition."
            )
        args = ["w", name, image_path] + self._firehose_args()
        r = self._run(args)
        return r.returncode == 0

    def reboot(self) -> bool:
        r = self._run(["reset"] + self._firehose_args(), timeout=60)
        return r.returncode == 0
# # engines/qcom/adapter.py
# import subprocess

# class QcomEngine:
#     def __init__(self, edl_path: str = "edl.py"):
#         self.edl_path = edl_path

#     def detect_device(self) -> dict:
#         result = subprocess.run(
#             [self.edl_path, "detect"],
#             capture_output=True, text=True, timeout=10
#         )
#         if result.returncode != 0:
#             return None
#         return {"platform": "qcom", "mode": "edl"}

#     def flash_prog(self, programmer_path: str) -> bool:
#         """Load Firehose programmer"""
#         cmd = [self.edl_path, "prog", programmer_path]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
#         return result.returncode == 0

#     def write_partition(self, xml_config: str, firmware_dir: str) -> bool:
#         """Write partitions using Firehose XML config"""
#         cmd = [
#             self.edl_path, "write",
#             "--memory", "userdata",  # or "boot", "system", etc.
#             "--file", firmware_dir,
#             "--config", xml_config
#         ]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
#         return result.returncode == 0

#     def erase_frp(self) -> bool:
#         """Erase FRP/userdata on Qualcomm devices"""
#         cmd = [self.edl_path, "erase", "--memory", "userdata"]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
#         return result.returncode == 0
