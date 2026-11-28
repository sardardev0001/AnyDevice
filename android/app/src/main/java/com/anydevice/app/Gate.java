package com.anydevice.app;
import android.os.SystemClock;
final class Gate {
 String token="",state="idle",peer="";long last;
 synchronized void clear(){token="";state="idle";peer="";last=0;}
 synchronized void expire(){if(!state.equals("idle")&&SystemClock.elapsedRealtime()-last>(state.equals("pending")?45000:30000))clear();}
 synchronized String request(String p)throws Exception{expire();if(!state.equals("idle"))throw new Exception("Host busy");token=Wire.hex(Wire.random(24));peer=p;state="pending";last=SystemClock.elapsedRealtime();return token;}
 synchronized boolean decide(String t,boolean ok){expire();if(!token.equals(t)||!state.equals("pending"))return false;state=ok?"active":"denied";last=SystemClock.elapsedRealtime();return true;}
 synchronized String check(String t,String p,boolean active)throws Exception{expire();if(t.isEmpty()||!token.equals(t)||!peer.equals(p))throw new Exception("Invalid or expired session");if(active&&!state.equals("active"))throw new Exception("Not approved");if(state.equals("active"))last=SystemClock.elapsedRealtime();return state;}
}
