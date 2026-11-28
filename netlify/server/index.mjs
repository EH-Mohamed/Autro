import { createHash, randomUUID } from 'node:crypto';
import { createServer } from 'node:http';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { getStore } from '@netlify/blobs';
import { getDatabase } from '@netlify/database';
import { Server } from 'socket.io';

const uuid = /^[a-f\d]{8}-[a-f\d]{4}-[a-f\d]{4}-[a-f\d]{4}-[a-f\d]{12}$/i;
const colors = ['#a855f7', '#ec4899', '#22d3ee', '#facc15', '#f97316'];
const mediaTypes = {
  image: /^image\/(?:avif|gif|jpeg|png|webp|bmp|x-icon|heic|heif)$/,
  audio: /^audio\/(?:aac|mp4|mpeg|ogg|wav|webm|x-m4a|3gpp)$/,
};
const maxAttachmentBytes = 7 * 1024 * 1024;
let db;
const chatDatabase = () => db ??= getDatabase();
const attachments = () => {
  const { hostname, pathname } = new URL(chatDatabase().connectionString);
  const branch = createHash('sha256').update(`${hostname}${pathname}`).digest('hex').slice(0, 20);
  return getStore({ name: `autro-attachments-${branch}`, consistency: 'strong' });
};

export function createChatServer({ database = chatDatabase, storage = attachments } = {}) {
  const server = createServer(async (request, response) => {
    const path = request.url?.split('?')[0] ?? '';
    const attachmentId = path.match(/^\/api\/attachments\/([^/]+)$/)?.[1];
    if (request.method !== 'GET' || !attachmentId || !uuid.test(attachmentId)) {
      response.writeHead(404).end();
      return;
    }

    try {
      const [attachment] = await database().sql`
        SELECT kind, mime_type FROM autro_messages WHERE attachment_id = ${attachmentId}
      `;
      const stream = attachment && await storage().get(attachmentId, { type: 'stream' });
      if (!stream) {
        response.writeHead(404).end();
        return;
      }
      response.setHeader('Content-Type', attachment.mime_type);
      response.setHeader('X-Content-Type-Options', 'nosniff');
      response.setHeader('Content-Security-Policy', "default-src 'none'; sandbox");
      if (attachment.kind === 'file') response.setHeader('Content-Disposition', 'attachment');
      await pipeline(Readable.fromWeb(stream), response);
    } catch {
      if (!response.headersSent && !response.destroyed) response.writeHead(503).end();
      else response.destroy();
    }
  });

  const io = new Server(server, {
    transports: ['websocket'],
    maxHttpBufferSize: maxAttachmentBytes + 16 * 1024,
    allowRequest: (request, done) => {
      const origin = request.headers.origin;
      try {
        const host = origin && new URL(origin).host;
        done(null, !origin || host === request.headers.host || host === request.headers['x-forwarded-host']);
      } catch {
        done(null, false);
      }
    },
  });

  io.use((socket, next) => {
    const { id, name } = socket.handshake.auth;
    if (typeof id !== 'string' || !uuid.test(id) || typeof name !== 'string' || !name.trim()) {
      next(new Error('invalid guest'));
      return;
    }
    const guestId = id.toLowerCase();
    socket.data.guest = {
      id: guestId,
      name: name.trim().slice(0, 40),
      color: colors[Number.parseInt(guestId.slice(0, 8), 16) % colors.length],
    };
    next();
  });

  io.on('connection', (socket) => {
    const guest = socket.data.guest;
    let sending = false;
    let nextSendAt = 0;

    socket.on('load_messages', async (ack) => {
      if (typeof ack !== 'function') return;
      try {
        const messages = await database().sql`SELECT * FROM autro_messages ORDER BY id DESC LIMIT 50`;
        ack({ messages: messages.reverse().map(toMessage) });
      } catch {
        console.error('Autro chat history unavailable');
        ack({ error: 'تعذّر تحميل سجل الدردشة.' });
      }
    });

    socket.on('send_message', async (payload, ack) => {
      if (typeof ack !== 'function') return;
      const message = validateMessage(payload);
      if (!message) return ack({ error: 'الرسالة أو الملف غير صالح. الحد الأقصى للملف ٧ ميغابايت.' });
      if (sending || Date.now() < nextSendAt) return ack({ error: 'انتظر قليلاً قبل إرسال رسالة أخرى.' });

      sending = true;
      nextSendAt = Date.now() + 500;
      const attachmentId = message.data ? randomUUID() : null;
      let store;
      try {
        if (attachmentId) {
          store = storage();
          await store.set(attachmentId, new Blob([message.data]));
        }
        const [saved] = await database().sql`
          INSERT INTO autro_messages (sender_id, name, color, kind, body, attachment_id, filename, mime_type)
          VALUES (${guest.id}, ${guest.name}, ${guest.color}, ${message.kind}, ${message.body},
            ${attachmentId}, ${message.filename}, ${message.mimeType})
          RETURNING *
        `;
        io.emit('new_message', toMessage(saved));
        ack({ ok: true });
      } catch {
        if (store) await store.delete(attachmentId).catch(() => {});
        console.error('Autro message could not be saved');
        ack({ error: 'تعذّر إرسال الرسالة. حاول مجدداً.' });
        return;
      } finally {
        sending = false;
      }

      try {
        const expired = await database().sql`
          DELETE FROM autro_messages WHERE id IN (SELECT id FROM autro_messages ORDER BY id DESC OFFSET 50)
          RETURNING attachment_id
        `;
        await Promise.all(expired.filter((row) => row.attachment_id).map((row) => storage().delete(row.attachment_id)));
      } catch {
        console.error('Autro chat history cleanup failed');
      }
    });

    socket.on('typing', (active) => {
      if (typeof active === 'boolean') socket.broadcast.emit('typing', { id: socket.id, name: guest.name, active });
    });

    const leaveVoice = () => {
      if (!socket.data.peerId) return;
      socket.to('voice').emit('user_left_voice', socket.data.peerId);
      delete socket.data.peerId;
      socket.leave('voice');
    };

    socket.on('join_voice', (peerId, ack) => {
      if (typeof ack !== 'function' || typeof peerId !== 'string' || !uuid.test(peerId)) return;
      if (socket.data.peerId !== peerId) leaveVoice();
      const peers = Array.from(io.sockets.adapter.rooms.get('voice') ?? [], (id) => io.sockets.sockets.get(id)?.data.peerId);
      socket.data.peerId = peerId;
      socket.join('voice');
      ack({ peers: peers.filter((id) => id && id !== peerId) });
    });

    socket.on('leave_voice', leaveVoice);
    socket.on('disconnecting', () => {
      leaveVoice();
      socket.broadcast.emit('typing', { id: socket.id, active: false });
    });
  });

  return server;
}

function validateMessage(payload) {
  if (!payload || typeof payload !== 'object') return null;
  const { type: kind, text, data, mime, filename } = payload;
  if (kind === 'text') {
    if (typeof text !== 'string' || !text.trim() || text.length > 4000) return null;
    return { kind, body: text.trim(), filename: null, mimeType: null };
  }
  if (!['file', 'image', 'audio'].includes(kind) || !Buffer.isBuffer(data) || !data.length || data.length > maxAttachmentBytes) return null;
  if (kind === 'file') {
    if (typeof filename !== 'string' || !filename.trim()) return null;
    return { kind, data, body: null, filename: filename.trim().slice(0, 255), mimeType: 'application/octet-stream' };
  }
  if (typeof mime !== 'string' || !mediaTypes[kind].test(mime)) return null;
  return { kind, data, body: null, filename: null, mimeType: mime };
}

function toMessage(row) {
  return {
    id: String(row.id), senderId: row.sender_id, name: row.name, color: row.color,
    type: row.kind, text: row.body, filename: row.filename, time: row.created_at,
    url: row.attachment_id ? `/api/attachments/${row.attachment_id}` : null,
  };
}

export const config = { path: ['/socket.io/*', '/api/attachments/*'] };
export default createChatServer();
