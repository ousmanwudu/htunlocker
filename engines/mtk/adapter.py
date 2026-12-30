"""MTK implementation of the shared flash-engine interface."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from engines.base import FlashEngine, PartitionInfo


def _add_mtkclient_path() -> None:
    """Make the repository's bundled mtkclient package importable."""
    package_root = Path(__file__).resolve().parents[2] / "mtkclient"
    if package_root.is_dir() and str(package_root) not in sys.path:
        sys.path.insert(0, str(package_root))


class MtkEngine(FlashEngine):
    def __init__(self, scatter_path: str, da_path: str | None = None,
                 loglevel: int = logging.INFO):
        if not scatter_path or not os.path.isfile(scatter_path):
            raise ValueError("A valid MTK scatter file is required.")
        if da_path and not os.path.isfile(da_path):
            raise ValueError("The selected MTK Download Agent file is missing.")

        _add_mtkclient_path()
        from mtkclient.Library.DA.mtk_daloader import DAconfig
        from mtkclient.Library.mtk_main import Mtk
        from mtkclient.Library.scatter import Scatter
        from mtkclient.config.brom_config import DAmodes

        self.log = logging.getLogger("MtkEngine")
        self.log.setLevel(loglevel)
        self.scatter_path = scatter_path
        self.da_path = da_path
        self.scatter = Scatter(scatter_path)
        storage = str(self.scatter.storage or "").upper()
        if storage and storage != "EMMC":
            raise ValueError(
                f"The bundled MTK adapter supports EMMC, but this scatter uses {storage}."
            )

        from mtkclient.config.mtk_config import MtkConfig
        self.mtk = Mtk(config=MtkConfig(loglevel=loglevel))
        self.daconfig = DAconfig(mtk=self.mtk, loader=da_path)
        if (self.daconfig.da_loader
                and getattr(self.daconfig.da_loader, "v6", False)):
            self.mtk.config.chipconfig.damode = DAmodes.XML

    def connect(self) -> bool:
        try:
            return bool(self.mtk.setup())
        except Exception:
            self.log.exception("MTK connection failed")
            return False

    def list_partitions(self) -> list[PartitionInfo]:
        gpt = self.mtk.daloader.get_gpt()
        if not gpt or not getattr(gpt, "partentries", None):
            raise RuntimeError("The connected MTK device did not return a GPT.")
        page_size = self.mtk.daloader.daconfig.pagesize
        return [
            PartitionInfo(
                name=part.name,
                address=part.sector * page_size,
                size=part.sectors * page_size,
            )
            for part in gpt.partentries
        ]

    def _lookup(self, name: str) -> PartitionInfo:
        for part in self.list_partitions():
            if part.name == name:
                return part
        raise ValueError(f"Partition {name!r} is not present on the device.")

    def read_partition(self, name: str, out_path: str) -> bool:
        part = self._lookup(name)
        return bool(self.mtk.daloader.readflash(
            addr=part.address,
            length=part.size,
            filename=out_path,
            parttype="user",
        ))

    def write_partition(self, name: str, image_path: str,
                        resume_offset: int = 0) -> bool:
        if not os.path.isfile(image_path):
            raise FileNotFoundError(image_path)
        part = self._lookup(name)
        image_size = os.path.getsize(image_path)
        if image_size > part.size:
            raise ValueError(
                f"Image for {name} is {image_size} bytes, larger than the "
                f"device partition ({part.size} bytes)."
            )
        if resume_offset:
            raise NotImplementedError("The bundled MTK adapter does not support resumed writes.")
        return bool(self.mtk.daloader.writeflash(
            addr=part.address,
            length=part.size,
            filename=image_path,
            parttype="user",
        ))

    def reboot(self) -> bool:
        try:
            self.mtk.daloader.reset()
            return True
        except Exception:
            self.log.exception("MTK reboot failed")
            return False

    def close(self) -> None:
        try:
            self.mtk.close()
        except Exception:
            self.log.exception("Error while closing MTK session")
