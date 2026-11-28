package com.anydevice.app;
import java.util.HexFormat;import java.nio.charset.StandardCharsets;
public class CryptoInterop{public static void main(String[] a)throws Exception{HexFormat h=HexFormat.of();System.out.print(h.formatHex(Crypto.crypt(h.parseHex(a[1]),h.parseHex(a[2]),"AnyDevice/v1/request".getBytes(StandardCharsets.UTF_8),a[0].equals("enc"))));}}
