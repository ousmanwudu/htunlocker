from engines.base import FlashEngine
from engines.mtk.adapter import MtkEngine
from engines.spd.adapter import SpdEngine
from engines.qcom.adapter import QcomEngine


def create_engine(firmware_row) -> FlashEngine:
    """
    firmware_row: SQLAlchemy row with chipset-specific fields.
    """
    chipset = (firmware_row.chipset or "").upper()

    # MediaTek
    if chipset.startswith("MT"):
        return MtkEngine(
            scatter_path=firmware_row.scatter_path,
            da_path=firmware_row.da_path,
        )

    # Unisoc / Spreadtrum
    if chipset.startswith(("SC", "T3", "UMS", "S9863", "SDY")):
        return SpdEngine(
            fdl1_path=firmware_row.fdl1_path,
            fdl1_addr=firmware_row.fdl1_addr,
            fdl2_path=firmware_row.fdl2_path,
            fdl2_addr=firmware_row.fdl2_addr,
            pac_path=getattr(firmware_row, "pac_path", None),
        )

    # Qualcomm
    if chipset.startswith("SM") or chipset.startswith("MSM") or chipset.startswith("SDM"):
        return QcomEngine(
            programmer_path=firmware_row.programmer_path,
            rawprogram_xml=getattr(firmware_row, "rawprogram_xml", None),
            patch_xml=getattr(firmware_row, "patch_xml", None),
            storage_type=getattr(firmware_row, "storage_type", "ufs"),
        )

    raise ValueError(f"Unsupported chipset: {chipset}")