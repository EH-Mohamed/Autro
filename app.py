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
LOGO_B64 = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD..." 

CHAT_HTML = """
<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AUTRO</title>
<script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
<script src="https://unpkg.com/peerjs@1.5.2/dist/peerjs.min.js"></script>
<style>
:root{--bg:#0a0a0f;--card:#1a1a24;--me:#7c3aed;--other:#2a2a36;--txt:#e5e7eb;}
*{margin:0;padding:0;box-sizing:border-box}body{font-family:'Segoe UI',sans-serif;background:var(--bg);color:var(--txt);height:100dvh;display:flex;flex-direction:column;}
header{flex-shrink:0;background:var(--card);padding:12px 16px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #333;}
header.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;}
header.brand img{width:34px;height:34px;border-radius:50%;border:2px solid var(--me);}
header.user{display:flex;align-items:center;gap:8px;font-size:14px;flex-direction:column;align-items:flex-end;}
header.user span{font-size:12px;color:#aaa;} 

/* تنسيق زر الغرفة الصوتية الجماعية */
#voice-btn {background:#22d3ee;color:#111;padding:6px 12px;border-radius:20px;font-size:12px;font-weight:bold;border:none;cursor:pointer;transition:all 0.3s ease;}

#chat{flex:1;overflow-y:auto;padding:12px;display:flex;flex-direction:column;gap:8px;}
.row{display:flex;width:100%;}
.row.me{justify-content:flex-end;}
.bubble{max-width:78%;background:var(--other);padding:8px 12px;border-radius:16px 16px 4px 16px;font-size:14px;position:relative;}
.row.me.bubble{background:var(--me);border-radius:16px 16px 16px 4px;}
.bubble.name{font-size:11px;font-weight:700;margin-bottom:3px;opacity:.9;}
.bubble img{max-width:200px;max-height:200px;border-radius:12px;margin-top:5px;cursor:pointer;}
.bubble audio{width:200px;margin-top:5px;}

/* تصميم بطاقة الملفات المشتركة */
.file-card {display:flex;align-items:center;gap:10px;background:rgba(0,0,0,0.2);padding:10px;border-radius:10px;margin-top:5px;min-width:200px;}
.file-card .icon {font-size:24px;}
.file-card .info {flex:1;overflow:hidden;}
.file-card .filename {font-size:12px;font-weight:600;white-space:nowrap;text-overflow:ellipsis;overflow:hidden;direction:ltr;text-align:right;}
.file-card .download-btn {background:#fff;color:#111;padding:4px 8px;border-radius:12px;text-decoration:none;font-size:11px;font-weight:bold;}
.row.me .file-card .download-btn {background:#1a1a24;color:#fff;}

.bubble.time{font-size:10px;opacity:.7;text-align:left;margin-top:3px;}
.time span{margin-left:3px;} 

footer{flex-shrink:0;background:var(--card);padding:10px;display:flex;gap:8px;align-items:center;border-top:1px solid #333;}
footer input{flex:1;background:#2a2a36;border:1px solid #333;color:var(--txt);border-radius:20px;padding:12px 16px;font-size:15px;outline:none;}
footer button,footer label{width:44px;height:44px;border:none;border-radius:50%;background:var(--me);color:#fff;font-size:18px;display:grid;place-items:center;cursor:pointer;}
footer input[type=file]{display:none;}
#rec.rec{animation:pulse 1s infinite;} @keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.7);}50%{box-shadow:0 0 0 8px rgba(239,68,68,0);}}

#lightbox{position:fixed;inset:0;background:rgba(0,0,0,.95);display:none;z-index:99;justify-content:center;align-items:center;}
#lightbox img{max-width:98vw;max-height:98vh;border-radius:12px;}
</style></head><body>
<header>
  <div class="brand"><img src="{{ logo }}"> AUTRO</div>
  <button id="voice-btn">🎤 دخول الصوت</button>
  <div class="user">
    <span id="typing"></span> 
    <div><span>{{ name }}</span><img src="https://i.pravatar.cc/100?u={{ name }}" style="width:32px;height:32px;border-radius:50%;margin-right:5px;"></div>
  </div>
</header>

<div id="chat"></div>

<footer>
  <label for="img">📷</label><input id="img" type="file" accept="image/*">
  <label for="all-files" style="background:#4b5563;">📁</label><input id="all-files" type="file">
  <input id="txt" placeholder="اكتب رسالة لـ AUTRO...">
  <button id="rec">🎤</button>
  <button id="send">➤</button>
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
      this.style.background = '#22d3ee';
      this.style.color = '#111';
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
  btn.style.background = '#22d3ee';
  btn.style.color = '#111';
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
    <title>AUTRO</title><style>body{{font-family:Tahoma;background:#0a0a0f;color:#eee;display:flex;justify-content:center;align-items:center;height:100dvh;margin:0;}}
 .box{{background:#1a1a24;padding:30px;border-radius:16px;text-align:center;width:90%;max-width:320px;border:1px solid #333;}}
  .box img{{width:60px;border-radius:50%;margin-bottom:10px;}}
    input,button{{width:100%;padding:12px;margin:8px 0;border:none;border-radius:20px;font-size:15px;}}button{{background:#7c3aed;color:#fff;font-weight:800;}}</style>
    </head><body><div class="box"><img src="{LOGO_B64}"><h2>AUTRO</h2>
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

