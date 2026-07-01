from flask import Flask, render_template_string, request, session, redirect, url_for
from flask_socketio import SocketIO, emit
from datetime import datetime
import random

app = Flask(__name__)
app.secret_key = 'autro_123'
socketio = SocketIO(app, cors_allowed_origins="*", max_http_buffer_size=5e6)

MESSAGES = []
COLORS = ['#a855f7', '#ec4899', '#22d3ee', '#facc15', '#f97316']
LOGO_B64 = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD..." 

CHAT_HTML = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
    <title>AUTRO CHAT</title>
    <script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
    <style>
        :root {
            --bg: #09090e;
            --card: #13131a;
            --me: linear-gradient(135deg, #7c3aed, #4f46e5);
            --other: #1e1e2f;
            --txt: #f3f4f6;
            --accent: #a855f7;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: var(--bg); color: var(--txt); height: 100dvh; display: flex; flex-direction: column; overflow: hidden; }
        
        header { 
            flex-shrink: 0; background: var(--card); padding: 14px 20px; 
            display: flex; align-items: center; justify-content: space-between; 
            border-bottom: 1px solid #222235; box-shadow: 0 4px 20px rgba(0,0,0,0.3); 
        }
        .brand { display: flex; align-items: center; gap: 12px; font-weight: 800; font-size: 20px; letter-spacing: 1.5px; color: #fff; }
        .brand img { width: 38px; height: 38px; border-radius: 50%; border: 2px solid var(--accent); box-shadow: 0 0 10px rgba(124,58,237,0.5); }
        .user { display: flex; align-items: center; gap: 10px; font-size: 15px; background: rgba(255,255,255,0.05); padding: 6px 12px; border-radius: 20px; }
        .user img { width: 28px; height: 28px; border-radius: 50%; border: 1px solid #444; }

        #chat { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 12px; background: radial-gradient(circle at top, #141425 0%, var(--bg) 70%); }
        .row { display: flex; width: 100%; justify-content: flex-start; animation: fadeIn 0.3s ease; }
        .row.me { justify-content: flex-end; }
        
        .bubble { 
            max-width: 75%; background: var(--other); padding: 10px 16px; 
            border-radius: 18px 18px 18px 4px; font-size: 15px; line-height: 1.5; 
            box-shadow: 0 2px 10px rgba(0,0,0,0.2); position: relative; 
        }
        .row.me .bubble { background: var(--me); color: #fff; border-radius: 18px 18px 4px 18px; }
        .bubble .name { font-size: 12px; font-weight: 700; margin-bottom: 4px; display: block; }
        .bubble img { max-width: 100%; max-height: 250px; border-radius: 12px; margin-top: 8px; display: block; transition: transform 0.2s; }
        .bubble img:hover { transform: scale(1.02); cursor: pointer; }
        .bubble audio { width: 240px; margin-top: 8px; display: block; border-radius: 8px; }
        .bubble .time { font-size: 10px; opacity: 0.6; text-align: left; margin-top: 6px; }
        .row.me .bubble .time { text-align: right; }

        footer { 
            flex-shrink: 0; background: var(--card); padding: 14px 20px; 
            display: flex; gap: 10px; align-items: center; 
            border-top: 1px solid #222235; box-shadow: 0 -4px 20px rgba(0,0,0,0.3); 
        }
        .input-container { flex: 1; position: relative; display: flex; align-items: center; background: #1b1b2a; border: 1px solid #2d2d44; border-radius: 24px; padding: 2px 8px; }
        footer input[type=text] { flex: 1; background: transparent; border: none; color: var(--txt); padding: 12px; font-size: 15px; outline: none; }
        footer label, footer button { 
            width: 42px; height: 42px; border: none; border-radius: 50%; 
            background: rgba(255,255,255,0.05); color: #fff; font-size: 18px; 
            display: grid; place-items: center; cursor: pointer; flex-shrink: 0; transition: all 0.2s; 
        }
        footer label:hover, footer button:hover { background: rgba(255,255,255,0.1); transform: translateY(-2px); }
        footer button#send { background: var(--me); box-shadow: 0 4px 12px rgba(124,58,237,0.3); }
        footer button#send:hover { opacity: 0.9; }
        footer input[type=file] { display: none; }
        
        #rec.rec { background: #ef4444 !important; animation: pulse 1.2s infinite; } 
        @keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(239,68,68,0.5); } 70% { box-shadow: 0 0 0 10px rgba(239,68,68,0); } 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0); } }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

        #lightbox { position: fixed; inset: 0; background: rgba(5,5,10,0.95); display: none; z-index: 99; justify-content: center; align-items: center; backdrop-filter: blur(8px); }
        #lightbox img { max-width: 90vw; max-height: 85vh; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }
    </style>
</head>
<body>
<header>
  <div class="brand"><img src="{{ logo }}"> AUTRO</div>
  <div class="user"><span>{{ name }}</span><img src="https://i.pravatar.cc/100?u={{ name }}"></div>
</header>

<div id="chat"></div>

<footer>
  <label for="img">📷</label>
  <input id="img" type="file" accept="image/*">
  <div class="input-container">
      <input id="txt" placeholder="اكتب رسالة لـ AUTRO..." autocomplete="off">
  </div>
  <button id="rec">🎤</button>
  <button id="send">➤</button>
</footer>

<div id="lightbox"><img src=""></div>

<script>
const socket = io(); 
const myName = "{{ name }}"; 
const myColor = "{{ color }}";
let rec, chunks = [];

socket.on('load_messages', d => {
    document.getElementById('chat').innerHTML = '';
    d.forEach(add);
});
socket.on('new_message', add);

function add(d){
  const chat = document.getElementById('chat');
  const isMe = d.name === myName;
  const row = document.createElement('div'); 
  row.className = 'row ' + (isMe ? 'me' : '');
  
  let body = '';
  if(d.type === 'text') body = d.msg;
  if(d.type === 'image') body = `<img src="${d.msg}" onclick="openImg(this.src)">`;
  if(d.type === 'audio') body = `<audio controls src="${d.msg}"></audio>`;
  
  row.innerHTML = `
    <div class="bubble">
      ${!isMe ? `<span class="name" style="color:${d.color}">${d.name}</span>` : ''}
      ${body}
      <div class="time">${d.time}</div>
    </div>`;
    
  chat.appendChild(row); 
  chat.scrollTop = chat.scrollHeight;
}

function send(type, msg){ 
  if(!msg || !msg.trim()) return; 
  socket.emit('send_message', {type, msg}); 
}

document.getElementById('send').onclick = () => {
  const i = document.getElementById('txt'); 
  send('text', i.value); 
  i.value = '';
}
document.getElementById('txt').onkeydown = e => { 
  if(e.key === 'Enter') { e.preventDefault(); document.getElementById('send').click(); } 
}

document.getElementById('img').onchange = e => {
  const f = e.target.files[0]; 
  if(!f) return; 
  const r = new FileReader(); 
  r.onload = () => send('image', r.result); 
  r.readAsDataURL(f);
};

document.getElementById('rec').onclick = async function(){
  if(rec && rec.state === 'recording'){
    rec.stop();
    this.classList.remove('rec');
    this.textContent = '🎤';
  } else {
    try {
      const s = await navigator.mediaDevices.getUserMedia({audio: true}); 
      rec = new MediaRecorder(s); 
      chunks = [];
      rec.ondataavailable = e => chunks.push(e.data);
      rec.onstop = () => {
        const b = new Blob(chunks, {type: 'audio/webm'}); 
        const r = new FileReader(); 
        r.onload = () => send('audio', r.result); 
        r.readAsDataURL(b);
      };
      rec.start(); 
      this.classList.add('rec'); 
      this.textContent = '⏹️';
    } catch(err) {
      alert("يرجى السماح بالوصول للميكروفون للتسجيل.");
    }
  }
};

function openImg(src){ document.querySelector('#lightbox img').src = src; document.getElementById('lightbox').style.display = 'flex'; }
document.getElementById('lightbox').onclick = () => document.getElementById('lightbox').style.display = 'none';
</script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def login():
    if 'name' in session: 
        return redirect(url_for('chat'))
    if request.method == 'POST':
        session['name'] = request.form.get('name') or f"مستخدم_{random.randint(10,99)}"
        session['color'] = random.choice(COLORS)
        return redirect(url_for('chat'))
        
    return f'''<!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>تسجيل الدخول | AUTRO</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, sans-serif; background: #09090e; color: #eee; display: flex; justify-content: center; align-items: center; height: 100dvh; margin: 0; }}
            .box {{ background: #13131a; padding: 40px 30px; border-radius: 24px; text-align: center; width: 90%; max-width: 360px; border: 1px solid #222235; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }}
            .box img {{ width: 70px; height: 70px; border-radius: 50%; border: 2px solid #7c3aed; margin-bottom: 15px; }}
            h2 {{ margin-bottom: 20px; font-weight: 800; letter-spacing: 1px; }}
            input {{ width: 100%; padding: 14px; margin: 10px 0; border: 1px solid #2d2d44; background: #1b1b2a; color: #fff; border-radius: 24px; font-size: 15px; text-align: center; outline: none; box-sizing: border-box; }}
            input:focus {{ border-color: #7c3aed; }}
            button {{ width: 100%; padding: 14px; margin-top: 10px; border: none; border-radius: 24px; font-size: 16px; background: linear-gradient(135deg, #7c3aed, #4f46e5); color: #fff; font-weight: 700; cursor: pointer; transition: opacity 0.2s; }}
            button:hover {{ opacity: 0.9; }}
        </style>
    </head>
    <body>
        <div class="box">
            <img src="{LOGO_B64}">
            <h2>AUTRO CHAT</h2>
            <form method="POST">
                <input name="name" placeholder="أدخل اسمك المستعار..." required autocomplete="off">
                <button>ابدأ الدردشة الآن</button>
            </form>
        </div>
    </body>
    </html>'''

@app.route('/chat')
def chat():
    if 'name' not in session: 
        return redirect(url_for('login'))
    return render_template_string(CHAT_HTML, name=session['name'], color=session['color'], logo=LOGO_B64)

@socketio.on('connect')
def handle_connect(): 
    emit('load_messages', MESSAGES)

@socketio.on('send_message')
def handle_message(data):
    if not data.get('msg'): return
    msg_data = {
        'name': session.get('name'),
        'color': session.get('color'),
        'type': data['type'],
        'msg': data['msg'],
        'time': datetime.now().strftime("%H:%M")
    }
    MESSAGES.append(msg_data)
    if len(MESSAGES) > 50: 
        MESSAGES.pop(0)
    socketio.emit('new_message', msg_data)

if __name__ == '__main__':
    socketio.run(app, debug=False, host='0.0.0.0', port=5000)
