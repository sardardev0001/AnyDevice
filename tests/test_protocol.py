import sys, os, socket, threading, time, uuid, json, subprocess, shutil
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'desktop'))
from anydevice import protocol as p
from anydevice.session import Gate
KEY=bytes(range(32))
def test_roundtrip():
    q={'value':'سلام','n':42}; assert p.unseal(KEY,p.seal(KEY,q,p.REQ),p.REQ)==q
@pytest.mark.parametrize('change',['key','aad','cipher'])
def test_reject_tamper(change):
    b=p.seal(KEY,{'a':1},p.REQ)
    with pytest.raises(Exception): p.unseal(os.urandom(32) if change=='key' else KEY,b[:-1]+bytes([b[-1]^1]) if change=='cipher' else b,p.RES if change=='aad' else p.REQ)
def test_replay():
    r=p.Replay();q={'ts':int(time.time()),'id':str(uuid.uuid4())};r.check(q)
    with pytest.raises(ValueError):r.check(q)
def test_stale():
    with pytest.raises(ValueError):p.Replay().check({'ts':0,'id':str(uuid.uuid4())})
def test_invalid_key():
    with pytest.raises(ValueError):p.key_from_hex('ab')
def test_session_approval():
    g=Gate();t=g.request('a');assert g.check(t,'a')=='pending'
    with pytest.raises(ValueError):g.check(t,'a',True)
    with pytest.raises(ValueError):g.check(t,'b')
    assert g.decide(t,True);assert g.check(t,'a',True)=='active';g.clear()
    with pytest.raises(ValueError):g.check(t,'a')
def test_expire():
    c=[0];g=Gate(lambda:c[0]);t=g.request('a');c[0]=46;assert not g.decide(t,True);t=g.request('a');g.decide(t,True);c[0]+=31
    with pytest.raises(ValueError):g.check(t,'a',True)
def test_denied():
    g=Gate();t=g.request('a');g.decide(t,False);assert g.check(t,'a')=='denied'
    with pytest.raises(ValueError):g.check(t,'a',True)
def test_busy():
    g=Gate();g.request('a')
    with pytest.raises(ValueError):g.request('b')
def test_packet_limit():
    a,b=socket.socketpair()
    with a,b:
        a.sendall((p.MAX+1).to_bytes(4,'big'))
        with pytest.raises(ValueError):p.read(b)
def test_tcp_server(monkeypatch):
    srv=p.Server('127.0.0.1',0,KEY,lambda q,peer:{'echo':q['op']});monkeypatch.setattr(p,'PORT',srv.server_address[1]);threading.Thread(target=srv.serve_forever,daemon=True).start()
    try:assert p.call('127.0.0.1',KEY,'test')['echo']=='test'
    finally:srv.shutdown();srv.server_close()
@pytest.mark.skipif(not shutil.which('javac') or not shutil.which('java'),reason='JDK unavailable')
def test_java_android_crypto_interop(tmp_path):
    src=ROOT/'android/app/src/main/java/com/anydevice/app/Crypto.java'; runner=ROOT/'tests/CryptoInterop.java'
    subprocess.run(['javac','-d',str(tmp_path),str(src),str(runner)],check=True)
    def j(mode,b):return bytes.fromhex(subprocess.check_output(['java','-cp',str(tmp_path),'com.anydevice.app.CryptoInterop',mode,KEY.hex(),b.hex()],text=True).strip())
    q={'message':'سلام'};assert json.loads(j('dec',p.seal(KEY,q,p.REQ)))==q
    assert p.unseal(KEY,j('enc',json.dumps(q).encode()),p.REQ)==q
