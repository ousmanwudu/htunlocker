import jwt from 'jsonwebtoken';
import { withTenant } from '../config/db.js';

export function initSocket(io) {
  io.use((socket, next) => {
    const token = socket.handshake.auth?.token;
    if (!token) return next(new Error('Authentication required'));
    try {
      const claims = jwt.verify(token, process.env.JWT_SECRET);
      const tenantId = Number(claims.tenantId);
      const userId = Number(claims.id);
      if (!Number.isInteger(tenantId) || tenantId <= 0 ||
          !Number.isInteger(userId) || userId <= 0) {
        return next(new Error('Invalid account context'));
      }
      socket.data.user = { ...claims, tenantId, id: userId };
      next();
    } catch {
      next(new Error('Invalid token'));
    }
  });

  io.on('connection', (socket) => {
    const user = socket.data.user;
    if (['admin', 'superadmin'].includes(user.role)) {
      socket.join(`admin:${user.tenantId}`);
    }
    socket.join(`customer:${user.id}`);

    socket.on('desktop:operation:start', async (payload, acknowledge = () => {}) => {
      try {
        if (!['operator', 'admin', 'superadmin'].includes(user.role)) {
          throw new Error('Forbidden');
        }
        const operation = await withTenant(user.tenantId, async (client) => {
          const { rows } = await client.query(
            `INSERT INTO flash_operations
               (firmware_id, device_id, engine, mode, partition_name, status,
                worker_id, triggered_by, tenant_id, heartbeat_at)
             VALUES ($1,$2,$3,$4,$5,'running',$6,$7,$8,NOW())
             RETURNING id`,
            [payload.firmwareId, payload.deviceId, payload.engine, payload.mode,
             payload.partitionName || null, payload.workerId || null,
             user.id, user.tenantId]
          );
          return rows[0];
        });
        acknowledge({ operationId: operation.id });
        io.to(`admin:${user.tenantId}`).emit('operation:update', {
          ...payload, operationId: operation.id, status: 'running',
        });
        socket.to(`customer:${user.id}`).emit('operation:update', {
          ...payload, operationId: operation.id, status: 'running',
        });
      } catch (error) {
        acknowledge({ error: error.message });
      }
    });

    socket.on('desktop:operation:progress', async (payload) => {
      try {
        const result = await withTenant(user.tenantId, async (client) => {
          const { rows } = await client.query(
            `UPDATE flash_operations SET progress_pct=$2, heartbeat_at=NOW()
             WHERE id=$1 AND tenant_id=$3
               AND ($4 OR triggered_by=$5) RETURNING triggered_by`,
            [payload.operationId, payload.progressPct ?? 0, user.tenantId,
             ['admin', 'superadmin'].includes(user.role), user.id]
          );
          if (!rows[0]) throw new Error('Operation not found');
          if (payload.partitionName) {
            await client.query(
              `INSERT INTO flash_operation_partitions
                 (operation_id, partition_name, status, bytes_written,
                  total_bytes, started_at)
               VALUES ($1,$2,'running',$3,$4,NOW())
               ON CONFLICT (operation_id, partition_name)
               DO UPDATE SET status='running', bytes_written=EXCLUDED.bytes_written,
                             total_bytes=EXCLUDED.total_bytes`,
              [payload.operationId, payload.partitionName,
               payload.bytesWritten || 0, payload.totalBytes || null]
            );
          }
          return rows[0];
        });
        io.to(`admin:${user.tenantId}`).emit('operation:progress', payload);
        if (result.triggered_by) {
          io.to(`customer:${result.triggered_by}`).emit('operation:progress', payload);
        }
      } catch {
        socket.emit('operation:error', { operationId: payload.operationId });
      }
    });

    socket.on('desktop:operation:complete', async (payload) => {
      try {
        const result = await withTenant(user.tenantId, async (client) => {
          const { rows } = await client.query(
            `UPDATE flash_operations
             SET status=$2, error_message=$3, finished_at=NOW(), progress_pct=100
             WHERE id=$1 AND tenant_id=$4
               AND ($5 OR triggered_by=$6) RETURNING triggered_by`,
            [payload.operationId, payload.status, payload.errorMessage || null,
             user.tenantId, ['admin', 'superadmin'].includes(user.role), user.id]
          );
          if (!rows[0]) throw new Error('Operation not found');
          return rows[0];
        });
        io.to(`admin:${user.tenantId}`).emit('operation:complete', payload);
        if (result.triggered_by) {
          io.to(`customer:${result.triggered_by}`).emit('operation:complete', payload);
        }
      } catch {
        socket.emit('operation:error', { operationId: payload.operationId });
      }
    });
  });
}
