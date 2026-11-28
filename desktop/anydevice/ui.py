import base64, io, ipaddress, os, socket, threading, time
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtCore import Qt, QObject, Signal, QTimer
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QFrame,QSizePolicy,QGraphicsDropShadowEffect,QMessageBox,QInputDialog)
from .protocol import Server,PORT,call,key_from_hex
from .session import Gate
from .bluetooth import pair,paired_devices

def ipv4():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9)); return s.getsockname()[0]
    except OSError: return '127.0.0.1'
class Bus(QObject):
    request=Signal(str,str); result=Signal(object,object); frame=Signal(bytes); status=Signal(str)
class Screen(QLabel):
    event=Signal(dict)
    def __init__(self):
        super().__init__('Remote screen · not connected'); self.setAlignment(Qt.AlignCenter); self.setMinimumSize(480,280); self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored); self.setFocusPolicy(Qt.StrongFocus); self.setObjectName('screen'); self.image=None; self.down=None
    def show_frame(self,b):
        p=QPixmap(); p.loadFromData(b); self.image=p; self.fit()
    def fit(self):
        if self.image and not self.image.isNull(): self.setPixmap(self.image.scaled(self.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def resizeEvent(self,e): super().resizeEvent(e); self.fit()
    def coords(self,e):
        p=self.pixmap()
        if not p or p.isNull(): return None
        x=(e.position().x()-(self.width()-p.width())/2)/p.width(); y=(e.position().y()-(self.height()-p.height())/2)/p.height()
        return (x,y) if 0<=x<=1 and 0<=y<=1 else None
    def mousePressEvent(self,e): self.setFocus(); self.down=self.coords(e)
    def mouseReleaseEvent(self,e):
        a=self.down; b=self.coords(e); self.down=None
        if a and b:
            if abs(a[0]-b[0])+abs(a[1]-b[1])>.03: self.event.emit(dict(kind='swipe',x=a[0],y=a[1],x2=b[0],y2=b[1]))
            else: self.event.emit(dict(kind='right' if e.button()==Qt.RightButton else 'tap',x=b[0],y=b[1]))
    def keyPressEvent(self,e):
        names={Qt.Key_Backspace:'backspace',Qt.Key_Return:'enter',Qt.Key_Enter:'enter',Qt.Key_Tab:'tab',Qt.Key_Escape:'esc',Qt.Key_Left:'left',Qt.Key_Right:'right',Qt.Key_Up:'up',Qt.Key_Down:'down',Qt.Key_Delete:'delete'}
        if e.key() in names: self.event.emit(dict(kind='key',value=names[e.key()]))
        elif e.text() and e.text().isprintable(): self.event.emit(dict(kind='text',value=e.text()))
    def wheelEvent(self,e): self.event.emit(dict(kind='scroll',dy=1 if e.angleDelta().y()>0 else -1))
class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('AnyDevice · Nearby workspace'); self.resize(1060,780); self.gate=Gate(); self.bus=Bus(); self.pool=ThreadPoolExecutor(max_workers=4); self.inputs=ThreadPoolExecutor(max_workers=1); self.server=None; self.remote=None; self.view_generation=0; self.dark=False; self.capture_lock=threading.Lock(); self.input_lock=threading.Lock(); self.bus.request.connect(self.prompt); self.bus.result.connect(self.done); self.bus.frame.connect(self.paint_frame); self.bus.status.connect(self.status.setText if hasattr(self,'status') else lambda s:self.status.setText(s))
        root=QWidget(); self.setCentralWidget(root); self.layout=QVBoxLayout(root); self.layout.setContentsMargins(28,24,28,24); self.layout.setSpacing(16)
        header=QHBoxLayout(); title=QLabel('AnyDevice'); title.setObjectName('title'); header.addWidget(title); header.addStretch(); self.btn(header,'Light / Dark',self.theme); self.layout.addLayout(header)
        sub=QLabel('NEARBY WORKSPACE  •  PRIVATE BY DESIGN'); sub.setObjectName('sub'); self.layout.addWidget(sub)
        row=QHBoxLayout(); self.layout.addLayout(row); local=self.card(row,'01  This device'); remote=self.card(row,'02  Nearby device')
        self.local=QLineEdit(ipv4()); self.local.setPlaceholderText('Local IPv4'); local.addWidget(QLabel('Local IPv4 (LAN or hotspot)')); local.addWidget(self.local)
        self.key=QLineEdit(os.urandom(32).hex()); self.key.setEchoMode(QLineEdit.PasswordEchoOnEdit); local.addWidget(QLabel('Pair key • copy only to your own device')); local.addWidget(self.key)
        x=QHBoxLayout(); self.btn(x,'Copy key',lambda: QApplication.clipboard().setText(self.key.text())); self.btn(x,'New key',self.new_key); local.addLayout(x)
        self.btn(local,'Start receiving',self.start_host); self.btn(local,'Stop receiving / revoke',self.stop_host)
        self.peer=QLineEdit(); self.peer.setPlaceholderText('Remote IPv4'); remote.addWidget(QLabel('Remote device address')); remote.addWidget(self.peer)
        self.btn(remote,'Pair via Bluetooth',self.bt); self.btn(remote,'Request control',self.connect_remote); self.btn(remote,'Disconnect',self.disconnect_remote)
        self.status=QLabel('Offline · select a connection to begin'); self.status.setWordWrap(True); self.layout.addWidget(self.status)
        viewer=self.card(self.layout,'03  Live screen'); self.screen=Screen(); viewer.addWidget(self.screen,1); self.screen.event.connect(self.send_input)
        actions=QHBoxLayout(); viewer.addLayout(actions)
        for name,kind in [('Back','back'),('Home','home'),('Recents','recents')]: self.btn(actions,name,lambda k=kind:self.send_input({'kind':k}))
        self.theme(False); self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1000)
    def card(self,parent,title):
        f=QFrame(); f.setObjectName('clay'); l=QVBoxLayout(f); l.setContentsMargins(18,16,18,18); l.setSpacing(9); t=QLabel(title); t.setObjectName('section'); l.addWidget(t); parent.addWidget(f,1); shadow=QGraphicsDropShadowEffect(f); shadow.setBlurRadius(28); shadow.setOffset(5,8); shadow.setColor(QColor(75,67,110,65)); f.setGraphicsEffect(shadow); return l
    def btn(self,layout,text,fn):
        b=QPushButton(text); b.setCursor(Qt.PointingHandCursor); b.clicked.connect(lambda checked=False:fn()); layout.addWidget(b); return b
    def theme(self,toggle=True):
        if toggle:self.dark=not self.dark
        bg,card,ink,muted,accent,field=('#202237','#2f314a','#f2efff','#b8b6da','#7772c7','#25273b') if self.dark else ('#eae8f7','#f8f6ff','#302b54','#686184','#8074d8','#e9e5f7')
        self.setStyleSheet(f'''QWidget{{background:{bg};color:{ink};font-family:'Segoe UI';font-size:14px;}} QFrame#clay{{background:{card};border:1px solid {field};border-radius:25px;}} QFrame#clay QLabel{{background:transparent;}} QLabel#title{{font-size:34px;font-weight:800;}} QLabel#sub{{color:{muted};font-size:12px;font-weight:700;}} QLabel#section{{font-size:17px;font-weight:700;}} QLineEdit{{background:{field};border:1px solid {muted};border-radius:12px;padding:10px;}} QPushButton{{background:{accent};color:white;border:1px solid #aaa1ed;border-bottom:4px solid #514899;border-radius:15px;padding:9px;font-weight:600;}} QPushButton:pressed{{border-bottom:1px solid #514899;}} QLabel#screen{{background:#171a2b;color:#dbd8ff;border-radius:20px;}}''')
    def run(self,fn,callback,pool=None):
        future=(pool or self.pool).submit(fn)
        def finish(f):
            try: self.bus.result.emit(callback,(f.result(),None))
            except Exception as e: self.bus.result.emit(callback,(None,e))
        future.add_done_callback(finish)
    def done(self,fn,pair): fn(*pair)
    def new_key(self):
        self.disconnect_remote(); self.stop_host(); self.key.setText(os.urandom(32).hex())
    def start_host(self):
        try:
            if self.server: raise ValueError('Already receiving')
            addr=str(ipaddress.IPv4Address(self.local.text().strip())); key=key_from_hex(self.key.text()); self.server=Server(addr,PORT,key,self.dispatch); threading.Thread(target=self.server.serve_forever,daemon=True).start(); self.status.setText('Ready · incoming sessions require your approval')
        except Exception as e: self.status.setText(str(e))
    def stop_host(self):
        self.gate.clear(); srv=self.server; self.server=None
        if srv: threading.Thread(target=lambda:(srv.shutdown(),srv.server_close()),daemon=True).start()
        self.status.setText('Receiving stopped · permissions revoked')
    def prompt(self,token,peer):
        allow=QMessageBox.question(self,'Incoming request',f'Allow {peer} to view and control your screen?')==QMessageBox.Yes
        if self.gate.decide(token,allow): self.status.setText('Screen sharing approved' if allow else 'Request denied')
    def dispatch(self,q,peer):
        op=q['op']; t=q.get('session','')
        if op=='request':
            t=self.gate.request(peer); self.bus.request.emit(t,peer); return {'session':t,'state':'pending'}
        if op=='status': return {'state':self.gate.check(t,peer)}
        if op=='end': self.gate.check(t,peer); self.gate.clear(); self.bus.status.emit('Remote disconnected'); return {}
        self.gate.check(t,peer,True)
        if op=='frame':
            import mss
            from PIL import Image
            with self.capture_lock, mss.mss() as m:
                shot=m.grab(m.monitors[1]); im=Image.frombytes('RGB',shot.size,shot.rgb); im.thumbnail((1280,720)); out=io.BytesIO(); im.save(out,format='JPEG',quality=65)
            return {'jpeg':base64.b64encode(out.getvalue()).decode()}
        if op=='input':
            with self.input_lock: self.gate.check(t,peer,True); self.apply(q)
            return {}
        raise ValueError('Unknown operation')
    def apply(self,q):
        import mss
        from pynput import mouse,keyboard
        k=q.get('kind'); m=mouse.Controller(); kb=keyboard.Controller()
        def pos(x,y):
            x=float(x); y=float(y)
            if not 0<=x<=1 or not 0<=y<=1: raise ValueError('Invalid coordinates')
            with mss.mss() as cap: a=cap.monitors[1]; return (a['left']+round(x*(a['width']-1)),a['top']+round(y*(a['height']-1)))
        if k in ('tap','right','swipe'):
            m.position=pos(q['x'],q['y'])
            if k=='swipe':
                dest=pos(q['x2'],q['y2']); m.press(mouse.Button.left)
                try: m.position=dest
                finally: m.release(mouse.Button.left)
            else: m.click(mouse.Button.right if k=='right' else mouse.Button.left)
        elif k=='text': kb.type(str(q['value'])[:128])
        elif k=='key':
            key=getattr(keyboard.Key,q['value'],None)
            if q['value'] not in ('backspace','enter','tab','esc','left','right','up','down','delete') or not key: raise ValueError('Unsupported key')
            kb.press(key); kb.release(key)
        elif k=='scroll': m.scroll(0,max(-5,min(5,int(q['dy']))))
        else: raise ValueError('Unsupported input')
    def bt(self):
        try: devices=paired_devices()
        except Exception: devices=[]
        names=[f'{n} ({a})' for n,a in devices]
        if names:
            name,ok=QInputDialog.getItem(self,'Paired Bluetooth devices','Android device',names,0,False); mac=devices[names.index(name)][1] if ok else ''
        else: mac,ok=QInputDialog.getText(self,'Bluetooth','Paired Android Bluetooth MAC address')
        if not ok or not mac:return
        code,ok=QInputDialog.getText(self,'Pairing code','Six digits displayed by Android')
        if not ok:return
        local=self.local.text().strip(); self.status.setText('Bluetooth pairing in progress…')
        def finished(r,e):
            if e:self.status.setText(str(e)); return
            self.disconnect_remote(); self.stop_host(); self.key.setText(r['key']); self.peer.setText(r['ip']); self.status.setText('Paired · start receiving or request control')
        self.run(lambda:pair(mac,local,code),finished)
    def connect_remote(self):
        if self.remote or getattr(self,'connecting',False):return
        try: host=str(ipaddress.IPv4Address(self.peer.text().strip())); key=key_from_hex(self.key.text())
        except Exception as e:self.status.setText(str(e)); return
        self.connecting=True; self.view_generation+=1; g=self.view_generation
        self.status.setText('Waiting for remote approval…')
        def work():
            r=call(host,key,'request'); t=r['session']
            try:
                for _ in range(45):
                    if g!=self.view_generation:raise RuntimeError('Cancelled')
                    s=call(host,key,'status',t)['state']
                    if s=='active':return (host,key,t)
                    if s!='pending':break
                    time.sleep(1)
                raise RuntimeError('Request denied or expired')
            except Exception:
                try:call(host,key,'end',t)
                except Exception:pass
                raise
        def finished(r,e):
            self.connecting=False
            if g!=self.view_generation:
                if r:self.run(lambda:call(r[0],r[1],'end',r[2]),lambda *_:None)
                return
            if e:self.status.setText(str(e)); return
            self.remote=r; self.status.setText('Connected · live remote screen'); self.run(lambda:self.frames(g,r),lambda _,e:self.lost(g,e))
        self.run(work,finished)
    def frames(self,g,r):
        while g==self.view_generation:
            f=call(r[0],r[1],'frame',r[2]); self.bus.frame.emit(base64.b64decode(f['jpeg'])); time.sleep(.09)
    def paint_frame(self,b):
        if self.remote:self.screen.show_frame(b)
    def lost(self,g,e):
        if g==self.view_generation and e:self.disconnect_remote(); self.status.setText(str(e))
    def send_input(self,data):
        r=self.remote
        if r:self.run(lambda:call(r[0],r[1],'input',r[2],**data) if self.remote is r else None,lambda _,e:self.status.setText(str(e)) if e else None,self.inputs)
    def disconnect_remote(self):
        self.view_generation+=1; r=self.remote; self.remote=None; self.screen.image=None; self.screen.clear(); self.screen.setText('Remote screen · not connected'); self.status.setText('Disconnected')
        if r:self.run(lambda:call(r[0],r[1],'end',r[2]),lambda *_:None)
    def tick(self):
        with self.gate.lock:self.gate.expire()
    def closeEvent(self,e): self.disconnect_remote(); self.stop_host(); self.pool.shutdown(wait=False,cancel_futures=True); self.inputs.shutdown(wait=False,cancel_futures=True); super().closeEvent(e)
def main():
    app=QApplication([]); win=Window(); win.show(); return app.exec()
