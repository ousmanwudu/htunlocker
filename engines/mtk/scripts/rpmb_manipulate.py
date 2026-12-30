# engines/mtk/scripts/rpmb_manipulate.py
import subprocess
import os

def manipulate_rpmb(mtkclient_path="mtkclient"):
    """
    Manipulate RPMB partition to bypass FRP.
    WARNING: This is risky and may brick the device if done incorrectly.
    """
    
    # Step 1: Read current RPMB
    print("Reading RPMB partition...")
    result = subprocess.run(
        [mtkclient_path, "readflash", "./backup_rpmb", "--partition", "rpmb"],
        capture_output=True, text=True
    )
    
    if result.returncode != 0:
        print(f"Failed to read RPMB: {result.stderr}")
        return False
    
    # Step 2: Analyze RPMB content
    rpmb_file = os.path.join("./backup_rpmb", "rpmb.img")
    if not os.path.exists(rpmb_file):
        print("RPMB image not found.")
        return False
    
    # Step 3: Replace RPMB with a clean one
    # Clean RPMB can be generated from a known-good device or created with zeros
    print("Writing clean RPMB...")
    clean_rpmb_path = "./clean_rpmb.bin"
    with open(clean_rpmb_path, "wb") as f:
        # RPMB structure is complex; zeros may not work for all devices
        f.write(b"\x00" * 4 * 1024 * 1024)  # 4MB of zeros
    
    result = subprocess.run(
        [mtkclient_path, "writeflash", clean_rpmb_path, "--partition", "rpmb"],
        capture_output=True, text=True
    )
    
    if result.returncode == 0:
        print("RPMB cleaned successfully.")
        return True
    else:
        print(f"Failed to write RPMB: {result.stderr}")
        return False

if __name__ == "__main__":
    manipulate_rpmb()

    
# # engines/mtk/scripts/nvram_wipe.py
# import subprocess
# import sys

# def wipe_nvram(mtkclient_path="mtkclient"):
#     """Wipe NV-RAM partition to reset FRP-related hardware settings"""
    
#     # Step 1: Read current NV-RAM for backup
#     print("Backing up NV-RAM...")
#     result = subprocess.run(
#         [mtkclient_path, "readflash", "./backup_nvram", "--partition", "nvram"],
#         capture_output=True, text=True
#     )
#     if result.returncode != 0:
#         print(f"Failed to read NV-RAM: {result.stderr}")
#         return False
    
#     # Step 2: Write clean NV-RAM (all zeros or default values)
#     print("Writing clean NV-RAM...")
#     # Create a clean NV-RAM image (usually all zeros or a default template)
#     clean_nvram_path = "./clean_nvram.bin"
#     # You can generate this from a known-good device or use a template
#     with open(clean_nvram_path, "wb") as f:
#         f.write(b"\x00" * 1024 * 1024)  # 1MB of zeros
    
#     result = subprocess.run(
#         [mtkclient_path, "writeflash", clean_nvram_path, "--partition", "nvram"],
#         capture_output=True, text=True
#     )
    
#     if result.returncode == 0:
#         print("NV-RAM wiped successfully.")
#         return True
#     else:
#         print(f"Failed to write NV-RAM: {result.stderr}")
#         return False

# if __name__ == "__main__":
#     wipe_nvram()