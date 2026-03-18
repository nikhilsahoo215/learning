import sys, random
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.uic import loadUi
import pyqtgraph as pg
import paho.mqtt.client as mqtt
import json
import math


# --- CONFIGURATION: INDUSTRIAL COLOR PALETTE ---
COLORS = {
    "background": "#121212",      # Deep Matte Black
    "panel": "#1E1E1E",           # Dark Grey Card
    "border": "#333333",          # Subtle Grey Border
    "primary": "#00E5FF",         # Cyan (System Normal)
    "success": "#00C853",         # Green (Safe)
    "warning": "#FFD600",         # Amber (Caution)
    "danger": "#FF1744",          # Red (Critical)
    "text_main": "#E0E0E0",       # White
    "text_dim": "#757575",        # Grey
    "safe_log": "#4FC3F7"         # Light Blue for info logs
}

# --- IMPORTS (Handle missing gauges gracefully) ---
try:
    from arc_gauge import ArcGauge
    from speed_gauge import SpeedGauge
except ImportError:
    print("Gauge modules missing. Gauges will be skipped.")
    ArcGauge = None
    SpeedGauge = None

class HyperloopDashboard(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        # 1. Load UI
        try:
            loadUi("new.ui", self)
        except Exception as e:
            print(f"CRITICAL: Could not load 'new.ui'. Error: {e}")
            self.setCentralWidget(QtWidgets.QWidget())

        self.emergency_active = False
        # --- REAL DATA VARIABLES (Updated by MQTT) ---
        self.speed = 0
        self.accel = 0
        self.rpm = 0
        self.battery = 0
        
        self.pressure = 0
        self.current = 0
        self.temp = 0
        self.voltage = 0
        self.vibration = 0
        self.tilt = 0
        self.humidity = 0
        
        self.acc_x = 0
        self.acc_y = 0
        self.acc_z = 0

        self.acc_x_g = 0
        self.acc_y_g = 0
        self.acc_z_g = 0
        
        self.gyro_x = 0
        self.gyro_y = 0
        self.gyro_z = 0
        self.gyro_temp = 0
        
        self.apply_stylesheet()

        # --- STATE VARIABLES ---
        self.pod_distance = 0.0
        self.last_shock_time = 0
        
        # 2. SETUP CONNECTIONS
        if hasattr(self, 'btnEmergencyStop'):
            self.btnEmergencyStop.clicked.connect(self.handle_emergency_stop)

        # 3. INITIALIZE VISUALS
        print("--- INITIALIZING DASHBOARD ---")
        self.init_gauges()
        self.init_plots()
        self.init_track()
        self.setup_mqtt()
        
        # 4. DATA BUFFERS (For Plots)
        self.pressureData = [0]*50
        self.currentData = [0]*50
        self.tempData = [0]*50
        self.tiltData = [0]*50
        self.voltageData = [0]*50
        self.vibrationData = [0]*50

        # 5. START TIMER
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_dashboard)
        self.timer.start(500) # Updates every 0.5 seconds

    def apply_stylesheet(self):
        style = f"""
        QMainWindow {{ background-color: {COLORS['background']}; font-family: 'Segoe UI', sans-serif; }}
        QWidget {{ color: {COLORS['text_main']}; font-size: 12px; }}
        QFrame, QGroupBox {{ background-color: {COLORS['panel']}; border: 1px solid {COLORS['border']}; border-radius: 8px; }}
        QLabel {{ background: transparent; border: none; }}
        QLabel.title {{ font-size: 14px; font-weight: bold; color: {COLORS['primary']}; text-transform: uppercase; }}
        
        /* PROGRESS BARS */
        QProgressBar {{ border: 1px solid {COLORS['border']}; background-color: #0e0e0e; border-radius: 4px; text-align: center; }}
        QProgressBar::chunk {{ background-color: {COLORS['primary']}; border-radius: 3px; }}

        /* BUTTONS */
        QPushButton {{ background-color: {COLORS['panel']}; border: 1px solid {COLORS['primary']}; color: {COLORS['primary']}; border-radius: 6px; padding: 6px; font-weight: bold; }}
        QPushButton:hover {{ background-color: {COLORS['primary']}; color: black; }}
        QPushButton#btnEmergencyStop {{ background-color: rgba(255, 23, 68, 0.1); border: 2px solid {COLORS['danger']}; color: {COLORS['danger']}; }}
        QPushButton#btnEmergencyStop:hover {{ background-color: {COLORS['danger']}; color: white; }}

        /* LISTS */
        QListWidget {{ background-color: #0c0c0c; border: 1px solid {COLORS['border']}; border-radius: 4px; font-family: 'Consolas', monospace; font-size: 11px; }}

        /* SPECIFIC STYLE FOR THE TITLE */
        QLabel#labelLevitationTitle {{
            color: {COLORS['primary']};       /* Cyan color */
            font-family: 'Segoe UI', sans-serif;
            font-size: 32px;                /* Make it BIG */
            font-weight: bold;
            letter-spacing: 2px;            /* Spacing makes it look 'Pro' */
            padding-bottom: 1px;           /* Space between title and image */
            text-transform: uppercase;
        }}
        QMainWindow {{ background-color: {COLORS['background']}; font-family: 'Segoe UI', sans-serif; }}
        QWidget {{ color: {COLORS['text_main']}; font-size: 12px; }}
        QFrame, QGroupBox {{ background-color: {COLORS['panel']}; border: 1px solid {COLORS['border']}; border-radius: 8px; }}
        QLabel {{ background: transparent; border: none; }}
        
        /* SHOCK EVENTS LIST */
        QListWidget#listShockEvents {{
            background-color: #080808;
            border: 1px solid {COLORS['danger']};
            color: {COLORS['warning']};
            font-family: 'Consolas', monospace;
            font-size: 11px;
        }}

        /* ALERTS LIST */
        QListWidget#listAlerts {{
            background-color: #0c0c0c;
            border: 1px solid {COLORS['border']};
            border-radius: 4px;
            font-family: 'Consolas', monospace;
            font-size: 11px;
        }}

        
        /* BUTTONS */
        QPushButton {{ background-color: {COLORS['panel']}; border: 1px solid {COLORS['primary']}; color: {COLORS['primary']}; border-radius: 6px; padding: 6px; font-weight: bold; }}
        QPushButton:hover {{ background-color: {COLORS['primary']}; color: black; }}
        QPushButton#btnEmergencyStop {{ background-color: rgba(255, 23, 68, 0.1); border: 2px solid {COLORS['danger']}; color: {COLORS['danger']}; }}
        """
        self.setStyleSheet(style)

    def setup_mqtt(self):

        self.mqtt_client = mqtt.Client()
    
        def on_connect(client, userdata, flags, rc):
            print("Connected to MQTT")
            client.subscribe("hyperloop/#")
    
        def on_message(client, userdata, msg):
            try:
                data = json.loads(msg.payload.decode())

                # print("MQTT:", msg.topic, data)
    
                if msg.topic == "hyperloop/battery":
                    self.current = data.get("current", self.current)
                    self.voltage = data.get("voltage", self.voltage)
                    self.temp = data.get("temp", self.temp)
                    self.humidity = data.get("humidity", self.humidity)
    
                elif msg.topic == "hyperloop/adxl":
                    self.acc_x = data.get("acc_x", self.acc_x)
                    self.acc_y = data.get("acc_y", self.acc_y)
                    self.acc_z = data.get("acc_z", self.acc_z)
                    self.battery = data.get("battery", self.battery)
    
                elif msg.topic == "hyperloop/imu_acc":
                    self.acc_x_g = data.get("acc_x_imu", self.acc_x_g)
                    self.acc_y_g = data.get("acc_y_imu", self.acc_y_g)
                    self.acc_z_g = data.get("acc_z_imu", self.acc_z_g)
    
                elif msg.topic == "hyperloop/imu_gyro":
                    self.gyro_x = data.get("gyro_x", self.gyro_x)
                    self.gyro_y = data.get("gyro_y", self.gyro_y)
                    self.gyro_z = data.get("gyro_z", self.gyro_z)
                    self.gyro_temp = data.get("gyro_temp", self.gyro_temp)
    
            except Exception as e:
                print("MQTT parse error:", e)
    
        self.mqtt_client.on_connect = on_connect
        self.mqtt_client.on_message = on_message

        self.mqtt_client.connect("10.147.252.245", 1883, 60)
        self.mqtt_client.loop_start()


    # ---------------- INITIALIZATION ----------------
    def init_track(self):
        self.trackScene = QtWidgets.QGraphicsScene()
        if hasattr(self, 'graphicsTrackView'):
            self.graphicsTrackView.setScene(self.trackScene)
            self.graphicsTrackView.setStyleSheet(f"background: {COLORS['panel']}; border: none;")
            pen = QtGui.QPen(QtGui.QColor(COLORS['border'])); pen.setWidth(2)
            self.trackScene.addLine(20, 80, 260, 80, pen)
            self.podItem = self.trackScene.addEllipse(0, 0, 14, 14, QtGui.QPen(QtCore.Qt.NoPen), QtGui.QBrush(QtGui.QColor(COLORS['primary'])))
            self.podItem.setPos(20, 73)
            # Glow
            eff = QtWidgets.QGraphicsDropShadowEffect()
            eff.setBlurRadius(20); eff.setColor(QtGui.QColor(COLORS['primary'])); eff.setOffset(0,0)
            self.graphicsTrackView.setGraphicsEffect(eff)

    def init_gauges(self):
        if ArcGauge is None: return
        def embed_gauge(placeholder, widget):
            if not hasattr(self, placeholder): return
            container = getattr(self, placeholder)
            self.embed(container, widget)

        self.speedGaugeWidget = SpeedGauge() if SpeedGauge else None
        embed_gauge('plotSpeed', self.speedGaugeWidget)

        self.accelGaugeWidget = ArcGauge(-10, 10, [(-10,-6,COLORS['danger']), (-6,6,COLORS['success']), (6,10,COLORS['danger'])], "m/s²")
        embed_gauge('plotAcceleration', self.accelGaugeWidget)

        self.rpmGaugeWidget = ArcGauge(0, 12000, [(0,8000,COLORS['success']), (8000,10000,COLORS['warning']), (10000,12000,COLORS['danger'])], "RPM")
        embed_gauge('plotRPM', self.rpmGaugeWidget)

    def init_plots(self):
        # We store the CURVE object, not just the plot widget, for fast updating
        def setup_plot(placeholder_name, title, color_hex):
            if not hasattr(self, placeholder_name): return None
            container = getattr(self, placeholder_name)
            
            plot = pg.PlotWidget()
            self.embed(container, plot)
            plot.setBackground(COLORS['panel'])
            plot.setTitle(title, color=COLORS['text_dim'], size="9pt")
            plot.showGrid(x=True, y=True, alpha=0.15)
            plot.getPlotItem().hideButtons()
            plot.setMouseEnabled(x=False, y=False)
            
            pen = pg.mkPen(color=color_hex, width=2)
            curve = plot.plot(pen=pen) # Create the curve item once
            return curve

        self.curvePressure = setup_plot('plotPressure', "Pressure (bar)", COLORS['primary'])
        self.curveCurrent = setup_plot('plotCurrent', "Current (A)", COLORS['warning'])
        self.curveTemp = setup_plot('plotTemperature', "Temp (°C)", COLORS['danger'])
        self.curveTilt = setup_plot('plotTilt', "Tilt (deg)", COLORS['success'])
        self.curveVoltage = setup_plot('plotVoltage', "Voltage (V)", COLORS['warning'])
        self.curveVib = setup_plot('plotVibration', "Vibration (g)", "#D500F9")

    # ---------------- MAIN UPDATE LOOP ----------------
    def update_dashboard(self):
        # --- 1. GENERATE ALL METRICS ---
        speed = random.randint(15, 20)
        accel = random.uniform(2, 2.5)
        rpm = random.uniform(0, 100)
        
        # Environmental / Electrical
        pressure = random.uniform(0.8, 1.2)
        current = random.randint(50, 200)
        temp = random.uniform(25, 85)
        voltage = random.uniform(280, 360)
        vibration = random.uniform(0.1, 3.5)
        tilt = random.uniform(-5, 5)
        humidity = random.uniform(30, 60)

        # speed = self.speed
        # accel = self.acc_x/100
        # rpm = self.rpm
        
        # pressure = self.pressure

        # current = self.current
        # temp = (self.gyro_temp/340) + 36.53
        # temp = self.temp
        # voltage = self.voltage
        # humidity = self.humidity

        # vibration = self.vibration
        # tilt = self.tilt


        # Convert raw accel to g
        # ax_g = self.acc_x_g / 16384.0
        # ay_g = self.acc_y_g / 16384.0
        # az_g = self.acc_z_g / 16384.0

        # ax_a = self.acc_x / 100.0
        # ay_a = self.acc_y / 100.0
        # az_a = self.acc_z / 100.0

        # ax = (ax_a + ax_g)/2
        # ay = (ay_a + ay_g)/2
        # az = (az_a + az_g)/2
        
        # accel = math.sqrt(ax**2 + ay**2 + az**2)
        
        # roll = math.degrees(math.atan2(ay, az))
        # tilt = roll
        
        vibration = abs(accel - 1.0)
        
        power_kw = (voltage * current) / 1000.0

        

        # Levitation Gaps
        gaps = [random.uniform(8, 12) for _ in range(4)]
        
        # Systems
        battery = self.battery
        brake_force = random.uniform(0, 10)
        
        # --- 2. UPDATE LABELS ---
        # Time
        current_time_str = QtCore.QTime.currentTime().toString("HH:mm:ss")
        if hasattr(self, 'labelTime'): self.labelTime.setText(current_time_str)

        # Power (Calculated)
        power_kw = (voltage * current) / 1000.0
        if hasattr(self, 'labelPower'): self.labelPower.setText(f"{power_kw:.1f} kW")
        
        # Power Status Logic
        power_ok = (voltage > 300) and (battery > 20)
        self.update_status_pill(getattr(self, 'labelPowerStatus', None), power_ok, "POWER", "OK", "LOW VOLT")

        # Humidity (If label exists)
        if hasattr(self, 'labelHumidity'): self.labelHumidity.setText(f"Hum: {humidity:.0f}%")

        # --- 3. UPDATE GRAPHS (Fast) ---
        def push(data_list, new_val, curve):
            if curve is None: return
            data_list.append(new_val)
            data_list.pop(0)
            curve.setData(data_list)

        push(self.pressureData, pressure, self.curvePressure)
        push(self.currentData, current, self.curveCurrent)
        push(self.tempData, temp, self.curveTemp)
        push(self.tiltData, tilt, self.curveTilt)
        push(self.voltageData, voltage, self.curveVoltage)
        push(self.vibrationData, vibration, self.curveVib)

        # --- 4. UPDATE BARS ---

  
        # Gaps
        gap_names = ['barGapTop', 'barGapBottom', 'barGapLeft', 'barGapRight']
        for i, name in enumerate(gap_names):
            if hasattr(self, name):
                self.update_gap_bar(getattr(self, name), gaps[i])
                getattr(self, name).setFormat(f"{gaps[i]:.1f} mm")
        # 4. GAPS & VISUALS
        # gap_names = ['barGapTop', 'barGapBottom', 'barGapLeft', 'barGapRight']
        # for i, name in enumerate(gap_names):
        #     if hasattr(self, name):
        #         # Just call the helper, don't set format here separately
        #         self.update_gap_bar(getattr(self, name), gaps[i])

        # Battery
        if hasattr(self, 'barBattery'):
            self.barBattery.setValue(int(battery))
            col = COLORS['success'] if battery > 50 else (COLORS['warning'] if battery > 20 else COLORS['danger'])
            self.barBattery.setStyleSheet(f"QProgressBar {{ background-color: #0e0e0e; border: 1px solid #333; border-radius: 4px; }} QProgressBar::chunk {{ background-color: {col}; border-radius: 3px; }}")

        # Brake Force Bar
        if hasattr(self, 'barBrakeForce'):
            self.barBrakeForce.setValue(int(brake_force))
            # Red if high braking, Green if low
            col = COLORS['danger'] if brake_force > 10 else COLORS['success'] 
            self.barBrakeForce.setStyleSheet(f"QProgressBar {{ background-color: #0e0e0e; border: 1px solid #333; border-radius: 4px; }} QProgressBar::chunk {{ background-color: {col}; border-radius: 3px; }}")

        # --- 5. UPDATE SYSTEM STATUS ---
        # Brakes
        self.update_status_pill(getattr(self, 'labelBrakeStatus', None), brake_force < 10, "BRAKES", "RELEASED", "ENGAGED")
        
        # Comms
        # comms_ok = random.choice([True]*4 + [False])
        comms_ok = 1
        self.update_status_pill(getattr(self, 'labelCommsStatus', None), comms_ok, "COMMS")
        if not comms_ok: self.add_alert("Connection Lost: Telemetry Down", "CRITICAL")

        # Overall Health
        system_critical = (not comms_ok) or (temp > 80) or (not power_ok) or self.emergency_active
        self.update_status_pill(getattr(self, 'labelHealth', None), not system_critical, "SYSTEM", "HEALTHY", "CRITICAL")

        # --- 6. UPDATE GAUGES & POD ---
        if hasattr(self, 'speedGaugeWidget') and self.speedGaugeWidget: self.speedGaugeWidget.setValue(speed)
        if hasattr(self, 'accelGaugeWidget') and self.accelGaugeWidget: self.accelGaugeWidget.setValue(accel)
        if hasattr(self, 'rpmGaugeWidget') and self.rpmGaugeWidget: self.rpmGaugeWidget.setValue(rpm)

        self.update_pod_state(speed, accel)
        self.pod_distance += speed * 0.5
        x = 20 + (self.pod_distance / 10000) * 240
        if hasattr(self, 'podItem'): self.podItem.setPos(min(x, 260), 73)
        if hasattr(self, 'labelDistance'): self.labelDistance.setText(f"{self.pod_distance/1000:.2f} km")

        # --- 7. LOGGING & ALERTS ---
        # Alerts
        if speed > 260:
            self.add_alert("Speed Limit Exceeded", "WARNING")
            self.highlight_label('labelOverSpeed', True)
        else:
            self.labelOverSpeed.setStyleSheet("font-weight: bold;border-radius: 6px;background-color: #1a1a1a;color: #666;")

        if temp > 80: 
            self.add_alert(f"Over Temp: {temp:.1f}°C", "CRITICAL")
            self.highlight_label('labelOverTemp', True)
        else:
            # self.highlight_label('labelOverTemp', False)
            self.labelOverTemp.setStyleSheet("font-weight: bold;border-radius: 6px;background-color: #1a1a1a;color: #666;")

        if pressure > 1.0: 
            self.add_alert(f"Over pressure: {pressure}bar")
            self.highlight_label('labelPressureLoss', True)
        else:
            #self.highlight_label('labelPressureLoss', False)
            self.labelPressureLoss.setStyleSheet("font-weight: bold;border-radius: 6px;background-color: #1a1a1a;color: #666;")


        # # Shock Events (Debounced)
        # if vibration > 3.0:
        #     now = QtCore.QDateTime.currentMSecsSinceEpoch()
        #     self.add_shock_event(vibration)
        #     self.last_shock_time = now

        #     # --- A. SHOCK EVENTS (Physical Stability) ---
        now = QtCore.QDateTime.currentMSecsSinceEpoch()

        # 1. VIBRATION LOGIC
        if vibration > 2.0:
            # Debounce: Only log every 3 seconds
                self.add_shock_event(f"VIB: {vibration} g", "CRITICAL")  
                self.last_vib_time = now

        # 2. TILT LOGIC
        if abs(tilt) > 4.2:
                self.add_shock_event(f"TILT: {tilt}°", "WARNING")
                self.last_tilt_time = now

    # ---------------- HELPERS ----------------
        

    def update_bar(self, bar, val, cond_success, cond_warning, reverse=False):
        if reverse: 
            col = COLORS['success'] if cond_success else (COLORS['warning'] if cond_warning else COLORS['danger'])
        else: 
            col = COLORS['success'] if cond_success else (COLORS['warning'] if cond_warning else COLORS['danger'])
            
        bar.setValue(int(val))
        
        # Apply Strip Style
        bar.setStyleSheet(f"""
            QProgressBar {{ background-color: #0e0e0e; border: 1px solid #333; }} 
            QProgressBar::chunk {{ background-color: {col}; width: 8px; margin: 1px; }}
        """)
    def update_gap_bar(self, bar, gap_mm):
        if gap_mm < 5: col = COLORS['danger']
        elif gap_mm < 8: col = COLORS['warning']
        else: col = COLORS['success']
        bar.setValue(int((gap_mm/20)*100))
        bar.setStyleSheet(f"QProgressBar {{ background-color: #0e0e0e; border: 1px solid #333; border-radius: 4px; }} QProgressBar::chunk {{ background-color: {col}; border-radius: 3px; }}")

    def update_status_pill(self, label, is_healthy, prefix, txt_ok="OK", txt_fail="FAULT"):
        if not label: return
        color = COLORS['success'] if is_healthy else COLORS['danger']
        text = txt_ok if is_healthy else txt_fail
        bg = f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.15)"
        label.setText(f"{prefix}: {text}")
        label.setStyleSheet(f"background-color: {bg}; color: {color}; font-weight: bold; border: 1px solid {color}; border-radius: 10px; padding: 4px 10px;")

    def update_pod_state(self, speed, accel):
        if not hasattr(self, 'labelPodMode'): return
        if self.emergency_active: state, col = "EMERGENCY", COLORS['danger']
        elif accel > 0.5: state, col = "ACCEL", COLORS['primary']
        # elif speed < 1: state, col = "IDLE", COLORS['text_dim']
        elif accel < -0.5: state, col = "DECEL", COLORS['warning']
        else: state, col = "CRUISE", COLORS['success']
        self.labelPodMode.setText(state)
        if hasattr(self, 'labelPodModeColor'): self.labelPodModeColor.setStyleSheet(f"background-color: {col}; border-radius: 9px;")

    def highlight_label(self, label_name, active):
        if not hasattr(self, label_name): return
        lbl = getattr(self, label_name)
        if active: lbl.setStyleSheet(f"background-color: {COLORS['danger']}; color: white; border-radius: 4px;")
        else: lbl.setStyleSheet("background-color: transparent;")

    def add_alert(self, message, level="INFO"):
        if not hasattr(self, 'listAlerts'): return
        timestamp = QtCore.QTime.currentTime().toString("HH:mm:ss")
        if self.listAlerts.count() > 0:
            if message in self.listAlerts.item(0).text() and timestamp in self.listAlerts.item(0).text(): return
        item = QtWidgets.QListWidgetItem(f"[{timestamp}] {message}")
        col = COLORS['danger'] if level == "CRITICAL" else (COLORS['warning'] if level == "WARNING" else COLORS['safe_log'])
        item.setForeground(QtGui.QBrush(QtGui.QColor(col)))
        self.listAlerts.insertItem(0, item)
        if self.listAlerts.count() > 20: self.listAlerts.takeItem(20)

    def add_shock_event(self, message, level="INFO"):
        if not hasattr(self, 'listShockEvents'): return
        timestamp = QtCore.QTime.currentTime().toString("HH:mm:ss")
        if self.listShockEvents.count() > 0:
            if message in self.listShockEvents.item(0).text() and timestamp in self.listShockEvents.item(0).text(): return
        item = QtWidgets.QListWidgetItem(f"[{timestamp}] {message}")
        col = COLORS['danger'] if level == "CRITICAL" else (COLORS['warning'] if level == "WARNING" else COLORS['safe_log'])
        item.setForeground(QtGui.QBrush(QtGui.QColor(col)))
        self.listShockEvents.insertItem(0, item)
        if self.listShockEvents.count() > 20: self.listShockEvents.takeItem(20)

    # def add_shock_event(self, g_val):
    #     if not hasattr(self, 'listShockEvents'): return
    #     timestamp = QtCore.QTime.currentTime().toString("HH:mm:ss")
    #     item = QtWidgets.QListWidgetItem(f"[{timestamp}] {g_val:.2f}g")
    #     col = COLORS['danger'] if g_val > 5.0 else (COLORS['warning'] if g_val > 3.0 else COLORS['text_dim'])
    #     item.setForeground(QtGui.QBrush(QtGui.QColor(col)))
    #     self.listShockEvents.insertItem(0, item)
    #     if self.listShockEvents.count() > 20: self.listShockEvents.takeItem(20)

    def handle_emergency_stop(self):
        if self.emergency_active: return
        self.emergency_active = True
        self.add_alert("MANUAL EMERGENCY STOP TRIGGERED", "CRITICAL")
        if hasattr(self, 'btnEmergencyStop'): self.btnEmergencyStop.setText("STOP ACTIVE")

    def embed(self, container, widget):
        if container.layout() is None:
            layout = QtWidgets.QVBoxLayout(container); layout.setContentsMargins(0, 0, 0, 0)
        else: layout = container.layout()
        while layout.count():
            item = layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        layout.addWidget(widget)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    win = HyperloopDashboard()
    win.show()
    sys.exit(app.exec_())