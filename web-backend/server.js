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
import downloadsRoutes from './routes/downloads.routes.js';

dotenv.config();

const appName = process.env.APP_NAME;
const port = process.env.PORT;
if (!appName) {
  throw new Error('APP_NAME must be set in .env');
}
if (!port) {
  throw new Error('PORT must be set in .env');
}

const app = express();
const server = http.createServer(app);
const corsOrigin = process.env.CORS_ORIGIN;
if (!corsOrigin) {
  throw new Error('CORS_ORIGIN must be set in .env');
}
const io = new Server(server, {
  cors: { origin: corsOrigin, credentials: true },
});

app.use(cors({ origin: corsOrigin, credentials: true }));
app.use(express.json({ limit: '10mb' }));

app.get('/health', (_, res) => res.json({ ok: true, app: appName, ts: Date.now() }));
app.use('/api/auth', authRoutes);
app.use('/api/users', userRoutes);
app.use('/api/orders', orderRoutes);
app.use('/api/licenses', licenseRoutes);
app.use('/api/firmwares', firmwareRoutes);
app.use('/api/operations', operationRoutes);
app.use('/api/blogs', blogRoutes);
app.use('/api/contact', contactRoutes);
app.use('/api/downloads', downloadsRoutes);

initSocket(io);

server.listen(port, () => console.log(`🚀 ${appName} API + WS on :${port}`));
