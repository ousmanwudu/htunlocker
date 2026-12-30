import express from 'express';
import http from 'http';
import cors from 'cors';
import dotenv from 'dotenv';
import { Server } from 'socket.io';
import { initSocket } from './socket/index.js';

import authRoutes from './routes/auth.routes.js';
import userRoutes from './routes/user.routes.js';
import orderRoutes from './routes/order.routes.js';
import licenseRoutes from './routes/license.routes.js';
import firmwareRoutes from './routes/firmware.routes.js';
import operationRoutes from './routes/operations.routes.js';
import blogRoutes from './routes/blogs.routes.js';
import contactRoutes from './routes/contact.routes.js';

dotenv.config();

const app = express();
const server = http.createServer(app);
const corsOrigin = process.env.CORS_ORIGIN || 'http://localhost:5173';
const io = new Server(server, {
  cors: { origin: corsOrigin, credentials: true },
});

app.use(cors({ origin: corsOrigin, credentials: true }));
app.use(express.json({ limit: '10mb' }));

app.get('/health', (_, res) => res.json({ ok: true, ts: Date.now() }));
app.use('/api/auth', authRoutes);
app.use('/api/users', userRoutes);
app.use('/api/orders', orderRoutes);
app.use('/api/licenses', licenseRoutes);
app.use('/api/firmwares', firmwareRoutes);
app.use('/api/operations', operationRoutes);
app.use('/api/blogs', blogRoutes);
app.use('/api/contact', contactRoutes);

initSocket(io);

const PORT = process.env.PORT || 4000;
server.listen(PORT, () => console.log(`🚀 API + WS on :${PORT}`));
