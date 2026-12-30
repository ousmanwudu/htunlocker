# engines/mtk/scripts/custom_gpt.py
import subprocess
import os
from mtkclient.Library import gpt_builder

def create_custom_gpt(output_path="./custom_gpt.img"):
    """
    Create a custom GPT table that excludes FRP-related partitions.
    """
    
    # Load existing GPT from backup or default
    gpt_table = gpt_builder.GptBuilder()
    
    # Remove or modify FRP-related partitions
    frp_partitions = ["frp", "sec_ro", "mrdata", "metadata"]
    for part in frp_partitions:
        if part in gpt_table.partitions:
            del gpt_table.partitions[part]
            print(f"Removed partition: {part}")
    
    # Write custom GPT
    gpt_table.write_gpt(output_path)
    print(f"Custom GPT written to {output_path}")
    return output_path

if __name__ == "__main__":
    create_custom_gpt()