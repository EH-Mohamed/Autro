print("__"*30)
print("__AUTRO CHAT".upper().center(60))
print("__"*30)

from flask import Flask, render_template_string, request, session, redirect, url_for
from flask_socketio import SocketIO, emit
from datetime import datetime
import random

app = Flask(__name__)
app.secret_key = 'autro_123'
# رفع حجم البافر لـ 10 ميجا لدعم الملفات الكبيرة والريكوردات
socketio = SocketIO(app, cors_allowed_origins="*", max_http_buffer_size=10e6) 

MESSAGES = []
USERS_TYPING = {} 
COLORS = ['#a855f7', '#ec4899', '#22d3ee', '#facc15', '#f97316']
LOGO_B64 = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMDAgMTAwIj48ZGVmcz48bGluZWFyR3JhZGllbnQgaWQ9ImciIHgxPSIwIiB5MT0iMCIgeDI9IjEiIHkyPSIxIj48c3RvcCBvZmZzZXQ9IjAiIHN0b3AtY29sb3I9IiMxOWUwYTgiLz48c3RvcCBvZmZzZXQ9IjEiIHN0b3AtY29sb3I9IiMwYjVmNzMiLz48L2xpbmVhckdyYWRpZW50PjwvZGVmcz48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgcng9IjI2IiBmaWxsPSJ1cmwoI2cpIi8+PHBhdGggZmlsbD0iI2ZmZiIgZD0iTTMyIDE5aDM2YTE1IDE1IDAgMCAxIDE1IDE1djI2YTE1IDE1IDAgMCAxLTE1IDE1SDQ0TDIzIDg3bDQtMTVhMTUgMTUgMCAwIDEtMTAtMTRWMzRhMTUgMTUgMCAwIDEgMTUtMTV6Ii8+PHBhdGggZmlsbD0ibm9uZSIgc3Ryb2tlPSIjMGI2ZTcwIiBzdHJva2Utd2lkdGg9IjcuNSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIiBkPSJNMzYgNjIgNTAgMzIgNjQgNjJNNDIgNTFoMTYiLz48L3N2Zz4="

