BEGIN;

-- Enforce that every firmware has exactly one detail row matching its chipset family
-- (application-layer responsibility, but we can add a CHECK via trigger)

CREATE OR REPLACE FUNCTION enforce_firmware_details()
RETURNS TRIGGER AS $$
DECLARE
    fam chipset_family;
    has_mtk BOOLEAN;
    has_spd BOOLEAN;
    has_qcom BOOLEAN;
BEGIN
    SELECT c.family INTO fam
    FROM firmwares f JOIN chipsets c ON c.id = f.chipset_id
    WHERE f.id = NEW.id;

    has_mtk  := EXISTS (SELECT 1 FROM mtk_firmware_details  WHERE firmware_id = NEW.id);
    has_spd  := EXISTS (SELECT 1 FROM spd_firmware_details  WHERE firmware_id = NEW.id);
    has_qcom := EXISTS (SELECT 1 FROM qcom_firmware_details WHERE firmware_id = NEW.id);

    IF fam = 'MTK' AND NOT has_mtk THEN
        RAISE EXCEPTION 'MTK firmware % missing mtk_firmware_details', NEW.id;
    END IF;
    IF fam = 'SPD' AND NOT has_spd THEN
        RAISE EXCEPTION 'SPD firmware % missing spd_firmware_details', NEW.id;
    END IF;
    IF fam = 'QCOM' AND NOT has_qcom THEN
        RAISE EXCEPTION 'QCOM firmware % missing qcom_firmware_details', NEW.id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Deferred constraint triggers cannot be attached to views directly;
-- this function can be called by the app after inserting the firmware row.

-- Partial indexes for active operations
CREATE INDEX idx_ops_running
    ON flash_operations (id)
    WHERE status = 'running';

-- Unique hash per (bucket, kind) to prevent duplicate uploads of same scatter/DA
CREATE UNIQUE INDEX uq_files_content
    ON files (bucket, kind, sha256);

COMMIT;