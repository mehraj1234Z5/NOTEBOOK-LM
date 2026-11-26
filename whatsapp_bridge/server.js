/**
 * WhatsApp Web Linked Device Bridge for NotebookLM AI Assistant
 * Connects your real personal WhatsApp account using Baileys multi-device socket.
 */
const {
  default: makeWASocket,
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
} = require('@whiskeysockets/baileys');
const pino = require('pino');
const QRCode = require('qrcode');
const axios = require('axios');
const http = require('http');
const fs = require('fs');
const path = require('path');

const BACKEND_API_URL = process.env.BACKEND_API_URL || 'http://127.0.0.1:8000/api/whatsapp/simulate';
const AUTH_FOLDER = path.join(__dirname, 'auth_info_baileys');
const STATUS_FILE = path.join(__dirname, 'status.json');
const HTTP_PORT = process.env.BRIDGE_PORT || 3001;

let bridgeState = {
  status: 'initializing',
  qr_data_url: null,
  qr_raw: null,
  connected_user: null,
  last_message: null,
  last_reply: null,
};

function saveState() {
  try {
    fs.writeFileSync(STATUS_FILE, JSON.stringify(bridgeState, null, 2), 'utf-8');
  } catch (e) {}
}

let currentSock = null;

// Parse command line arguments for --phone
const args = process.argv.slice(2);
let cliPhone = null;
const phoneIdx = args.indexOf('--phone');
if (phoneIdx !== -1 && args[phoneIdx + 1]) {
  cliPhone = args[phoneIdx + 1].replace(/[^0-9]/g, '');
}

// Simple HTTP Status Server on port 3001
const server = http.createServer(async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', '*');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  const parsedUrl = new URL(req.url, `http://127.0.0.1:${HTTP_PORT}`);

  if (parsedUrl.pathname === '/status' || parsedUrl.pathname === '/api/bridge/status') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(bridgeState));
  } else if (parsedUrl.pathname === '/qr' || parsedUrl.pathname === '/api/bridge/qr') {
    if (bridgeState.qr_data_url) {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ qr: bridgeState.qr_data_url }));
    } else {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ qr: null, status: bridgeState.status }));
    }
  } else if (parsedUrl.pathname === '/api/bridge/pair') {
    const phone = parsedUrl.searchParams.get('phone') || cliPhone;
    if (!phone) {
      res.writeHead(400, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: 'Phone parameter required, e.g. /api/bridge/pair?phone=919876543210' }));
      return;
    }
    const cleanPhone = phone.replace(/[^0-9]/g, '');
    if (currentSock && !currentSock.authState.creds.registered) {
      try {
        const code = await currentSock.requestPairingCode(cleanPhone);
        bridgeState.pairing_code = code;
        saveState();
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ success: true, pairing_code: code, phone: cleanPhone }));
        return;
      } catch (e) {
        res.writeHead(500, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: e.message }));
        return;
      }
    }
    res.writeHead(400, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Socket not ready or already registered' }));
  } else {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ name: 'NotebookLM WhatsApp Web Bridge', ...bridgeState }));
  }
});

server.listen(HTTP_PORT, '127.0.0.1', () => {
  console.log(`[Bridge Server] HTTP Status server running at http://127.0.0.1:${HTTP_PORT}`);
});

let isReconnecting = false;

