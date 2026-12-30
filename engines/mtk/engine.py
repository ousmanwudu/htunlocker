# engines/mtk/engine.py
import os
import sys
import subprocess
import logging
import tempfile
import shutil
from typing import Optional, Callable, List, Dict
from dataclasses import dataclass
from enum import Enum

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FlashStatus(Enum):
    IDLE = "idle"
    DETECTING = "detecting"
    BACKING_UP = "backing_up"
    LOADING_DA = "loading_da"
    WRITING = "writing"
    VERIFYING = "verifying"
    RESTORING = "restoring"
    DONE = "done"
    ERROR = "error"

@dataclass
class ProgressUpdate:
    status: FlashStatus
    message: str
    current: int = 0
    total: int = 0
    speed: float = 0.0  # KB/s

class MtkEngine:
    def __init__(self, mtkclient_path: str = None):
        """
        Initialize the MTK Engine.
        :param mtkclient_path: Path to the mtkclient directory. 
                               Defaults to the submodule directory.
        """
        if mtkclient_path is None:
            # Calculate path relative to this file: ../../mtkclient
            self.mtkclient_path = os.path.join(
                os.path.dirname(__file__), 
                '..', '..', 'mtkclient'
            )
        else:
            self.mtkclient_path = mtkclient_path
            
        self._process: Optional[subprocess.Popen] = None
        self._temp_dir = tempfile.mkdtemp(prefix="mtk_flash_")
        self._current_backup_dir: Optional[str] = None
        self._device_info: Optional[Dict] = None

    def _get_mtk_cmd(self) -> str:
        """Get the path to the mtkclient executable."""
        if sys.platform == 'win32':
            return os.path.join(self.mtkclient_path, 'mtkclient.exe')
        else:
            return os.path.join(self.mtkclient_path, 'mtkclient')

    def _run_command(self, args: List[str], timeout: int = 60, 
                     progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> subprocess.CompletedProcess:
        """
        Run an mtkclient command via subprocess.
        """
        cmd = [sys.executable, "-m", "mtkclient"] + args
        
        try:
            logger.info(f"Running: {' '.join(cmd)}")
            
            # Use Popen to stream output if a callback is provided
            if progress_callback:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1
                )
                
                for line in process.stdout:
                    # Parse progress from mtkclient output
                    # Example: "Writing GPT: 45/100 (45.2 KB/s)"
                    update = self._parse_output(line)
                    if update:
                        progress_callback(update)
                    
                    if process.poll() is not None:
                        break
                
                process.wait()
                return subprocess.CompletedProcess(args, process.returncode, stdout="", stderr="")
            else:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                return result
                
        except subprocess.TimeoutExpired:
            logger.error("Command timed out")
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.ERROR,
                    message="Command timed out"
                ))
            raise
        except Exception as e:
            logger.error(f"Command failed: {e}")
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.ERROR,
                    message=str(e)
                ))
            raise

    def _parse_output(self, line: str) -> Optional[ProgressUpdate]:
        """Parse mtkclient output for progress updates."""
        line = line.strip()
        
        # Example: "Writing GPT: 45/100 (45.2 KB/s)"
        if "Writing" in line and "/" in line and "KB/s" in line:
            parts = line.split(":")
            if len(parts) >= 2:
                partition_name = parts[0].replace("Writing", "").strip()
                stats = parts[1].strip()
                
                # Parse "45/100 (45.2 KB/s)"
                try:
                    current, total = stats.split("/")[0].strip().split(" ")[0]
                    speed_str = stats.split("(")[1].replace(")", "").replace("KB/s", "").strip()
                    speed = float(speed_str)
                    
                    return ProgressUpdate(
                        status=FlashStatus.WRITING,
                        message=f"Writing {partition_name}",
                        current=int(current),
                        total=int(total),
                        speed=speed
                    )
                except ValueError:
                    pass
        
        # Example: "Detected: MT6781"
        if "Detected" in line:
            return ProgressUpdate(
                status=FlashStatus.DETECTING,
                message=line
            )
            
        return None

    def detect_device(self, progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> Optional[Dict]:
        """
        Detect connected MTK device.
        """
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.DETECTING,
                message="Detecting device..."
            ))
            
        result = self._run_command(["hw", "info"], progress_callback=progress_callback)
        
        if result.returncode != 0:
            logger.warning(f"Device not detected: {result.stderr}")
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.ERROR,
                    message="No device detected"
                ))
            return None
        
        # Parse device info
        info = {}
        for line in result.stdout.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                info[key.strip()] = value.strip()
                
        self._device_info = info
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.IDLE,
                message=f"Device detected: {info.get('Chip', 'Unknown')}"
            ))
            
        return info

    def create_backup_session(self, progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> str:
        """
        Create a backup session. Returns the backup directory path.
        """
        if not self._device_info:
            raise RuntimeError("No device detected. Run detect_device() first.")
            
        serial = self._device_info.get('Serial', 'unknown')[:10]
        self._current_backup_dir = os.path.join(self._temp_dir, f"backup_{serial}")
        os.makedirs(self._current_backup_dir, exist_ok=True)
        
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.BACKING_UP,
                message=f"Creating backup session for {serial}"
            ))
            
        return self._current_backup_dir

    def backup_partitions(self, partitions: List[str], progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> bool:
        """
        Backup specified partitions.
        """
        if not self._current_backup_dir:
            raise RuntimeError("No backup session created. Run create_backup_session() first.")
            
        for partition in partitions:
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.BACKING_UP,
                    message=f"Backing up {partition}..."
                ))
                
            output_dir = os.path.join(self._current_backup_dir, partition)
            os.makedirs(output_dir, exist_ok=True)
            
            result = self._run_command(
                ["readflash", output_dir, "--partition", partition],
                progress_callback=progress_callback,
                timeout=300
            )
            
            if result.returncode != 0:
                logger.warning(f"Failed to backup {partition}: {result.stderr}")
                # Continue trying other partitions
                continue
                
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.IDLE,
                message="Backup complete"
            ))
            
        return True

    def load_da(self, da_path: str, progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> bool:
        """
        Load Download Agent (DA) to trigger BROM mode.
        """
        if not os.path.exists(da_path):
            raise FileNotFoundError(f"DA file not found: {da_path}")
            
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.LOADING_DA,
                message="Loading DA..."
            ))
            
        result = self._run_command(
            ["hw", "info", "--da", da_path],
            progress_callback=progress_callback,
            timeout=30
        )
        
        if result.returncode != 0:
            logger.error(f"Failed to load DA: {result.stderr}")
            return False
            
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.IDLE,
                message="DA loaded successfully"
            ))
            
        return True

    def write_flash(self, firmware_dir: str, partitions: Optional[List[str]] = None,
                    progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> bool:
        """
        Write firmware to device.
        """
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.WRITING,
                message="Starting flash..."
            ))
            
        cmd = ["writeflash", firmware_dir]
        if partitions:
            for p in partitions:
                cmd.extend(["--partition", p])
                
        result = self._run_command(cmd, progress_callback=progress_callback, timeout=600)
        
        if result.returncode == 0:
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.DONE,
                    message="Flash completed successfully"
                ))
        else:
            if progress_callback:
                progress_callback(ProgressUpdate(
                    status=FlashStatus.ERROR,
                    message=f"Flash failed: {result.stderr}"
                ))
                
        return result.returncode == 0

    def restore_backup(self, progress_callback: Optional[Callable[[ProgressUpdate], None]] = None) -> bool:
        """
        Restore from the last backup session.
        """
        if not self._current_backup_dir:
            raise RuntimeError("No backup session found.")
            
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.RESTORING,
                message="Restoring backup..."
            ))
            
        # Restore GPT first (critical)
        for part in ["gpt_primary", "gpt_backup"]:
            part_dir = os.path.join(self._current_backup_dir, part)
            if os.path.exists(part_dir):
                img_files = [f for f in os.listdir(part_dir) if f.endswith(".img")]
                if img_files:
                    img_path = os.path.join(part_dir, img_files[0])
                    result = self._run_command(
                        ["writeflash", img_path, "--partition", part],
                        progress_callback=progress_callback,
                        timeout=300
                    )
                    if result.returncode != 0:
                        logger.error(f"Failed to restore {part}")
                        
        if progress_callback:
            progress_callback(ProgressUpdate(
                status=FlashStatus.IDLE,
                message="Restore complete"
            ))
            
        return True

    def cleanup(self):
        """
        Clean up temporary files and processes.
        """
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
                
        if self._temp_dir and os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
            
        logger.info("Cleanup complete")