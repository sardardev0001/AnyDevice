# مأموریت تکمیل AnyDevice برای ایجنت توسعه

سورس این بسته را مبنا قرار بده، نه یک پروژه جدید موازی. ابتدا README_FA و ACCEPTANCE را کامل بخوان. در محیط Windows 11 و گوشی اندروید واقعی، اسکریپت‌ها را اجرا کن. هیچ PASS بدون شواهد واقعی ثبت نکن. روی فایل‌های خارج از این رپو عملیات مخرب اجرا نکن. اگر SDK یا دستگاه نیست، وضعیت BLOCKED و دستور بازتولید را ثبت کن.

1. ساخت واقعی Android APK و Windows portable؛ رفع خطاهای کامپایل، ثبت نسخه وابستگی و checksum خروجی. افزودن Gradle wrapper استاندارد و lock وابستگی‌ها.
2. آزمون کامل مسیر دستی و Bluetooth RFCOMM با MAC واقعی و کد، اتصال بدون اینترنت روی Wi-Fi/hotspot. اصلاح raceهای pairing، shutdown و permission، اطمینان از عدم پذیرش input بعد از revoke.
3. آزمون دوطرفه روی گوشی واقعی و Windows، وضعیت شبکه، چند DPI و orientation، مجوز Android 14+ و صفحه امن. گزارش با سناریو، نتیجه و شاهد واقعی.
4. ارتقا transport به streaming کم‌تأخیر با WebRTC و hardware H.264 در هر دو جهت. حالت JPEG فعلی به‌عنوان fallback بماند. Bluetooth فقط bootstrap؛ اگر حالت Bluetooth-only ساخته شد با نرخ پایین و محدودیت روشن.
5. اضافه کردن audio/clipboard/file transfer با رضایت جداگانه، multi-monitor، reconnect، مدیریت دستگاه‌های مورد اعتماد با ذخیره امن Windows DPAPI و Android Keystore، Wi-Fi Direct در دستگاه‌های سازگار. احراز هویت مبتنی بر کلید عمومی و forward secrecy را طراحی و بازبینی کن. هیچ bypass امنیتی برای UAC یا صفحه امن یا Accessibility نساز.
6. Claymorphism روشن/تاریک هماهنگ، رابط واکنش‌گرا، طراحی RTL/LTR و فارسی/انگلیسی، contrast قابل خواندن، viewer تمام صفحه، لمس و ماوس دقیق. از کارکرد واقعی دکمه‌ها اطمینان بگیر.
7. تست واحد، integration، E2E و تست بار؛ گزارش FPS/P50/P95 تأخیر CPU RAM با داده واقعی. تست امنیتی replay/DoS/credential leak و threat model. سپس بسته نصب امضاشده در صورت وجود گواهی و Android release build در صورت وجود keystore. کلیدها را داخل Git نگذار.

معیار پایان: تمام موارد ضروری acceptance با شواهد واقعی PASS یا مانع بیرونی مستند؛ هیچ صفحه یا دکمه نمایشی بدون عملکرد و هیچ ادعای production بدون تست واقعی. فایل‌های پروژه و گزارش‌ها را حفظ کن.
