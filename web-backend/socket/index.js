import { pool } from '../config/db.js';

/**
 * Socket channels:
 *  - "admin" room      : dashboard / admins receive all updates
 *  - "customer:<uid>"  : each customer receives own updates
 *  - "desktop:<apiKeyId>" : desktop worker connects here
 */
export function initSocket(io) {
  io.on('connection', (socket) => {
    const { role, userId, apiKeyId } = socket.handshake.auth || {};

    if (role === 'admin' || role === 'superadmin') socket.join('admin');
    if (userId) socket.join(`customer:${userId}`);
    if (apiKeyId) socket.join(`desktop:${apiKeyId}`);

    // ---- DESKTOP → SERVER ----
    socket.on('desktop:register', async ({ apiKeyId: id, deviceSerial, model }) => {
      socket.join(`desktop:${id}`);
      io.to('admin').emit('device:online', { apiKeyId: id, deviceSerial, model, at: Date.now() });
    });

    socket.on('desktop:operation:start', async (payload) => {
      // payload: { firmwareId, deviceId, engine, mode, partitionName }
      const { rows } = await pool.query(
        `INSERT INTO flash_operations
           (firmware_id, device_id, engine, mode, partition_name, status, worker_id, triggered_by, tenant_id, heartbeat_at)
         VALUES ($1,$2,$3,$4,$5,'running',$6,$7,$8,NOW())
         RETURNING id`,
        [payload.firmwareId, payload.deviceId, payload.engine, payload.mode,
         payload.partitionName || null, payload.workerId || null,
         payload.userId || null, payload.tenantId || 1]
      );
      const opId = rows[0].id;
      socket.emit('desktop:operation:started', { operationId: opId });
      io.to('admin').emit('operation:update', { operationId: opId, status: 'running', ...payload });
      if (payload.userId) io.to(`customer:${payload.userId}`).emit('operation:update',
        { operationId: opId, status: 'running', ...payload });
    });

    socket.on('desktop:operation:progress', async (p) => {
      const { operationId, progressPct, partitionName, bytesWritten, totalBytes } = p;
      await pool.query(
        `UPDATE flash_operations SET progress_pct=$2, heartbeat_at=NOW() WHERE id=$1`,
        [operationId, progressPct ?? 0]
      );
      if (partitionName) {
        await pool.query(
          `INSERT INTO flash_operation_partitions
             (operation_id, partition_name, status, bytes_written, total_bytes, started_at)
           VALUES ($1,$2,'running',$3,$4,NOW())
           ON CONFLICT (operation_id, partition_name)
           DO UPDATE SET status='running',
                         bytes_written=EXCLUDED.bytes_written,
                         total_bytes=EXCLUDED.total_bytes`,
          [operationId, partitionName, bytesWritten || 0, totalBytes || null]
        );
      }
      io.to('admin').emit('operation:progress', p);
      // broadcast to customer owner
      const { rows } = await pool.query(
        `SELECT triggered_by FROM flash_operations WHERE id=$1`, [operationId]
      );
      const uid = rows[0]?.triggered_by;
      if (uid) io.to(`customer:${uid}`).emit('operation:progress', p);
    });

    socket.on('desktop:operation:complete', async (p) => {
      const { operationId, status, errorMessage } = p;
      await pool.query(
        `UPDATE flash_operations
         SET status=$2, error_message=$3, finished_at=NOW(), progress_pct=100
         WHERE id=$1`,
        [operationId, status, errorMessage || null]
      );
      io.to('admin').emit('operation:complete', p);
      const { rows } = await pool.query(
        `SELECT triggered_by FROM flash_operations WHERE id=$1`, [operationId]
      );
      const uid = rows[0]?.triggered_by;
      if (uid) io.to(`customer:${uid}`).emit('operation:complete', p);
    });

    socket.on('disconnect', () => {
      if (role === 'admin') io.to('admin').emit('admin:disconnect', socket.id);
    });
  });
}
