# # 1. Detect device and load DA
# mtkclient hw info --da MT6781_DA.bin

# # 2. Read current GPT (for backup)
# mtkclient readflash ./backup --partition gpt

# # 3. Write clean GPT (from your firmware package)
# mtkclient writeflash ./firmware --partition gpt

# # 4. Erase FRP-specific partitions (if any)
# mtkclient writeflash ./firmware --partition frp --erase

# # 5. Reboot
# mtkclient reboot
# engines/mtk/scripts/nvram_wipe.py
import subprocess
import sys

def wipe_nvram(mtkclient_path="mtkclient"):
    """Wipe NV-RAM partition to reset FRP-related hardware settings"""
    
    # Step 1: Read current NV-RAM for backup
    print("Backing up NV-RAM...")
    result = subprocess.run(
        [mtkclient_path, "readflash", "./backup_nvram", "--partition", "nvram"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"Failed to read NV-RAM: {result.stderr}")
        return False
    
    # Step 2: Write clean NV-RAM (all zeros or default values)
    print("Writing clean NV-RAM...")
    # Create a clean NV-RAM image (usually all zeros or a default template)
    clean_nvram_path = "./clean_nvram.bin"
    # You can generate this from a known-good device or use a template
    with open(clean_nvram_path, "wb") as f:
        f.write(b"\x00" * 1024 * 1024)  # 1MB of zeros
    
    result = subprocess.run(
        [mtkclient_path, "writeflash", clean_nvram_path, "--partition", "nvram"],
        capture_output=True, text=True
    )
    
    if result.returncode == 0:
        print("NV-RAM wiped successfully.")
        return True
    else:
        print(f"Failed to write NV-RAM: {result.stderr}")
        return False

if __name__ == "__main__":
    wipe_nvram()