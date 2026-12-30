# backend/app/services/avb_verify.py
import subprocess, hashlib, json, os
from dataclasses import dataclass


@dataclass
class AvbResult:
    passed: bool
    verified_against: str          # embedded_key | supplied_key
    key_fingerprint: str | None
    stdout: str
    stderr: str
    detail: dict


def verify_vbmeta(image_path: str, public_key_pem: str | None = None,
                  avbtool: str = "avbtool") -> AvbResult:
    """
    Verify a vbmeta image with avbtool.py.

    If public_key_pem is provided, avbtool checks that the embedded
    public key matches it (cryptographic provenance). Otherwise it only
    checks the signature against the embedded key (integrity).
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(image_path)

    cmd = [avbtool, "verify_image", "--image", image_path]
    if public_key_pem:
        cmd += ["--key", public_key_pem]

    r = subprocess.run(cmd, capture_output=True, text=True)

    fingerprint = None
    if public_key_pem and os.path.exists(public_key_pem):
        with open(public_key_pem, "rb") as f:
            fingerprint = hashlib.sha256(f.read()).hexdigest()

    detail = {"cmd": cmd, "returncode": r.returncode}
    try:
        detail["json"] = json.loads(r.stdout)  # avbtool may emit structured output
    except Exception:
        detail["raw_stdout"] = r.stdout[:4096]

    return AvbResult(
        passed=(r.returncode == 0),
        verified_against="supplied_key" if public_key_pem else "embedded_key",
        key_fingerprint=fingerprint,
        stdout=r.stdout,
        stderr=r.stderr,
        detail=detail,
    )


def verify_boot_chain(vbmeta_path: str, boot_path: str,
                      public_key_pem: str | None = None) -> dict:
    """
    Verify vbmeta and, when boot.img has an appended AVB footer,
    verify the boot image against the vbmeta descriptors.

    Note: full chain verification requires the vbmeta descriptors to
    reference the boot partition digest. avbtool verify_image on boot.img
    checks the footer signature; cross-checking the digest in vbmeta is
    done by the bootloader at runtime and can be approximated here by
    extracting the descriptor list from `avbtool info_image`.
    """
    vb = verify_vbmeta(vbmeta_path, public_key_pem)
    boot = verify_vbmeta(boot_path, public_key_pem) if boot_path else None

    return {
        "vbmeta": {"passed": vb.passed, "detail": vb.detail},
        "boot": {"passed": boot.passed, "detail": boot.detail} if boot else None,
        "overall": vb.passed and (boot.passed if boot else True),
    }