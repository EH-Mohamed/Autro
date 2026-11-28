const guest = JSON.parse(sessionStorage.getItem('autro-guest') || 'null');
if (!guest) location.replace('/');
else startChat(guest);

function startChat(guest) {
  const chat = document.getElementById('chat');
  const status = document.getElementById('typing');
  const input = document.getElementById('txt');
  const sendButton = document.getElementById('send');
  const recordButton = document.getElementById('rec');
  const voiceButton = document.getElementById('voice-btn');
  const lightbox = document.getElementById('lightbox');
  const messages = new Map();
  const typers = new Map();
  const calls = new Map();
  let typingTimer, peer, microphone, recorder;
  let voiceAttempt = 0;
  let ready = false;

  document.getElementById('guest-name').textContent = guest.name;
  const socket = io({ transports: ['websocket'], auth: guest });

  function setReady(value) {
    ready = value;
    sendButton.disabled = !value;
    voiceButton.disabled = !value;
  }

  function notice(text) {
    status.textContent = text;
    status.title = text;
  }

  setReady(false);
  socket.on('connect', () => {
    const connection = socket.id;
    messages.clear();
    chat.replaceChildren();
    notice('جاري تحميل الدردشة…');
    const load = () => {
      socket.timeout(15_000).emit('load_messages', (error, result) => {
        if (socket.id !== connection) return;
        if (error || result.error) {
          notice('تعذّر تحميل الدردشة، جاري إعادة المحاولة…');
          setTimeout(() => { if (socket.id === connection) load(); }, 4_000);
          return;
        }
        addMessages(result.messages);
        notice('');
        setReady(true);
      });
    };
    load();
  });
  socket.on('connect_error', () => notice('تعذّر الاتصال، جاري إعادة المحاولة…'));
  socket.on('disconnect', () => {
    setReady(false);
    clearTimeout(typingTimer);
    typingTimer = undefined;
    for (const timer of typers.values()) clearTimeout(timer);
    typers.clear();
    stopVoice();
    notice('انقطع الاتصال، جاري إعادة المحاولة…');
  });
  socket.on('new_message', (message) => addMessages([message]));
  socket.on('typing', ({ id, name, active }) => {
    clearTimeout(typers.get(id));
    typers.delete(id);
    if (active && ready) {
      notice(`${name} يكتب الآن…`);
      typers.set(id, setTimeout(() => clearTyper(id), 3_000));
    } else if (ready && !typers.size) notice('');
  });

  function clearTyper(id) {
    typers.delete(id);
    if (ready && !typers.size) notice('');
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function render(message) {
    const own = message.senderId === guest.id;
    const row = element('div', own ? 'row me' : 'row');
    const bubble = element('div', 'bubble');
    if (!own) {
      const name = element('div', 'name', message.name);
      name.style.color = message.color;
      bubble.append(name);
    }
    if (message.type === 'text') {
      bubble.append(document.createTextNode(message.text));
    } else if (message.type === 'image') {
      const image = element('img');
      image.alt = 'صورة مرفقة';
      image.src = message.url;
      image.onclick = () => {
        lightbox.querySelector('img').src = message.url;
        lightbox.style.display = 'flex';
      };
      bubble.append(image);
    } else if (message.type === 'audio') {
      const audio = element('audio');
      audio.controls = true;
      audio.preload = 'none';
      audio.src = message.url;
      bubble.append(audio);
    } else {
      const card = element('div', 'file-card');
      const name = element('div', 'filename', message.filename);
      name.title = message.filename;
      const info = element('div', 'info');
      info.append(name);
      const download = element('a', 'download-btn', 'تحميل');
      download.href = message.url;
      download.download = message.filename;
      card.append(element('div', 'icon', '📄'), info, download);
      bubble.append(card);
    }
    const time = element('div', 'time', new Date(message.time).toLocaleTimeString([], {
      hour: '2-digit', minute: '2-digit',
    }));
    if (own) time.append(element('span', '', '✓'));
    bubble.append(time);
    row.append(bubble);
    return row;
  }

  function addMessages(items) {
    for (const message of items) {
      if (!messages.has(message.id)) messages.set(message.id, render(message));
    }
    const ordered = [...messages.keys()].sort((first, second) => BigInt(first) < BigInt(second) ? -1 : 1);
    for (const id of ordered.splice(0, Math.max(0, ordered.length - 50))) {
      messages.get(id).remove();
      messages.delete(id);
    }
    let current = chat.firstChild;
    for (const id of ordered) {
      const row = messages.get(id);
      if (row === current) current = current.nextSibling;
      else chat.insertBefore(row, current);
    }
    chat.scrollTop = chat.scrollHeight;
  }

  async function send(payload) {
    if (!ready || !socket.connected) {
      notice('انتظر حتى يكتمل الاتصال بالدردشة.');
      return false;
    }
    try {
      const result = await socket.timeout(18_000).emitWithAck('send_message', payload);
      if (result.ok) return true;
      notice(result.error);
    } catch {
      notice('لم يصل تأكيد الإرسال. تحقق من الاتصال.');
    }
    return false;
  }

  async function sendText() {
    const text = input.value;
    if (!text.trim() || sendButton.disabled) return;
    sendButton.disabled = true;
    clearTimeout(typingTimer);
    typingTimer = undefined;
    socket.emit('typing', false);
    if (await send({ type: 'text', text }) && input.value === text) input.value = '';
    sendButton.disabled = !ready;
  }

  sendButton.onclick = sendText;
  input.onkeydown = (event) => {
    if (event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      sendText();
    }
  };
  input.oninput = () => {
    if (!ready) return;
    if (!typingTimer) socket.emit('typing', true);
    clearTimeout(typingTimer);
    typingTimer = setTimeout(() => {
      socket.emit('typing', false);
      typingTimer = undefined;
    }, 2_000);
  };

  async function sendAttachment(type, blob, filename) {
    if (blob.size > 7 * 1024 * 1024) {
      notice('الحد الأقصى للملف ٧ ميغابايت.');
      return;
    }
    try {
      await send({ type, data: await blob.arrayBuffer(), mime: blob.type.split(';')[0], filename });
    } catch {
      notice('تعذّر قراءة الملف.');
    }
  }

  for (const [id, type] of [['img', 'image'], ['all-files', 'file']]) {
    const picker = document.getElementById(id);
    picker.onchange = () => {
      const [file] = picker.files;
      if (file) sendAttachment(type, file, file.name);
      picker.value = '';
    };
  }
  lightbox.onclick = () => { lightbox.style.display = 'none'; };

  recordButton.onclick = async () => {
    if (recorder?.state === 'recording') {
      recordButton.disabled = true;
      recorder.stop();
      return;
    }
    if (!ready || peer || voiceButton.disabled) {
      notice('اتصل بالدردشة وغادر الغرفة الصوتية قبل التسجيل.');
      return;
    }
    recordButton.disabled = true;
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = ({ data }) => chunks.push(data);
      recorder.onstop = () => {
        recordButton.disabled = false;
        recordButton.classList.remove('rec');
        recordButton.textContent = '🎤';
        stream.getTracks().forEach((track) => track.stop());
        sendAttachment('audio', new Blob(chunks, { type: recorder.mimeType }));
        recorder = undefined;
      };
      recorder.start();
      recordButton.classList.add('rec');
      recordButton.textContent = '⏹️';
    } catch {
      stream?.getTracks().forEach((track) => track.stop());
      notice('تعذّر تسجيل الصوت. تحقق من إذن الميكروفون.');
    } finally {
      recordButton.disabled = false;
    }
  };

  voiceButton.onclick = async () => {
    if (peer) return stopVoice();
    if (!ready || recorder || recordButton.disabled) return;
    const attempt = ++voiceAttempt;
    voiceButton.disabled = true;
    voiceButton.textContent = 'جاري الاتصال…';
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (attempt !== voiceAttempt) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      microphone = stream;
      peer = new Peer(crypto.randomUUID());
      peer.on('error', () => {
        stopVoice();
        notice('تعذّر الاتصال بالغرفة الصوتية.');
      });
      peer.on('call', (call) => {
        trackCall(call);
        call.answer(microphone);
      });
      peer.on('open', async (id) => {
        try {
          const { peers } = await socket.timeout(8_000).emitWithAck('join_voice', id);
          if (attempt !== voiceAttempt) return;
          for (const peerId of peers) trackCall(peer.call(peerId, microphone));
          voiceButton.classList.add('live');
          voiceButton.textContent = '🛑 مغادرة الصوت';
          voiceButton.disabled = false;
        } catch {
          if (attempt !== voiceAttempt) return;
          stopVoice();
          notice('تعذّر الانضمام إلى الغرفة الصوتية.');
        }
      });
    } catch {
      if (attempt !== voiceAttempt) return;
      stopVoice();
      notice('تعذّر تشغيل الغرفة الصوتية. تحقق من إذن الميكروفون.');
    }
  };

  function trackCall(call) {
    if (!call) return;
    const audio = element('audio');
    audio.autoplay = true;
    audio.hidden = true;
    const cleanup = () => {
      audio.remove();
      if (calls.get(call.peer) === call) calls.delete(call.peer);
    };
    calls.get(call.peer)?.close();
    calls.set(call.peer, call);
    call.on('close', cleanup);
    call.on('error', cleanup);
    call.on('stream', (stream) => {
      audio.srcObject = stream;
      document.body.append(audio);
    });
  }

  socket.on('user_left_voice', (id) => calls.get(id)?.close());

  function stopVoice() {
    voiceAttempt++;
    if (peer && socket.connected) socket.emit('leave_voice');
    peer?.destroy();
    peer = undefined;
    microphone?.getTracks().forEach((track) => track.stop());
    microphone = undefined;
    for (const call of calls.values()) call.close();
    calls.clear();
    voiceButton.classList.remove('live');
    voiceButton.textContent = '🎤 دخول الصوت';
    voiceButton.disabled = !ready;
  }
}
