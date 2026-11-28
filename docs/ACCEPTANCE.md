# Acceptance checklist (0.1.0)

Evidence available: `pytest -q tests`: 14 passed; Python compilation successful. No Android SDK, Windows runtime, Bluetooth adapters, or PySide6 runtime available in the authoring environment. All checks below are NOT RUN unless explicitly noted.

| Scenario | Expected | Evidence |
|---|---|---|
| Shared Python/Java AES-GCM | Each decrypts the other's message | PASS (JVM crypto class) |
| Replay, malformed packet, wrong key, wrong AAD | Rejected | PASS (Python tests) |
| Consent, peer binding, deny, expiry and revoke | No unauthorised session | PASS (Python unit tests) |
| TCP localhost request/response | Encrypted response bound to request | PASS (Python loopback) |
| Windows source launch / portable packaging | App opens with both themes | NOT RUN |
| Android Gradle build and install | Debug APK builds and launches | NOT RUN |
| Pair Bluetooth OS → RFCOMM app exchange | Same 256-bit key and peer addresses | NOT RUN |
| Wrong pairing code / timeout / cancel | No pairing accepted | NOT RUN |
| Wi-Fi without uplink and Android hotspot | Both directions work with private IPv4 | NOT RUN |
| Android controls Windows | View, click, drag, scroll, text | NOT RUN |
| Windows controls Android | Full screen consent, tap, swipe, text, home/back | NOT RUN |
| Revoke at both hosts | No new frame/input; Android capture stops | NOT RUN |
| Reject or time out approval | No frame/input | NOT RUN |
| Android orientation / secure page / lock | No restricted capture, correct gestures | NOT RUN |
| Windows multi-DPI / primary monitor | Coordinate mapping verified | NOT RUN |
| Interrupted Wi-Fi, wrong IP, firewall | Clear error, no silent permission | NOT RUN |
| 15-minute bidirectional use | Measure FPS, latency, CPU, RAM | NOT RUN |
| Release security audit / signing | No critical findings, binaries signed | NOT RUN |

Security boundary: the single shared random key authenticates the paired peer but is not a public-key identity; no forward secrecy or persistent credential vault. Traffic uses AES-GCM with random nonce, separate direction AAD, per-request IDs and timestamp checks. Never expose TCP port 47821 to the public internet. Do not use this development build for sensitive workloads. Review Android Accessibility distribution policies before publication. Local permission can stop sessions but an already executing input event may finish. Bluetooth pairing is a native implementation requiring hardware validation, not a simulated success.

References: https://learn.microsoft.com/en-us/windows/win32/bluetooth/bluetooth-and-connect ; https://developer.android.com/develop/connectivity/bluetooth/connect-bluetooth-devices ; https://developer.android.com/media/grow/media-projection
