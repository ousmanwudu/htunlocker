# engines/common/sparse.py
import struct
from dataclasses import dataclass

SPARSE_MAGIC = 0xED26FF3A


@dataclass
class SparseChunk:
    index: int
    chunk_type: int          # 0xCAC1 raw, 0xCAC2 fill, 0xCAC3 don't care, 0xCAC4 CRC
    output_offset: int
    block_count: int
    data: bytes | None       # None for don't-care / fill


def parse_sparse(path: str) -> list[SparseChunk]:
    chunks = []
    with open(path, "rb") as f:
        header = f.read(28)
        magic, major, minor, file_hdr_sz, chunk_hdr_sz, blk_sz, total_blks, total_chunks, _ = struct.unpack(
            "<IHHHHIIII", header
        )
        if magic != SPARSE_MAGIC:
            raise ValueError("not an Android sparse image")

        out_off = 0
        for idx in range(total_chunks):
            ch = f.read(chunk_hdr_sz)
            chunk_type, reserved, chunk_sz, total_sz = struct.unpack(
                "<HHII", ch[:12]
            )
            data_len = total_sz - chunk_hdr_sz
            if chunk_type == 0xCAC1:      # raw
                data = f.read(data_len)
            elif chunk_type == 0xCAC2:    # fill: 4-byte pattern
                data = f.read(data_len)
            elif chunk_type == 0xCAC3:    # don't care
                data = None
                f.seek(data_len, 1)
            else:
                data = f.read(data_len)
            chunks.append(SparseChunk(
                index=idx, chunk_type=chunk_type,
                output_offset=out_off, block_count=chunk_sz,
                data=data,
            ))
            out_off += chunk_sz * blk_sz
    return chunks


def chunk_resume_offset(chunks: list[SparseChunk],
                        resume_sector: int, block_size: int) -> int:
    """
    Find the first sparse chunk whose output range covers or follows
    resume_sector. Returns the chunk index to start from.
    """
    resume_byte = resume_sector * block_size
    for ch in chunks:
        end = ch.output_offset + ch.block_count * block_size
        if end > resume_byte:
            return ch.index
    return len(chunks)