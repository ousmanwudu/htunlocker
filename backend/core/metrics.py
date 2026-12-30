from prometheus_client import Counter, Histogram, Gauge

ops_total = Counter(
    "flash_operations_total",
    "Flash operations by engine, mode, status",
    ["engine", "mode", "status"],
)

ops_duration = Histogram(
    "flash_operation_duration_seconds",
    "Flash operation duration",
    ["engine", "mode"],
    buckets=(5, 30, 60, 300, 600, 1800, 3600),
)

ops_running = Gauge(
    "flash_operations_running",
    "Currently running flash operations",
)

partitions_total = Counter(
    "flash_partitions_total",
    "Partition writes by engine and status",
    ["engine", "status"],
)