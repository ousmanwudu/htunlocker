# engines/mtk/adapter.py
# Copyright (C) 2026 Your Name/Company
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

import os
import re
import shutil
import subprocess
import sys
import tempfile
import logging
from dataclasses import dataclass
from typing import Optional, Callable, List, Dict

from .backup_manager import BackupManager, BackupSession

logger = logging.getLogger(__name__)


@dataclass
class FlashProgress:
    current: int
    total: int
    speed: float
    status: str


class MtkEngine:
    def __init__(self, mtkclient_dir: Optional[str] = None):
        # Resolve path to the mtkclient submodule root (where mtk.py lives)
        if mtkclient_dir is None:
            self.mtkclient_dir = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "..", "mtkclient")
            )
        else:
            self.mtkclient_dir = os.path.abspath(mtkclient_dir)

        self.mtk_script = os.path.join(self.mtkclient_dir, "mtk.py")
        if self.mtkclient_dir not in sys.path:
            sys.path.insert(0, self.mtkclient_dir)

        self._process: Optional[subprocess.Popen] = None
        self._temp_dir = tempfile.mkdtemp(prefix="mtk_flash_")
        self.backup_manager = BackupManager(
            mtkclient_path=self.mtk_script,
            base_backup_dir=os.path.join(self._temp_dir, "backups"),
        )

    def _build_cmd(
        self,
        args: List[str],
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> List[str]:
        cmd = [sys.executable, self.mtk_script] + args
        if loader_path:
            cmd.extend(["--loader", loader_path])
        if preloader_path:
            cmd.extend(["--preloader", preloader_path])
        return cmd

    def _run_command(
        self,
        args: List[str],
        timeout: int = 60,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> subprocess.CompletedProcess:
        cmd = self._build_cmd(args, loader_path, preloader_path)
        logger.info("Running: %s", " ".join(cmd))
        return subprocess.run(
            cmd,
            cwd=self.mtkclient_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def detect_device(self, timeout: int = 15) -> Optional[Dict[str, str]]:
        """Detect connected MTK device and read target config / GPT."""
        try:
            result = self._run_command(["gettargetconfig"], timeout=timeout)
            if result.returncode != 0:
                logger.warning("Device detection failed: %s", result.stderr.strip())
                return None

            info: Dict[str, str] = {"platform": "mtk"}
            for line in result.stdout.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    info[key.strip()] = value.strip()
            return info if len(info) > 1 else None
        except subprocess.TimeoutExpired:
            logger.warning("Timed out waiting for MTK device in BROM/Preloader mode")
            return None

    def print_gpt(
        self,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> Optional[str]:
        """Read and return the device GPT partition table."""
        result = self._run_command(
            ["printgpt"],
            timeout=30,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )
        return result.stdout if result.returncode == 0 else None

    def read_partitions(
        self,
        partitions: List[str],
        output_files: List[str],
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Read one or more partitions using `mtk.py r part1,part2 file1,file2`."""
        if len(partitions) != len(output_files):
            raise ValueError("partitions and output_files must have the same length")

        args = ["r", ",".join(partitions), ",".join(output_files)]
        result = self._run_command(
            args,
            timeout=600,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )
        return result.returncode == 0

    def read_all_partitions(
        self,
        output_dir: str,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Dump all partitions to a directory using `mtk.py rl <dir>`."""
        os.makedirs(output_dir, exist_ok=True)
        result = self._run_command(
            ["rl", output_dir],
            timeout=900,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )
        return result.returncode == 0

    def write_partitions(
        self,
        partitions: List[str],
        image_files: List[str],
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
        progress_callback: Optional[Callable[[FlashProgress], None]] = None,
    ) -> bool:
        """Write partition images using `mtk.py w part1,part2 file1,file2` with live progress."""
        if len(partitions) != len(image_files):
            raise ValueError("partitions and image_files must have the same length")

        cmd = self._build_cmd(
            ["w", ",".join(partitions), ",".join(image_files)],
            loader_path=loader_path,
            preloader_path=preloader_path,
        )

        self._process = subprocess.Popen(
            cmd,
            cwd=self.mtkclient_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        if self._process.stdout:
            for line in self._process.stdout:
                progress = self._parse_progress(line)
                if progress and progress_callback:
                    progress_callback(progress)

        self._process.wait()
        return self._process.returncode == 0

    def erase_partition(
        self,
        partition_name: str,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Erase a specific partition (e.g., 'frp', 'userdata') using `mtk.py e <part>`."""
        result = self._run_command(
            ["e", partition_name],
            timeout=120,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )
        return result.returncode == 0

    def reboot(self) -> bool:
        """Reboot the device using `mtk.py reset`."""
        result = self._run_command(["reset"], timeout=30)
        return result.returncode == 0

    # --- BackupManager Wrappers ---

    def create_backup_session(self, device_info: dict) -> BackupSession:
        return self.backup_manager.create_backup_session(device_info)

    def perform_backup(
        self, session: BackupSession, progress_callback: Optional[Callable] = None
    ) -> bool:
        return self.backup_manager.backup_device(session, progress_callback)

    def restore_backup(
        self, session: BackupSession, progress_callback: Optional[Callable] = None
    ) -> bool:
        return self.backup_manager.restore_backup(session, progress_callback)

    def verify_backup(self, session: BackupSession) -> bool:
        return self.backup_manager.verify_backup(session)

    # --- Helpers & Cleanup ---

    @staticmethod
    def _parse_progress(line: str) -> Optional[FlashProgress]:
        match = re.search(r"(\d+)/(\d+).*?\(([\d.]+)\s*(KB/s|MB/s)\)", line)
        if not match:
            return None
        current, total = int(match.group(1)), int(match.group(2))
        speed = float(match.group(3))
        if match.group(4) == "MB/s":
            speed *= 1024.0
        return FlashProgress(
            current=current,
            total=total,
            speed=speed,
            status="running",
        )

    def cleanup(self):
        """Terminate any active subprocess and remove temporary files."""
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
        shutil.rmtree(self._temp_dir, ignore_errors=True)
"""""
import os, logging
from engines.base import FlashEngine, PartitionInfo
from mtkclient.Library.mtk_main import Mtk
from mtkclient.Library.DA.mtk_daloader import DAconfig
from mtkclient.Library.scatter import Scatter
from mtkclient.config.brom_config import DAmodes


class MtkEngine(FlashEngine):
    def __init__(self, scatter_path: str, da_path: str, loglevel=logging.INFO):
        self.scatter_path = scatter_path
        self.da_path = da_path
        self.log = logging.getLogger("MtkEngine")
        self.log.setLevel(loglevel)

        self.scatter = Scatter(scatter_path)
        self._check_storage()

        self.mtk = Mtk(config=self._build_config())
        self.daconfig = DAconfig(mtk=self.mtk, loader=da_path)

        # V6 chips use XML protocol (MT6781/MT6789/MT6983+)
        if self.daconfig.da_loader and getattr(self.daconfig.da_loader, "v6", False):
            self.mtk.config.chipconfig.damode = DAmodes.XML
            self.log.info("Detected V6 DA -> XML protocol")

    def _build_config(self):
        from mtkclient.config.mtk_config import MtkConfig
        cfg = MtkConfig(loglevel=self.log.level)
        return cfg

    def _check_storage(self):
        storage = str(self.scatter.storage or "").upper()
        if storage and storage != "EMMC":
            raise ValueError(
                f"mtkclient ws flow supports EMMC only, got {storage}. "
                "UFS/NAND requires DA delegation path."
            )

    def connect(self) -> bool:
        try:
            return bool(self.mtk.setup())
        except Exception as e:
            self.log.error("connect failed: %s", e)
            return False

    def list_partitions(self) -> list[PartitionInfo]:
        gpt = self.mtk.daloader.get_gpt()
        if not gpt or not getattr(gpt, "partentries", None):
            raise RuntimeError("Failed to read GPT from device")
        pagesize = self.mtk.daloader.daconfig.pagesize
        result = []
        for p in gpt.partentries:
            result.append(PartitionInfo(
                name=p.name,
                address=p.sector * pagesize,
                size=p.sectors * pagesize,
            ))
        return result

    def _lookup(self, name: str) -> PartitionInfo:
        for p in self.list_partitions():
            if p.name == name:
                return p
        raise ValueError(f"Partition {name} not found in GPT")

    def read_partition(self, name: str, out_path: str) -> bool:
        p = self._lookup(name)
        return bool(self.mtk.daloader.readflash(
            addr=p.address, length=p.size,
            filename=out_path, parttype="user"
        ))

    def write_partition(
        self, name: str, image_path: str, resume_offset: int = 0
    ) -> bool:
        if not os.path.exists(image_path):
            raise FileNotFoundError(image_path)
        p = self._lookup(name)
        return bool(self.mtk.daloader.writeflash(
            addr=p.address, length=p.size,
            filename=image_path, parttype="user"
        ))

    def reboot(self) -> bool:
        try:
            self.mtk.daloader.reset()
            return True
        except Exception:
            return False

    def close(self):
        try:
            self.mtk.close()
        except Exception:
            pass
"""