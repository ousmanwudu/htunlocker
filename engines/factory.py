from engines.base import FlashEngine
from engines.mtk.adapter import MtkEngine
from engines.spd.adapter import SpdEngine
from engines.qcom.adapter import QcomEngine


def create_engine(firmware_row) -> FlashEngine:
    """
    firmware_row: SQLAlchemy row with chipset-specific fields.
    """
    chipset_value = getattr(firmware_row, "chipset", "")
    chipset = str(
        chipset_value if isinstance(chipset_value, str)
        else getattr(chipset_value, "name", "")
    ).upper()
    family = str(getattr(chipset_value, "family", "")).upper()
    mtk = getattr(firmware_row, "mtk_details", None)
    spd = getattr(firmware_row, "spd_details", None)
    qcom = getattr(firmware_row, "qcom_details", None)

    if not chipset:
        raise ValueError("Firmware chipset is required to select a flash engine.")

    # MediaTek
    if family == "MTK" or chipset.startswith("MT"):
        scatter_path = (getattr(firmware_row, "scatter_path", None)
                        or getattr(mtk, "scatter_path", None))
        da_path = (getattr(firmware_row, "da_path", None)
                   or getattr(mtk, "da_path", None))
        if not scatter_path:
            raise ValueError("MTK firmware is missing its scatter file.")
        return MtkEngine(
            scatter_path=scatter_path,
            da_path=da_path,
        )

    # Unisoc / Spreadtrum
    if family == "SPD" or chipset.startswith(("SC", "T3", "UMS", "S9863", "SDY")):
        fdl1_path = getattr(firmware_row, "fdl1_path", None) or getattr(spd, "fdl1_path", None)
        fdl2_path = getattr(firmware_row, "fdl2_path", None) or getattr(spd, "fdl2_path", None)
        fdl1_addr = getattr(firmware_row, "fdl1_addr", None)
        fdl2_addr = getattr(firmware_row, "fdl2_addr", None)
        if fdl1_addr is None:
            fdl1_addr = getattr(spd, "fdl1_addr", None)
        if fdl2_addr is None:
            fdl2_addr = getattr(spd, "fdl2_addr", None)
        pac_path = (getattr(firmware_row, "pac_path", None)
                    or getattr(spd, "pac_path", None))
        has_fdls = all((fdl1_path, fdl2_path,
                        fdl1_addr is not None, fdl2_addr is not None))
        if not has_fdls and not pac_path:
            raise ValueError(
                "The selected SPD engine needs FDL1/FDL2 load details or a PAC package."
            )
        return SpdEngine(
            fdl1_path=fdl1_path,
            fdl1_addr=fdl1_addr,
            fdl2_path=fdl2_path,
            fdl2_addr=fdl2_addr,
            pac_path=pac_path,
        )

    # Qualcomm
    if family == "QCOM" or chipset.startswith(("SM", "MSM", "SDM")):
        programmer_path = (getattr(firmware_row, "programmer_path", None)
                           or getattr(qcom, "programmer_path", None))
        if not programmer_path:
            raise ValueError("Qualcomm firmware is missing its Firehose programmer.")
        return QcomEngine(
            programmer_path=programmer_path,
            rawprogram_xml=(getattr(firmware_row, "rawprogram_xml", None)
                            or getattr(qcom, "rawprogram_xml", None)),
            patch_xml=(getattr(firmware_row, "patch_xml", None)
                       or getattr(qcom, "patch_xml", None)),
            storage_type=str(
                getattr(firmware_row, "storage_type", None)
                or getattr(qcom, "storage", None)
                or getattr(firmware_row, "storage", "ufs")
                or "ufs"
            ).lower(),
        )

    raise ValueError(f"Unsupported chipset: {chipset}")
