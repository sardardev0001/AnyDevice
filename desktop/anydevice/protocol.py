"""AnyDevice v1 authenticated request/response transport."""
import base64, json, os, socket, struct, time, uuid, threading, socketserver
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
PORT=47821
MAX=8*1024*1024
REQ=b'AnyDevice/v1/request'; RES=b'AnyDevice/v1/response'
def key_from_hex(s):
    k=bytes.fromhex(s.strip())
    if len(k)!=32: raise ValueError('Expected 64 hexadecimal characters')
    return k

def seal(key,obj,aad):
    n=os.urandom(12); return n+AESGCM(key).encrypt(n,json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode(),aad)
def unseal(key,b,aad):
    if len(b)<28: raise ValueError('Invalid packet')
    obj=json.loads(AESGCM(key).decrypt(b[:12],b[12:],aad))
    if not isinstance(obj,dict): raise ValueError('Invalid object')
    return obj
def exact(s,n):
    b=bytearray()
    while len(b)<n:
        c=s.recv(n-len(b))
        if not c: raise EOFError('Connection closed')
        b.extend(c)
    return bytes(b)
def read(s):
    n=struct.unpack('!I',exact(s,4))[0]
    if not 28<=n<=MAX: raise ValueError('Invalid size')
    return exact(s,n)
def write(s,b):
    if len(b)>MAX: raise ValueError('Packet too large')
    s.sendall(struct.pack('!I',len(b))+b)
class Replay:
    def __init__(self): self.seen={}; self.lock=threading.Lock()
    def check(self,q):
        now=int(time.time()); stamp=q['ts']; rid=q['id']
        if type(stamp)!=int or abs(now-stamp)>60 or not isinstance(rid,str) or len(rid)!=36: raise ValueError('Expired or invalid request')
        with self.lock:
            self.seen={k:v for k,v in self.seen.items() if v>=now-120}
            if rid in self.seen or len(self.seen)>=10000: raise ValueError('Replay or limit')
            self.seen[rid]=now

def call(host,key,op,session='',**data):
    q=dict(id=str(uuid.uuid4()),ts=int(time.time()),op=op,session=session,**data)
    with socket.create_connection((host,PORT),timeout=5) as s:
        s.settimeout(8); write(s,seal(key,q,REQ)); r=unseal(key,read(s),RES)
    if r.get('id')!=q['id']: raise ValueError('Response mismatch')
    if not r.get('ok'): raise RuntimeError(r.get('error','Request rejected'))
    return r
class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True
    def __init__(self,host,port,key,dispatch):
        self.key=key; self.dispatch=dispatch; self.replay=Replay(); self.slots=threading.BoundedSemaphore(8)
        super().__init__((host,port),Handler)
    def process_request(self,request,address):
        if not self.slots.acquire(False): self.shutdown_request(request); return
        try: super().process_request(request,address)
        except Exception: self.slots.release(); raise
    def process_request_thread(self,*a):
        try: super().process_request_thread(*a)
        finally: self.slots.release()
class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            s=self.request; s.settimeout(5); srv=self.server
            q=unseal(srv.key,read(s),REQ); srv.replay.check(q)
            try: r={'ok':True,**srv.dispatch(q,self.client_address[0])}
            except Exception as e: r={'ok':False,'error':str(e)[:200]}
            r['id']=q['id']; write(s,seal(srv.key,r,RES))
        except Exception: pass
