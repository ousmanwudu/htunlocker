# engines/mtk/resume.py
import os
from dataclasses import dataclass

SECTOR_SIZE = 512  # eMMC/UFS logical sector; verify from GPT pagesize if needed


@dataclass
class ResumePlan:
    partition_addr: int          # absolute flash byte offset of partition start
    partition_size: int
    resume_byte: int             # byte offset within partition already written
    remaining_file_offset: int   # where to seek in the local image
    remaining_length: int


def build_resume_plan(partition_addr: int, partition_size: int,
                      image_size: int, resume_sector: int) -> ResumePlan:
    """
    Compute the slice of the local image that still needs to be written.

    resume_sector is the number of sectors already persisted on flash.
    The caller must have confirmed the device is still in DA/BROM mode and
    that the partition table is unchanged since the interrupted run.
    """
    resume_byte = resume_sector * SECTOR_SIZE
    if resume_byte >= image_size:
        return ResumePlan(partition_addr, partition_size,
                          resume_byte, image_size, 0)

    return ResumePlan(
        partition_addr=partition_addr,
        partition_size=partition_size,
        resume_byte=resume_byte,
        remaining_file_offset=resume_byte,
        remaining_length=min(image_size - resume_byte,
                             partition_size - resume_byte),
    )


def write_resume_slice(mtk_da_handler, plan: ResumePlan, image_path: str) -> bool:
    """
    Call mtkclient's offset-write primitive on the remaining slice.

    mtkclient exposes `da_wo(start, length, filename, parttype)` which maps
    directly to the `wo` CLI command.
    """
    if plan.remaining_length == 0:
        return True

    absolute_addr = plan.partition_addr + plan.resume_byte

    # mtkclient's da_wo expects the file to contain exactly the slice, or
    # an explicit file offset. If the handler does not support seeking,
    # materialise a temp slice.
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        with open(image_path, "rb") as src:
            src.seek(plan.remaining_file_offset)
            tmp.write(src.read(plan.remaining_length))
        slice_path = tmp.name

    try:
        return bool(mtk_da_handler.da_wo(
            start=absolute_addr,
            length=plan.remaining_length,
            filename=slice_path,
            parttype="user",
        ))
    finally:
        os.unlink(slice_path)