async function startWhatsAppBridge() {
  if (isReconnecting) return;
  if (currentSock) {
    try {
      currentSock.ev.removeAllListeners();
      currentSock.end();
    } catch (e) {}
    currentSock = null;
  }

  const { state, saveCreds } = await useMultiFileAuthState(AUTH_FOLDER);
  let version = [2, 3000, 1015901307];
  try {
    const vInfo = await fetchLatestBaileysVersion();
    if (vInfo && vInfo.version) version = vInfo.version;
  } catch (e) {}

  console.log('=================================================================');
  console.log('       NotebookLM WhatsApp Web Personal Account Bridge');
  console.log('=================================================================');
  console.log(`Connecting to WhatsApp Web multi-device (version: ${version.join('.')})...\n`);

  const sock = makeWASocket({
    version,
    logger: pino({ level: 'silent' }),
    printQRInTerminal: false,
    auth: state,
    connectTimeoutMs: 60000,
    defaultQueryTimeoutMs: 60000,
    keepAliveIntervalMs: 30000,
    generateHighQualityLinkPreview: true,
    browser: ['Ubuntu', 'Chrome', '20.0.04'],
    syncFullHistory: false,
    markOnlineOnConnect: true,
  });

  currentSock = sock;
  sock.ev.on('creds.update', saveCreds);

  // If phone number is passed via CLI and not registered yet, request pairing code
  if (cliPhone && !sock.authState.creds.registered) {
    setTimeout(async () => {
      try {
        console.log(`[Pairing] Requesting 8-digit Pairing Code for phone: +${cliPhone}...`);
        const code = await sock.requestPairingCode(cliPhone);
        bridgeState.pairing_code = code;
        saveState();

        console.log('\n=================================================================');
        console.log('  📱 YOUR 8-DIGIT WHATSAPP PAIRING CODE IS:');
        console.log(`\n             👉  ${code}  👈\n`);
        console.log('  1. Open WhatsApp on your phone');
        console.log('  2. Go to Settings > Linked Devices > Link a Device');
        console.log('  3. Tap "Link with phone number instead" at the bottom');
        console.log(`  4. Enter this 8-digit code: ${code}`);
        console.log('=================================================================\n');
      } catch (pairErr) {
        console.error('[Pairing Error]:', pairErr.message);
      }
    }, 3000);
  }

  sock.ev.on('connection.update', async (update) => {
    const { connection, lastDisconnect, qr } = update;

    if (qr && !cliPhone) {
      bridgeState.status = 'qr_ready';
      bridgeState.qr_raw = qr;
      try {
        bridgeState.qr_data_url = await QRCode.toDataURL(qr, { margin: 2, scale: 8 });
        saveState();

        // Print in terminal
        const termQr = await QRCode.toString(qr, { type: 'terminal', small: true });
        console.log('\n📱 SCAN THIS QR CODE IN YOUR PHONE WHATSAPP:');
        console.log('WhatsApp > Settings > Linked Devices > Link a Device\n');
        console.log(termQr);
        console.log('\n💡 TIP: If camera scanning is hard, open http://127.0.0.1:8000 for the clean image');
        console.log('   OR use: python run_whatsapp_bridge.py --phone 918688010511\n');
      } catch (err) {
        console.error('Error generating QR code:', err);
      }
    }

    if (connection === 'close') {
      const statusCode = lastDisconnect?.error?.output?.statusCode;
      const isLoggedOut = statusCode === DisconnectReason.loggedOut;
      bridgeState.status = 'disconnected';
      bridgeState.qr_data_url = null;
      saveState();

      if (isLoggedOut) {
        console.log('[WhatsApp Bridge] Device logged out. Resetting auth session...');
        try {
          fs.rmSync(AUTH_FOLDER, { recursive: true, force: true });
        } catch (e) {}
        if (!isReconnecting) {
          isReconnecting = true;
          setTimeout(() => { isReconnecting = false; startWhatsAppBridge(); }, 3000);
        }
      } else {
        console.log(`[WhatsApp Bridge] Reconnecting to WhatsApp socket (status: ${statusCode || 'connection_reset'})...`);
        if (!isReconnecting) {
          isReconnecting = true;
          setTimeout(() => { isReconnecting = false; startWhatsAppBridge(); }, 4000);
        }
      }
    } else if (connection === 'open') {
      isReconnecting = false;
      bridgeState.status = 'connected';
      bridgeState.qr_data_url = null;
      bridgeState.connected_user = sock.user;
      saveState();

      console.log('\n=================================================================');
      console.log('  SUCCESS! WhatsApp Linked Device Connected Successfully!');
      console.log(`  Account: ${sock.user?.name || 'WhatsApp User'} (${sock.user?.id})`);
      console.log('  Listening for incoming WhatsApp messages to auto-reply...');
      console.log('=================================================================\n');
    }
  });

  // Handle incoming messages
  sock.ev.on('messages.upsert', async (m) => {
    try {
      if (m.type !== 'notify') return;

      for (const msg of m.messages) {
        // Skip messages sent from this bot itself to avoid infinite loops
        if (msg.key.fromMe) continue;

        // Skip status broadcast messages
        if (msg.key.remoteJid === 'status@broadcast') continue;

        const senderJid = msg.key.remoteJid;
        const senderName = msg.pushName || 'WhatsApp Contact';

        // Extract message text body
        const text =
          msg.message?.conversation ||
          msg.message?.extendedTextMessage?.text ||
          msg.message?.imageMessage?.caption ||
          msg.message?.videoMessage?.caption ||
          '';

        const cleanText = text.trim();
        if (!cleanText) continue;

        console.log(`[Incoming WhatsApp] From: ${senderName} (${senderJid}): "${cleanText}"`);
        bridgeState.last_message = { from: senderName, jid: senderJid, text: cleanText, time: new Date().toISOString() };

        try {
          // Forward to local Python FastAPI backend
          const response = await axios.post(BACKEND_API_URL, {
            message: cleanText,
            phone: senderJid.replace('@s.whatsapp.net', '').replace('@g.us', ''),
            name: senderName,
          }, { timeout: 35000 });

          const replyText = response.data?.reply_text || response.data?.response_summary?.reply || 'Received your query.';
          console.log(`[Automated Reply] Sending to ${senderName}: "${replyText.substring(0, 80)}..."`);

          // 1-second humanized typing delay
          await new Promise((resolve) => setTimeout(resolve, 1000));

          // Send WhatsApp text message back
          await sock.sendMessage(senderJid, { text: replyText });
          bridgeState.last_reply = { to: senderName, jid: senderJid, reply: replyText, time: new Date().toISOString() };
          saveState();

          // Dispatch real artifact file if generated
          const artifact = response.data?.artifact_file || response.data?.action_data?.artifact_file || response.data?.response_summary?.artifact_file;
          if (artifact && artifact.file_path && fs.existsSync(artifact.file_path)) {
            console.log(`[Media Dispatch] Transmitting real file '${artifact.file_name}' (${artifact.media_type}) to ${senderName}...`);
            const fileBuffer = fs.readFileSync(artifact.file_path);
            const mediaType = artifact.media_type || 'document';
            const mimeType = artifact.mime_type || 'application/octet-stream';
            const fileName = artifact.file_name || 'artifact';
            const caption = `📚 *${artifact.title || 'NotebookLM Artifact'}*\n📁 \`${fileName}\``;

            try {
              if (mediaType === 'audio') {
                await sock.sendMessage(senderJid, {
                  audio: fileBuffer,
                  mimetype: mimeType,
                  fileName: fileName,
                  ptt: false,
                });
              } else if (mediaType === 'video') {
                await sock.sendMessage(senderJid, {
                  video: fileBuffer,
                  mimetype: mimeType,
                  caption: caption,
                  fileName: fileName,
                });
              } else if (mediaType === 'image') {
                await sock.sendMessage(senderJid, {
                  image: fileBuffer,
                  caption: caption,
                });
              } else {
                // document (PDF, Markdown, CSV, JSON, Mind Map, Quiz, Flashcards, Slides, Reports)
                await sock.sendMessage(senderJid, {
                  document: fileBuffer,
                  mimetype: mimeType,
                  fileName: fileName,
                  caption: caption,
                });
              }
              console.log(`[Media Dispatch] ✓ Successfully sent ${fileName} to ${senderName}`);
            } catch (mediaErr) {
              console.error(`[Media Dispatch Error] Failed to send media payload: ${mediaErr.message}. Falling back to download link.`);
              if (artifact.download_url) {
                await sock.sendMessage(senderJid, { text: `📥 *Download File:* ${artifact.download_url}` });
              }
            }
          }
        } catch (apiErr) {
          console.error(`[API Error] Failed to process message with Python backend: ${apiErr.message}`);
          // Fallback response if Python backend is temporarily processing
          const fallbackReply = `👋 Hello ${senderName}! I received your message: "${cleanText}". (Processing with NotebookLM Assistant)`;
          await new Promise((resolve) => setTimeout(resolve, 1000));
          await sock.sendMessage(senderJid, { text: fallbackReply });
        }
      }
    } catch (err) {
      console.error('[Error handling message upsert]:', err);
    }
  });
}

startWhatsAppBridge().catch((err) => {
  console.error('[Fatal Error starting WhatsApp Bridge]:', err);
});
