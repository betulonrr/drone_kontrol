import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWebEngineWidgets import QWebEngineView
from arayuz import Ui_MainWindow  # arayuz.py'den içe aktarımını yapıyorum

#  PYMAVLINK İÇİN GEREKLİ MODÜLLER
from pymavlink import mavutil
import time



# 1. MAVLINK İLETİŞİMİNİ ARKA PLANDA YÖNETEN İŞ PARÇACIĞI

class MavlinkWorker(QThread):
    data_updated = pyqtSignal(dict)

    def __init__(self, connection_string):
        super().__init__()
        self.connection_string = connection_string
        self.the_connection = None
        self._is_running = True

    def run(self):
        #  BAĞLANTI KURMA
        try:
            self.the_connection = mavutil.mavlink_connection(self.connection_string)
            print("Terminal: Bağlantı kuruluyor...")
            self.the_connection.wait_heartbeat()
            print(" MAVLink bağlantısı kuruldu!")
        except Exception as e:
            print(f" MAVLink bağlantı hatası: {e}")
            self.stop()
            return

        #  VERİ ÇEKME DÖNGÜSÜ
        while self._is_running:
            msg = self.the_connection.recv_match(
                type=['GLOBAL_POSITION_INT', 'VFR_HUD', 'SYS_STATUS', 'HEARTBEAT', 'GPS_RAW_INT', 'ATTITUDE'],
                blocking=False)

            if msg:
                data = {}
                msg_type = msg.get_type()

                if msg_type == 'VFR_HUD':
                    data['ground_speed'] = msg.groundspeed
                    data['vertical_speed'] = msg.climb
                    data['alt'] = msg.alt

                elif msg_type == 'ATTITUDE':
                    data['yaw'] = msg.yaw * 180 / 3.14159

                elif msg_type == 'GLOBAL_POSITION_INT':
                    data['lat'] = msg.lat / 10000000.0
                    data['lon'] = msg.lon / 10000000.0
                    data['alt_gps'] = msg.alt / 1000.0

                elif msg_type == 'SYS_STATUS':
                    data['battery'] = msg.battery_remaining

                elif msg_type == 'HEARTBEAT':
                    data['mode'] = mavutil.mode_string_v10(msg)
                    data['armed'] = msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED

                elif msg_type == 'GPS_RAW_INT':
                    data['satellites'] = msg.satellites_visible

                if data:
                    self.data_updated.emit(data)

            time.sleep(0.05)

    def stop(self):
        self._is_running = False



#  KONTROL PANELİ ANA SINIFI