CHAT_HTML = """
<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#202c33">
<title>AUTRO</title>
<link rel="icon" href="{{ logo }}">
<script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
<script src="https://unpkg.com/peerjs@1.5.2/dist/peerjs.min.js"></script>
<style>
:root{--bg:#0b141a;--card:#202c33;--field:#2a3942;--me:#005c4b;--other:#202c33;--accent:#00a884;--txt:#e9edef;--muted:#8696a0;}
*{margin:0;padding:0;box-sizing:border-box}
html{background:#060b0e;}
body{font-family:'Segoe UI',Tahoma,sans-serif;background:var(--bg);color:var(--txt);height:100dvh;display:flex;flex-direction:column;overflow:hidden;}
header{flex-shrink:0;background:var(--card);padding:10px 12px;display:flex;align-items:center;justify-content:space-between;gap:8px;box-shadow:0 1px 4px rgba(0,0,0,.35);z-index:2;}
header .brand{display:flex;align-items:center;gap:10px;min-width:0;}
header .brand img{width:42px;height:42px;border-radius:50%;flex-shrink:0;}
header .title{display:flex;flex-direction:column;min-width:0;}
header .title b{font-size:17px;letter-spacing:1px;}
#typing{font-size:12px;color:var(--accent);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:120px;}
header .user{display:flex;align-items:center;font-size:13px;min-width:0;}
header .user div{display:flex;align-items:center;gap:8px;min-width:0;}
header .user span{color:var(--muted);max-width:70px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
header .user img{width:34px;height:34px;border-radius:50%;background:var(--field);flex-shrink:0;}

/* تنسيق زر الغرفة الصوتية الجماعية */
#voice-btn {background:var(--accent);color:#fff;padding:8px 14px;border-radius:20px;font-family:inherit;font-size:12px;font-weight:bold;border:none;cursor:pointer;transition:all 0.3s ease;white-space:nowrap;margin-right:auto;}
#voice-btn:hover{filter:brightness(1.1);}

#chat{flex:1;overflow-y:auto;padding:14px 5%;display:flex;flex-direction:column;gap:4px;background-color:var(--bg);background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120' fill='none' stroke='white' stroke-opacity='.045' stroke-width='1.5' stroke-linecap='round'%3E%3Cpath d='M14 16h26a6 6 0 016 6v12a6 6 0 01-6 6H26l-9 8v-8h-3a6 6 0 01-6-6V22a6 6 0 016-6z'/%3E%3Ccircle cx='86' cy='30' r='11'/%3E%3Cpath d='M81 32q5 5 10 0M82 26h.1M90 26h.1M26 78l5 10 11 2-8 8 2 11-10-5-10 5 2-11-8-8 11-2zM72 80q8-12 16 0t16 0M104 62v12M98 68h12M62 8v8M58 12h8'/%3E%3C/svg%3E");}
#chat::-webkit-scrollbar{width:6px;}
#chat::-webkit-scrollbar-thumb{background:rgba(255,255,255,.15);border-radius:6px;}
.row{display:flex;width:100%;animation:pop .2s ease;}
.row.me{justify-content:flex-end;}
@keyframes pop{from{opacity:0;transform:translateY(6px);}to{opacity:1;transform:none;}}
.bubble{max-width:80%;min-width:80px;background:var(--other);padding:6px 9px 4px;border-radius:10px;border-top-right-radius:0;font-size:14.5px;line-height:1.5;position:relative;margin:2px 8px;overflow-wrap:anywhere;box-shadow:0 1px 1px rgba(0,0,0,.3);}
.bubble::before{content:'';position:absolute;top:0;right:-8px;border-top:10px solid var(--other);border-right:8px solid transparent;}
.row.me .bubble{background:var(--me);border-radius:10px;border-top-left-radius:0;}
.row.me .bubble::before{right:auto;left:-8px;border-top-color:var(--me);border-right:none;border-left:8px solid transparent;}
.bubble .name{font-size:12.5px;font-weight:700;margin-bottom:2px;}
.bubble img{display:block;max-width:100%;max-height:280px;border-radius:8px;margin-top:3px;cursor:pointer;}
.bubble audio{display:block;width:240px;max-width:100%;height:40px;margin-top:4px;color-scheme:dark;}

/* تصميم بطاقة الملفات المشتركة */
.file-card {display:flex;align-items:center;gap:10px;background:rgba(0,0,0,0.22);padding:10px;border-radius:8px;margin-top:4px;min-width:220px;}
.file-card .icon {font-size:26px;}
.file-card .info {flex:1;min-width:0;overflow:hidden;}
.file-card .filename {font-size:12.5px;font-weight:600;white-space:nowrap;text-overflow:ellipsis;overflow:hidden;direction:ltr;text-align:right;}
.file-card .download-btn {background:var(--accent);color:#fff;padding:5px 12px;border-radius:14px;text-decoration:none;font-size:11px;font-weight:bold;white-space:nowrap;}
.row.me .file-card .download-btn {background:#e9edef;color:var(--me);}

.bubble .time{font-size:10.5px;color:rgba(233,237,239,.6);direction:ltr;text-align:left;margin-top:1px;line-height:1.3;}
.time span{margin-left:4px;font-size:12px;} 

footer{flex-shrink:0;background:var(--bg);padding:8px;display:flex;gap:8px;align-items:center;}
.composer{flex:1;min-width:0;display:flex;align-items:center;background:var(--field);border-radius:26px;padding:0 6px;}
#txt{flex:1;min-width:0;background:transparent;border:none;color:var(--txt);padding:14px 12px;font-family:inherit;font-size:15px;outline:none;}
#txt::placeholder{color:var(--muted);}
footer label{width:40px;height:40px;border-radius:50%;color:var(--muted);display:grid;place-items:center;cursor:pointer;flex-shrink:0;transition:.2s;}
footer label:hover{color:var(--txt);background:rgba(255,255,255,.06);}
footer label svg{width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;}
footer button{width:50px;height:50px;border:none;border-radius:50%;background:var(--accent);color:#fff;display:flex;justify-content:center;align-items:center;cursor:pointer;flex-shrink:0;transition:transform .15s;}
footer button:active{transform:scale(.92);}
footer input[type=file]{display:none;}
#send svg{width:24px;height:24px;fill:#fff;transform:scaleX(-1);}
#rec{font-size:0;}
#rec::before{content:'';width:25px;height:25px;background:#fff;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 15a4 4 0 004-4V6a4 4 0 00-8 0v5a4 4 0 004 4zm7-4h-2a5 5 0 01-10 0H5a7 7 0 006 6.9V21h2v-3.1a7 7 0 006-6.9z'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 15a4 4 0 004-4V6a4 4 0 00-8 0v5a4 4 0 004 4zm7-4h-2a5 5 0 01-10 0H5a7 7 0 006 6.9V21h2v-3.1a7 7 0 006-6.9z'/%3E%3C/svg%3E") center/contain no-repeat;}
#rec.rec{background:#ef4444;animation:pulse 1s infinite;} @keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.7);}50%{box-shadow:0 0 0 8px rgba(239,68,68,0);}}
#rec.rec::before{width:18px;height:18px;border-radius:4px;-webkit-mask:none;mask:none;}
footer:has(#txt:placeholder-shown) #send{display:none;}
footer:has(#txt:not(:placeholder-shown)) #rec:not(.rec){display:none;}

#lightbox{position:fixed;inset:0;background:rgba(11,20,26,.97);display:none;z-index:99;justify-content:center;align-items:center;cursor:zoom-out;}
#lightbox img{max-width:96vw;max-height:94vh;border-radius:8px;}

@media (min-width:900px){
body{max-width:1000px;margin:0 auto;box-shadow:0 0 40px rgba(0,0,0,.6);}
.bubble{max-width:62%;}
header .user span{max-width:180px;}
#typing{max-width:260px;}
}
</style></head><body>
<header>
  <div class="brand"><img src="{{ logo }}" alt="AUTRO"><div class="title"><b>AUTRO</b><span id="typing"></span></div></div>
  <button id="voice-btn">🎤 دخول الصوت</button>
  <div class="user">
    <div><span>{{ name }}</span><img src="https://i.pravatar.cc/100?u={{ name }}"></div>
  </div>
</header>

<div id="chat"></div>

<footer>
  <div class="composer">
    <input id="txt" placeholder="اكتب رسالة لـ AUTRO..." autocomplete="off">
    <label for="all-files"><svg viewBox="0 0 24 24"><path d="M21 11.5l-8.8 8.8a5.5 5.5 0 01-7.8-7.8l9.2-9.2a3.7 3.7 0 015.2 5.2l-9.2 9.2a1.8 1.8 0 01-2.6-2.6l8.5-8.5"/></svg></label><input id="all-files" type="file">
    <label for="img"><svg viewBox="0 0 24 24"><path d="M4 7h3l2-3h6l2 3h3a1 1 0 011 1v11a1 1 0 01-1 1H4a1 1 0 01-1-1V8a1 1 0 011-1z"/><circle cx="12" cy="13" r="4"/></svg></label><input id="img" type="file" accept="image/*">
  </div>
  <button id="rec">🎤</button>
  <button id="send"><svg viewBox="0 0 24 24"><path d="M3 20.5v-6.2L14 12 3 9.7V3.5L22 12z"/></svg></button>
</footer>

<div id="lightbox"><img></div>

<script>
const socket=io(); const myName="{{ name }}"; const myColor="{{ color }}"; let rec, chunks=[], typing=false, tmr;

socket.on('load_messages',d=>d.forEach(add));
socket.on('new_message',add);
socket.on('typing',d=>{ 
  document.getElementById('typing').textContent = d? d.name+' يكتب الآن...' : '';
});

function add(d){
  const chat=document.getElementById('chat');
  const row=document.createElement('div'); row.className='row '+(d.name===myName?'me':'');
  let body='';
  if(d.type==='text') body=d.msg;
  if(d.type==='image') body=`<img src="${d.msg}" onclick="openImg(this.src)">`;
  if(d.type==='audio') body=`<audio controls src="${d.msg}"></audio>`;
  if(d.type==='file') {
    body=`<div class="file-card">
            <div class="icon">📄</div>
            <div class="info">
              <div class="filename" title="${d.filename}">${d.filename}</div>
            </div>
            <a href="${d.msg}" download="${d.filename}" class="download-btn">تحميل</a>
          </div>`;
  }
  let ticks = d.name===myName? '<span>✓</span>' : ''; 
  row.innerHTML=`<div class="bubble">${d.name!==myName?`<div class="name" style="color:${d.color}">${d.name}</div>`:''}${body}<div class="time">${d.time}${ticks}</div></div>`;
  chat.appendChild(row); chat.scrollTop=chat.scrollHeight;
}
function send(type,msg,filename=null){ if(!msg.trim())return; socket.emit('send_message',{type,msg,filename}); socket.emit('stop_typing');} 

document.getElementById('send').onclick=()=>{const i=document.getElementById('txt');send('text',i.value);i.value='';}
document.getElementById('txt').onkeydown=e=>{ 
  if(e.key==='Enter'){e.preventDefault();document.getElementById('send').click();}
  else{
    if(!typing){typing=true; socket.emit('typing', true);}
    clearTimeout(tmr);
    tmr=setTimeout(()=>{typing=false; socket.emit('typing', false);}, 2000); 
  }
}

document.getElementById('img').onchange=e=>{const f=e.target.files[0]; if(!f)return; const r=new FileReader(); r.onload=()=>send('image',r.result); r.readAsDataURL(f);};
document.getElementById('all-files').onchange=e=>{const f=e.target.files[0]; if(!f)return; const r=new FileReader(); r.onload=()=>send('file',r.result,f.name); r.readAsDataURL(f); e.target.value='';};

// ريكوردات الرسائل الصوتية
document.getElementById('rec').onclick=async function(){
  if(rec && rec.state==='recording'){rec.stop();this.classList.remove('rec');this.textContent='🎤';}
  else{
    if(isVoiceConnected){
      alert('الرجاء مغادرة الغرفة الصوتية أولاً لتتمكن من تسجيل رسالة صوتية!');
      return;
    }
    try {
      const s=await navigator.mediaDevices.getUserMedia({audio:true}); rec=new MediaRecorder(s); chunks=[];
      rec.ondataavailable=e=>chunks.push(e.data);
      rec.onstop=()=>{
        const b=new Blob(chunks,{type:'audio/webm'}); const r=new FileReader(); 
        r.onload=()=>send('audio',r.result); r.readAsDataURL(b);
        s.getTracks().forEach(track => track.stop()); // إغلاق التراك فور انتهاء التسجيل لحفظ الطاقة الصلاحية
      };
      rec.start(); this.classList.add('rec'); this.textContent='⏹️';
    } catch(err) {
      alert('لم نتمكن من تشغيل الميكروفون للريكورد، تأكد من الصلاحيات و فتح الرابط المباشر بـ HTTPS');
    }
  }
};

function openImg(src){document.querySelector('#lightbox img').src=src;document.getElementById('lightbox').style.display='flex';}
document.getElementById('lightbox').onclick=()=>document.getElementById('lightbox').style.display='none';

// ==========================================
// منطق الغرفة الصوتية الجماعية (WebRTC) المحسن والمصحح
// ==========================================
let myPeer=null, myStream=null, peers={}, isVoiceConnected=false;

document.getElementById('voice-btn').onclick = async function() {
  if (isVoiceConnected) {
    stopVoiceChat();
  } else {
    this.textContent = '⏳ جاري الاتصال...';
    try {
      myStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
    } catch (err) {
      alert('لا يمكن الوصول للميكروفون! يرجى فتح الرابط المباشر للموقع والسماح بالصلاحيات للمتصفح.');
      this.textContent = '🎤 دخول الصوت';
      this.style.background = '#00a884';
      this.style.color = '#fff';
      return;
    }

    myPeer = new Peer(myName + '_' + Math.random().toString(36).substr(2, 5));

    myPeer.on('open', (id) => {
      socket.emit('join_voice', id);
      this.textContent = '🛑 مغادرة الصوت';
      this.style.background = '#ef4444';
      this.style.color = '#fff';
      isVoiceConnected = true;
    });

    myPeer.on('call', call => {
      call.answer(myStream);
      const audio = document.createElement('audio');
      call.on('stream', userStream => { addAudioStream(audio, userStream); });
    });

    myPeer.on('error', (err) => {
      console.error(err);
      stopVoiceChat();
    });
  }
};

function stopVoiceChat() {
  if(myStream) {
    myStream.getTracks().forEach(track => track.stop());
    myStream = null;
  }
  if(myPeer) {
    myPeer.destroy();
    myPeer = null;
  }
  socket.emit('leave_voice');
  const btn = document.getElementById('voice-btn');
  btn.textContent = '🎤 دخول الصوت';
  btn.style.background = '#00a884';
  btn.style.color = '#fff';
  isVoiceConnected = false;
  
  document.querySelectorAll('audio.live-voice').forEach(el => el.remove());
}

socket.on('user_joined_voice', peerId => {
  if (!myStream || !myPeer) return;
  const call = myPeer.call(peerId, myStream);
  const audio = document.createElement('audio');
  call.on('stream', userStream => { addAudioStream(audio, userStream); });
  peers[peerId] = call;
});

socket.on('user_left_voice', peerId => {
  if (peers[peerId]) {
    peers[peerId].close();
    delete peers[peerId];
  }
});

function addAudioStream(audio, stream) {
  audio.srcObject = stream;
  audio.className = 'live-voice';
  audio.addEventListener('loadedmetadata', () => audio.play());
  document.body.append(audio);
  audio.style.display = 'none';
}
</script></body></html>
"""

