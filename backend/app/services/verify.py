def verify_unisoc_pac(pac_path: str) -> dict:
    from unisoc_pac_tools import PacArchive  # or subprocess upt check

    archive = PacArchive(pac_path)
    return {
        "header_crc_ok": archive.check_header_crc(),
        "data_crc_ok": archive.check_data_crc(),
        "entries": len(archive.entries),
    }

def verify_mtk_zip_signature(zip_path: str, expected_cert: str | None = None) -> dict:
    import subprocess
    cmd = ["tcl-fw", "verify", zip_path]
    if expected_cert:
        cmd += ["--against", expected_cert]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "passed": r.returncode == 0,
        "stdout": r.stdout,
        "stderr": r.stderr,
    }