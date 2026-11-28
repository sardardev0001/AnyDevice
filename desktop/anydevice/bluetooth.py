"""Windows RFCOMM client: OS-paired Android, authenticated encrypted Bluetooth link."""
import ctypes as C, struct, uuid, json, re, socket, subprocess, sys
SERVICE=uuid.UUID('a3079e00-5a34-4b9a-a996-1cbba051d821')
def paired_devices():
    cmd="Get-PnpDevice -Class Bluetooth -PresentOnly | Where-Object {$_.InstanceId -match '^BTHENUM\\\\DEV_[0-9A-Fa-f]{12}$'} | Select-Object FriendlyName,InstanceId | ConvertTo-Json -Compress"
    raw=subprocess.check_output(['powershell.exe','-NoProfile','-Command',cmd],timeout=10).decode('utf-8',errors='replace').strip()
    if not raw: return []
    obj=json.loads(raw); obj=obj if isinstance(obj,list) else [obj]
    return [(x['FriendlyName'],x['InstanceId'].split('_')[-1]) for x in obj]
def pair(mac,local_ip,code):
    if sys.platform!='win32': raise RuntimeError('RFCOMM requires Windows')
    mac=re.sub('[:-]','',mac.strip()); address=int(mac,16)
    if len(mac)!=12 or not re.fullmatch(r'\d{6}',code): raise ValueError('Invalid MAC or six-digit code')
    w=C.WinDLL('ws2_32'); S=C.c_size_t
    w.socket.argtypes=[C.c_int]*3; w.socket.restype=S
    w.connect.argtypes=[S,C.c_void_p,C.c_int]; w.closesocket.argtypes=[S]
    w.setsockopt.argtypes=[S,C.c_int,C.c_int,C.c_void_p,C.c_int]
    for name in ('send','recv'):
        f=getattr(w,name); f.argtypes=[S,C.c_void_p,C.c_int,C.c_int]; f.restype=C.c_int
    # Python socket module has initialized Winsock.
    s=w.socket(32,1,3)
    if s==S(-1).value: raise OSError(w.WSAGetLastError())
    def opt(level,n,v):
        val=C.c_int(v)
        if w.setsockopt(s,level,C.c_int(n),C.byref(val),4)!=0: raise OSError(w.WSAGetLastError())
    def send(b):
        while b:
            n=w.send(s,b,len(b),0)
            if n<=0: raise OSError('Bluetooth send failed')
            b=b[n:]
    def read(n):
        b=b''
        while len(b)<n:
            buf=C.create_string_buffer(n-len(b)); got=w.recv(s,buf,len(buf),0)
            if got<=0: raise OSError('Bluetooth receive failed')
            b+=buf.raw[:got]
        return b
    try:
        opt(3,0x80000001,1); opt(3,0x00000002,1) # authenticate, encrypt
        opt(0xffff,0x1005,15000); opt(0xffff,0x1006,15000)
        addr=struct.pack('<HQ16sI',32,address,SERVICE.bytes_le,0)
        if w.connect(s,addr,len(addr))!=0: raise OSError(w.WSAGetLastError())
        b=json.dumps({'ip':local_ip,'code':code}).encode(); send(struct.pack('!I',len(b))+b)
        n=struct.unpack('!I',read(4))[0]
        if not 1<=n<=2048: raise ValueError('Invalid pairing response')
        r=json.loads(read(n));
        if not r.get('ok'): raise ValueError('Pairing declined or code incorrect')
        return r
    finally: w.closesocket(s)
