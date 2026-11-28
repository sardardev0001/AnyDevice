package com.anydevice.app;
import java.security.SecureRandom;import java.util.Arrays;import javax.crypto.Cipher;import javax.crypto.spec.*;
final class Crypto {
 static byte[] random(int n){byte[] b=new byte[n];new SecureRandom().nextBytes(b);return b;}
 static byte[] crypt(byte[] key,byte[] b,byte[] aad,boolean enc)throws Exception{Cipher c=Cipher.getInstance("AES/GCM/NoPadding");byte[] n=enc?random(12):Arrays.copyOf(b,12);c.init(enc?Cipher.ENCRYPT_MODE:Cipher.DECRYPT_MODE,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,n));c.updateAAD(aad);byte[] out=c.doFinal(enc?b:Arrays.copyOfRange(b,12,b.length));if(!enc)return out;byte[] p=new byte[12+out.length];System.arraycopy(n,0,p,0,12);System.arraycopy(out,0,p,12,out.length);return p;}
}
