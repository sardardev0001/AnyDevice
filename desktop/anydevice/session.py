import secrets, threading, time
class Gate:
    def __init__(self, clock=time.monotonic):
        self.clock=clock; self.lock=threading.RLock(); self.clear()
    def clear(self):
        with self.lock: self.token=''; self.state='idle'; self.peer=''; self.last=0
    def expire(self):
        if self.state!='idle' and self.clock()-self.last>(45 if self.state=='pending' else 30): self.clear()
    def request(self,peer):
        with self.lock:
            self.expire()
            if self.state!='idle': raise ValueError('Host busy')
            self.token=secrets.token_hex(24); self.peer=peer; self.state='pending'; self.last=self.clock(); return self.token
    def decide(self,token,allow):
        with self.lock:
            self.expire()
            if token!=self.token or self.state!='pending': return False
            self.state='active' if allow else 'denied'; self.last=self.clock(); return True
    def check(self,token,peer,active=False):
        with self.lock:
            self.expire()
            if not token or token!=self.token or peer!=self.peer: raise ValueError('Invalid or expired session')
            if active and self.state!='active': raise ValueError('Not approved')
            if self.state=='active': self.last=self.clock()
            return self.state