class KontrolPaneli(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # MAVLINK İŞ PARÇACIĞI KURULUM
        connection_string = 'tcp:127.0.0.1:5760'
        self.mavlink_worker = MavlinkWorker(connection_string)
        self.mavlink_worker.data_updated.connect(self.verileri_guncelle)
        self.mavlink_worker.start()

        #  HARİTA ENTEGRASYONU (Leaflet.js)
        self.harita_alan = self.harita_alani

        if hasattr(self, 'harita_alani'):
            self.map_view = QWebEngineView(self.harita_alan)

            # Leaflet.js Harita HTML Kodu
            harita_html = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
                <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
                <style>
                    body { margin: 0; padding: 0; }
                    #map { position: absolute; top: 0; bottom: 0; width: 100%; height: 100%; }
                </style>
            </head>
            <body>
                <div id="map"></div>
                <script>
                    var map = L.map('map').setView([39.4310, 30.0151], 13);
                    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                        attribution: '© OpenStreetMap contributors',
                        maxZoom: 19
                    }).addTo(map);

                    var marker = L.marker([39.4310, 30.0151]).addTo(map);
                    marker.bindPopup("<b>Drone Konumu</b>").openPopup();

                    window.updateDronePosition = function(lat, lon) {
                        marker.setLatLng([lat, lon]);
                        map.setView([lat, lon], map.getZoom()); 
                    }
                </script>
            </body>
            </html>
            """
            self.map_view.setHtml(harita_html)

            # Geometry ve Resize Yönetimi
            self.map_view.setGeometry(0, 0, self.harita_alan.width(), self.harita_alan.height())

            def resize_map(event):
                self.map_view.setGeometry(0, 0, event.size().width(), event.size().height())

            self.harita_alan.resizeEvent = resize_map
        else:
            print(
                " Hata: 'harita_alani' adlı QWidget bulunamadı. Lütfen Qt Designer'da bu ismi atadığınızdan emin olun.")

        #  KAMERA ALANI NOTU
        # Kamera alanı (kamera_alani) şimdilik boş bıraktım
        # Gelecekte buraya QWebEngineView veya Video Stream ekleyebilirim

      #  BUTON BAĞLANTILARI
        self.STABILIZE.clicked.connect(lambda: self.mod_ayarla("STABILIZE"))
        self.GUIDED.clicked.connect(lambda: self.mod_ayarla("GUIDED"))
        self.RTL.clicked.connect(lambda: self.mod_ayarla("RTL"))
        self.LOITER.clicked.connect(lambda: self.mod_ayarla("LOITER"))
        self.LAND.clicked.connect(lambda: self.mod_ayarla("LAND"))
        self.ACRO.clicked.connect(lambda: self.mod_ayarla("ACRO"))
        self.BRAKE.clicked.connect(lambda: self.mod_ayarla("BRAKE"))
        self.AUTO.clicked.connect(lambda: self.mod_ayarla("AUTO"))

        self.ARM_ET.clicked.connect(self.araci_arm_et)
        self.DISARM_ET.clicked.connect(self.araci_disarm_et)

    def closeEvent(self, event):
        self.mavlink_worker.stop()
        self.mavlink_worker.wait()
        event.accept()

    def verileri_guncelle(self, data):
        #  Sol Üst Metrikler (Doğru İsimler)
        if 'alt_gps' in data and hasattr(self, 'altitude_giris'): self.altitude_giris.setText(f"{data['alt_gps']:.2f}")
        if 'ground_speed' in data and hasattr(self, 'ground_giris'): self.ground_giris.setText(
            f"{data['ground_speed']:.2f}")
        if 'vertical_speed' in data and hasattr(self, 'vertical_giris'): self.vertical_giris.setText(
            f"{data['vertical_speed']:.2f}")
        if 'yaw' in data and hasattr(self, 'yaw_giris'): self.yaw_giris.setText(f"{data['yaw']:.1f}°")
        if hasattr(self, 'disttowp_giris'): self.disttowp_giris.setText("---")
        if hasattr(self, 'disttomav_giris'): self.disttomav_giris.setText("---")

        # Orta Kısım Metrikleri (Doğru İsimler)
        if 'ground_speed' in data and hasattr(self, 'hiz_giris'): self.hiz_giris.setText(
            f"{data['ground_speed']:.2f} m/s")
        if 'alt' in data and hasattr(self, 'irtifa_giris'): self.irtifa_giris.setText(f"{data['alt']:.2f} m")
        if 'battery' in data and hasattr(self, 'batarya_giris'): self.batarya_giris.setValue(data['battery'])
        if 'mode' in data and hasattr(self, 'durum_giris'): self.durum_giris.setText(data['mode'])

        #  HARİTA
        if 'lat' in data and 'lon' in data and hasattr(self, 'map_view'):
            self.map_view.page().runJavaScript(f"updateDronePosition({data['lat']}, {data['lon']});")

    #  KOMUT GÖNDERME FONKSİYONLARI
    def _get_connection(self):
        if self.mavlink_worker.the_connection: return self.mavlink_worker.the_connection
        print(" MAVLink bağlantısı henüz kurulmadı.")
        return None

    def mod_ayarla(self, mod_adi):
        master = self._get_connection()
        if master:
            try:
                mod_map = master.mode_mapping()
                mode_id = mod_map[mod_adi]
                master.mav.set_mode_send(master.target_system, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
                                         mode_id)
                if hasattr(self, 'durum_giris'): self.durum_giris.setText(mod_adi)
                print(f" Mod değiştirme komutu gönderildi: {mod_adi}")
            except Exception as e:
                print(f" Mod eşleşme/gönderme hatası: {e}")
                if hasattr(self, 'durum_giris'): self.durum_giris.setText("MOD HATASI")

    def araci_arm_et(self):
        self._arm_disarm_send(True, "ARMED")

    def araci_disarm_et(self):
        self._arm_disarm_send(False, "DISARMED")

    def _arm_disarm_send(self, arm_state, status_text):
        master = self._get_connection()
        if master:
            master.mav.command_long_send(
                master.target_system, master.target_component,
                mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
                0, 1 if arm_state else 0, 0, 0, 0, 0, 0, 0)
            if hasattr(self, 'durum_giris'): self.durum_giris.setText(status_text)
            print(f" Araç {status_text} komutu gönderildi.")


def main():
    app = QApplication(sys.argv)
    pencere = KontrolPaneli()
    pencere.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()