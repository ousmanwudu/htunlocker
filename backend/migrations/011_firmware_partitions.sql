CREATE TABLE firmware_partitions (
    id BIGSERIAL PRIMARY KEY,
    firmware_id INTEGER NOT NULL REFERENCES firmwares(id) ON DELETE CASCADE,
    partition_name VARCHAR(100) NOT NULL,
    file_id UUID NOT NULL REFERENCES files(id),
    UNIQUE (firmware_id, partition_name)
);

CREATE INDEX idx_firmware_partitions_firmware
    ON firmware_partitions (firmware_id);
