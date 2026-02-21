#  KUASAR  Drone Yer Kontrol İstasyonu (Arayüz Tasarım)

**Teknofest** yarışması kapsamında geliştirilen Python tabanlı drone yer kontrol istasyonu.  
MAVLink protokolü üzerinden drone ile gerçek zamanlı iletişim kurar; telemetri verilerini gösterir ve uçuş komutları gönderir.

---
##  Ekran Görüntüsü

> * ![img_1.png](img_1.png)  *
---

##  Kullanılan Teknolojiler

 `PyQt5` = Masaüstü arayüz (GUI) çerçevesi tasarlandı.
 `pymavlink` = Drone ile MAVLink protokolü üzerinden haberleşme sağlandı.
 `QWebEngineView` = Uygulama içinde interaktif harita gösterme yapıldı.
 `Leaflet.js` = OpenStreetMap tabanlı harita kütüphanesi ile haritanın sabitlenmesi amaçlandı.
 `QThread`= GUI donmadan arka planda veri almak için kullanıldı (multithreading).

---

##  Özellikler

-  **Gerçek zamanlı telemetri** — irtifa, hız, yaw, batarya, GPS koordinatları çekilir.
-  **Canlı harita** — Drone konumu Leaflet.js haritasında anlık güncellenir.
-  **Uçuş modu kontrolü** — STABILIZE, GUIDED, RTL, LOITER, LAND, ACRO, BRAKE, AUTO.
-  **ARM / DISARM** — Motor etkinleştirme/devre dışı bırakma butonları uygulanır.
-  **Multithreading** — MAVLink verisi arka planda akmasını sağlar. 
-  **FPV Kamera** — Kamera stream entegrasyonu ( şu an için geliştirme aşamasında)

---

##  Kurulum

###  Kütüphaneleri Yükle
```bash
pip install PyQt5 PyQtWebEngine pymavlink
```

### 2. Bağlantı Ayarı
`app.py` dosyasında bağlantı adresini kendi kurulumunuza göre değiştirebilirim:
```python
connection_string = 'tcp:127.0.0.1:5760'  # SITL simülatörü
# connection_string = 'udp:0.0.0.0:14550' # Gerçek drone (UDP)
# connection_string = '/dev/ttyUSB0'       # Seri port (telemetri radyosu)
```

### 3. Çalıştır
```bash
python app.py
```

---

##  Proje Yapısı

```
kuasar-gcs/
│
├── app.py          # Ana uygulama — MAVLink, harita, komut gönderme
├── arayuz.py       # Qt Designer'dan üretilen arayüz kodu
├── arayuz.ui       # Qt Designer kaynak dosyası
└── README.md       
```

---

## Proje Hakkında

Bu proje **Teknofest** insansız hava aracı yarışması kapsamında **Kuasar** takımı üyesi olduğumdan geliştirmeye açık bir şekilde başlangıç seviyesinde tasarlanmıştır.
Arayüzde görevli olmam sebebiyle arka planda çalışan arkadaşlarım ile proje tamamlanacaktır.  
Yer kontrol istasyonu; drone'dan gelen telemetri verilerini görüntülemek ve uçuş komutları göndermek amacıyla  yazılmıştır.

---
*Python · PyQt5 · MAVLink · Teknofest**
---



