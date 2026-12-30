# engines/mtk/backup_manager.py
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class PartitionBackup:
    name: str
    size: int  # bytes
    sha256: str
    path: str  # local path to backup file


@dataclass
class BackupSession:
    device_info: dict
    backup_dir: str
    timestamp: str
    partitions: List[PartitionBackup] = field(default_factory=list)
    manifest_path: str = ""


class BackupManager:
    # Critical partitions to back up (excluding large userdata/system by default)
    SECURITY_PARTITIONS = ["proinfo", "sec_ro", "mrdata", "seccfg", "nvram", "nvdata", "protect1", "protect2"]
    BOOT_PARTITIONS = ["lk", "boot", "recovery", "tee1", "tee2", "vbmeta"]

    def __init__(self, mtkclient_path: str, base_backup_dir: str = "./backups"):
        self.mtk_script = os.path.abspath(mtkclient_path)
        self.mtkclient_dir = os.path.dirname(self.mtk_script)
        self.base_backup_dir = os.path.abspath(base_backup_dir)
        os.makedirs(self.base_backup_dir, exist_ok=True)

    def create_backup_session(self, device_info: dict) -> BackupSession:
        """Create a new backup session with a unique timestamp."""
        serial = device_info.get("serial", "unknown")[:10]
        timestamp = f"{serial}_{int(time.time())}"
        backup_dir = os.path.join(self.base_backup_dir, f"backup_{timestamp}")
        os.makedirs(backup_dir, exist_ok=True)

        return BackupSession(
            device_info=device_info,
            backup_dir=backup_dir,
            timestamp=timestamp,
        )

    def _run_mtk(
        self,
        args: List[str],
        timeout: int = 300,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> subprocess.CompletedProcess:
        cmd = [sys.executable, self.mtk_script] + args
        if loader_path:
            cmd.extend(["--loader", loader_path])
        if preloader_path:
            cmd.extend(["--preloader", preloader_path])

        logger.info("Executing: %s", " ".join(cmd))
        return subprocess.run(
            cmd,
            cwd=self.mtkclient_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def backup_device(
        self,
        session: BackupSession,
        progress_callback: Optional[Callable[[str, bool], None]] = None,
        include_system: bool = False,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Back up GPT and critical partitions in batched mtk.py calls."""
        logger.info("Starting backup for device: %s", session.device_info.get("serial", "unknown"))

        # 1. Dump GPT tables (`mtk.py gpt <dir>` outputs gpt_main.bin & gpt_backup.bin)
        gpt_dir = os.path.join(session.backup_dir, "gpt")
        os.makedirs(gpt_dir, exist_ok=True)
        gpt_res = self._run_mtk(
            ["gpt", gpt_dir],
            timeout=60,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )
        if gpt_res.returncode != 0:
            logger.error("GPT backup failed: %s", gpt_res.stderr.strip())
            return False

        for fname in os.listdir(gpt_dir):
            fpath = os.path.join(gpt_dir, fname)
            if os.path.isfile(fpath):
                session.partitions.append(
                    PartitionBackup(
                        name=os.path.splitext(fname)[0],
                        size=os.path.getsize(fpath),
                        sha256=self._calculate_sha256(fpath),
                        path=fpath,
                    )
                )
        if progress_callback:
            progress_callback("gpt", True)

        # 2. Batch-read security, NVRAM, and boot partitions in a single USB session
        target_partitions = list(self.SECURITY_PARTITIONS + self.BOOT_PARTITIONS)
        if include_system:
            target_partitions.extend(["system", "vendor", "userdata"])

        self._backup_partition_batch(
            session,
            target_partitions,
            progress_callback=progress_callback,
            loader_path=loader_path,
            preloader_path=preloader_path,
        )

        # 3. Generate Manifest
        self._generate_manifest(session)
        return len(session.partitions) > 0

    def _backup_partition_batch(
        self,
        session: BackupSession,
        partitions: List[str],
        progress_callback: Optional[Callable[[str, bool], None]] = None,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Read multiple partitions in a single `mtk.py r p1,p2 f1,f2` call."""
        out_files = [
            os.path.join(session.backup_dir, f"{part}.img") for part in partitions
        ]

        try:
            result = self._run_mtk(
                ["r", ",".join(partitions), ",".join(out_files)],
                timeout=600,
                loader_path=loader_path,
                preloader_path=preloader_path,
            )

            # Record every partition file that succeeded (some devices omit optional partitions)
            any_success = False
            for part, fpath in zip(partitions, out_files):
                if os.path.exists(fpath) and os.path.getsize(fpath) > 0:
                    session.partitions.append(
                        PartitionBackup(
                            name=part,
                            size=os.path.getsize(fpath),
                            sha256=self._calculate_sha256(fpath),
                            path=fpath,
                        )
                    )
                    any_success = True
                    if progress_callback:
                        progress_callback(part, True)
                else:
                    if progress_callback:
                        progress_callback(part, False)

            if result.returncode != 0 and not any_success:
                logger.warning("Batch read failed: %s", result.stderr.strip())
            return any_success

        except subprocess.TimeoutExpired:
            logger.error("Timeout during partition batch backup")
            return False

    def restore_backup(
        self,
        session: BackupSession,
        progress_callback: Optional[Callable[[str, bool], None]] = None,
        loader_path: Optional[str] = None,
        preloader_path: Optional[str] = None,
    ) -> bool:
        """Restore partitions from a backup session in a single batched write."""
        if not self.verify_backup(session):
            logger.error("Aborting restore: backup integrity check failed.")
            return False

        # Exclude GPT binary dumps from normal partition writes
        writable = [
            p for p in session.partitions
            if p.name not in ("gpt_main", "gpt_backup") and os.path.exists(p.path)
        ]
        if not writable:
            logger.warning("No writable partitions found in session.")
            return False

        parts = [p.name for p in writable]
        files = [p.path for p in writable]

        try:
            result = self._run_mtk(
                ["w", ",".join(parts), ",".join(files)],
                timeout=600,
                loader_path=loader_path,
                preloader_path=preloader_path,
            )
            success = result.returncode == 0
            if progress_callback:
                for part in parts:
                    progress_callback(part, success)
            return success
        except subprocess.TimeoutExpired:
            logger.error("Timeout restoring backup")
            return False

    def verify_backup(self, session: BackupSession) -> bool:
        """Verify all backed-up files match their recorded SHA-256 digests."""
        for part_backup in session.partitions:
            if not os.path.exists(part_backup.path):
                logger.error("Missing backup file: %s", part_backup.path)
                return False
            if self._calculate_sha256(part_backup.path) != part_backup.sha256:
                logger.error("SHA256 mismatch for %s", part_backup.name)
                return False
        return True

    @staticmethod
    def _calculate_sha256(filepath: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    def _generate_manifest(self, session: BackupSession) -> None:
        manifest = {
            "device_info": session.device_info,
            "timestamp": session.timestamp,
            "backup_dir": session.backup_dir,
            "partitions": [
                {
                    "name": p.name,
                    "size": p.size,
                    "sha256": p.sha256,
                    "path": p.path,
                }
                for p in session.partitions
            ],
        }
        manifest_path = os.path.join(session.backup_dir, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        session.manifest_path = manifest_path