@app.route('/', methods=['GET', 'POST'])
def login():
    if 'name' in session: return redirect(url_for('chat'))
    if request.method == 'POST':
        session['name'] = request.form.get('name') or f"User{random.randint(10,99)}"
        session['color'] = random.choice(COLORS)
        return redirect(url_for('chat'))
    return f'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="theme-color" content="#00a884"><link rel="icon" href="{LOGO_B64}">
    <title>AUTRO</title><style>*{{box-sizing:border-box;}}body{{font-family:'Segoe UI',Tahoma,sans-serif;background:linear-gradient(180deg,#00a884 0,#00a884 36%,#0b141a 36%);color:#e9edef;display:flex;justify-content:center;align-items:center;min-height:100dvh;margin:0;padding:16px;}}
    .box{{background:#202c33;padding:36px 28px;border-radius:18px;text-align:center;width:100%;max-width:360px;box-shadow:0 18px 50px rgba(0,0,0,.45);}}
    .box img{{width:96px;height:96px;border-radius:50%;box-shadow:0 8px 24px rgba(0,168,132,.35);}}
    h2{{margin:16px 0 22px;letter-spacing:3px;}}
    input,button{{width:100%;padding:14px 16px;margin:7px 0;border:none;border-radius:26px;font-family:inherit;font-size:15px;outline:none;}}
    input{{background:#2a3942;color:#e9edef;text-align:center;border:2px solid transparent;}}input:focus{{border-color:#00a884;}}input::placeholder{{color:#8696a0;}}
    button{{background:#00a884;color:#fff;font-weight:800;cursor:pointer;}}button:hover{{filter:brightness(1.1);}}</style>
    </head><body><div class="box"><img src="{LOGO_B64}" alt="AUTRO"><h2>AUTRO</h2>
    <form method="POST"><input name="name" placeholder="دخل اسمك"><button>ادخل الدردشة</button></form></div></body></html>'''

@app.route('/chat')
def chat():
    if 'name' not in session: return redirect(url_for('login'))
    return render_template_string(CHAT_HTML, name=session['name'], color=session['color'], logo=LOGO_B64)

@socketio.on('connect')
def handle_connect(): emit('load_messages', MESSAGES)

@socketio.on('send_message')
def handle_message(data):
    msg_data = {
        'name': session.get('name'),
        'color': session.get('color'),
        'type': data['type'],
        'msg': data['msg'],
        'filename': data.get('filename'),
        'time': datetime.now().strftime("%H:%M")
    }
    MESSAGES.append(msg_data)
    if len(MESSAGES) > 50: MESSAGES.pop(0)
    socketio.emit('new_message', msg_data)

@socketio.on('typing') 
def handle_typing(is_typing):
    if is_typing:
        USERS_TYPING[request.sid] = session.get('name')
        emit('typing', {'name': session.get('name')}, broadcast=True, include_self=False)
    else:
        USERS_TYPING.pop(request.sid, None)
        if not USERS_TYPING: emit('typing', False, broadcast=True)

@socketio.on('stop_typing') 
def stop_typing():
    USERS_TYPING.pop(request.sid, None)
    if not USERS_TYPING: emit('typing', False, broadcast=True)

# أحداث الغرفة الصوتية (Signaling)
@socketio.on('join_voice')
def handle_join_voice(peer_id):
    session['peer_id'] = peer_id
    emit('user_joined_voice', peer_id, broadcast=True, include_self=False)

@socketio.on('leave_voice')
def handle_leave_voice():
    peer_id = session.get('peer_id')
    if peer_id:
        emit('user_left_voice', peer_id, broadcast=True, include_self=False)
        session.pop('peer_id', None)

@socketio.on('disconnect')
def handle_disconnect():
    USERS_TYPING.pop(request.sid, None)
    if not USERS_TYPING: emit('typing', False, broadcast=True)
    
    peer_id = session.get('peer_id')
    if peer_id:
        emit('user_left_voice', peer_id, broadcast=True, include_self=False)

if __name__ == '__main__':
    socketio.run(app, debug=False, host='0.0.0.0', port=5000)
