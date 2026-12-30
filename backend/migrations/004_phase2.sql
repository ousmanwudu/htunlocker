BEGIN;

-- Track worker ownership + heartbeat for long-running ops
ALTER TABLE flash_operations
    ADD COLUMN worker_id      VARCHAR(100),
    ADD COLUMN heartbeat_at   TIMESTAMPTZ,
    ADD COLUMN progress_pct   SMALLINT NOT NULL DEFAULT 0
        CHECK (progress_pct BETWEEN 0 AND 100),
    ADD COLUMN celery_task_id VARCHAR(100);

CREATE INDEX idx_ops_task_id ON flash_operations (celery_task_id);

-- Device connection sessions (a device can be detected multiple times)
CREATE TABLE device_sessions (
    id              BIGSERIAL PRIMARY KEY,
    device_id       INTEGER REFERENCES devices(id),
    chipset_name    VARCHAR(50),
    detected_mode   VARCHAR(30) NOT NULL,   -- brom | preloader | edl | fdl | fastboot | adb | unknown
    usb_vid         INTEGER,
    usb_pid         INTEGER,
    port_path       VARCHAR(200),
    connected_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    disconnected_at TIMESTAMPTZ
);

CREATE INDEX idx_dev_sessions_active
    ON device_sessions (device_id)
    WHERE disconnected_at IS NULL;

COMMIT;