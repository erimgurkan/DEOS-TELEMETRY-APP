import sys
import os
from PyQt6.QtCore import Qt, QUrl, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QFrame, QLabel, QComboBox, 
                             QPushButton, QScrollArea, QGridLayout, QStackedWidget,
                             QGraphicsOpacityEffect)
from PyQt6.QtGui import QIcon, QFontDatabase, QFont

from telemetry_engine import TelemetryEngine
from styles import Styles
import subprocess
import threading
import time
import logging
import math
from broadcaster import FirebaseBroadcaster

class AnimatedStackedWidget(QStackedWidget):
    """QStackedWidget with instant, robust page swapping."""
    def __init__(self, parent=None):
        super().__init__(parent)

    def setCurrentIndex(self, index):
        super(AnimatedStackedWidget, self).setCurrentIndex(index)

class VoiceAssistant:
    """Threaded text-to-speech using native Windows SAPI (via PowerShell)."""
    def __init__(self):
        self._last_alert = {} # Track last alert time to avoid spamming
        self._cooldown = 10 # seconds
        
    def speak(self, text):
        def _target():
            try:
                # Use PowerShell to access System.Speech without showing a CMD window
                ps_cmd = f'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{text}")'
                CREATE_NO_WINDOW = 0x08000000
                subprocess.Popen(
                    ["powershell", "-Command", ps_cmd],
                    creationflags=CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            except:
                pass
        threading.Thread(target=_target, daemon=True).start()

    def alert(self, metric_name, alert_type):
        key = f"{metric_name}_{alert_type}"
        now = time.time()
        if now - self._last_alert.get(key, 0) > self._cooldown:
            self._last_alert[key] = now
            msg = f"Alert: {metric_name} is {alert_type}"
            self.speak(msg)
from dashboard_widgets import MetricGraphCard, TrajectoryWidget
from settings_manager import SettingsManager
from settings_tab import SettingsTab
from mapping_dialog import SystemGuideDialog
from data_logger import DataLogger

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class CockpitApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("DEOS Telemetry")
        self.resize(1500, 950)
        
        logo_path = resource_path("enyenilogo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))
        
        self.load_custom_fonts()
        self.setStyleSheet(Styles.QSS)
        
        self.settings_mgr = SettingsManager()
        self.settings_mgr.reset_to_defaults()  # Clean start every launch
        self.data_logger = DataLogger()
        self.engine = TelemetryEngine()
        self.assistant = VoiceAssistant()
        self.engine.settings_mgr = self.settings_mgr
        self.engine.data_logger = self.data_logger  # Inject logger into engine
        self.engine.data_received.connect(self.on_data_received)
        self.engine.status_changed.connect(self.on_status_changed)
        self.engine.link_quality_updated.connect(self.on_link_quality)
        
        self.metric_widgets = [] # List of (key, widget)
        
        self.setup_ui()
        self.refresh_ports()
        
        # Direct Update Mode (No Throttling)
        self._latest_data = {}
        self._latest_traj = None
        
        # --- BROADCASTING ---
        self.broadcaster = FirebaseBroadcaster("https://deos-efc21-default-rtdb.firebaseio.com/")
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._toggle_pulse_visual)
        self._pulse_counter = 0
        self._pulse_state = False
        
        self._last_auto_state = 1 # Assume autonomous/visible by default
        
        # Connect trajectory to throttling
        self.engine.trajectory_received.connect(self.on_trajectory_received)
        self.engine.packet_loss_detected.connect(self.show_toast_warning)

    def load_custom_fonts(self):
        # Load fonts from EnYeniFont directory
        font_base = os.path.abspath(".")
        font_dirs = [
            os.path.join(font_base, "EnYeniFont"),
            resource_path("EnYeniFont"),
        ]
        for font_dir in font_dirs:
            if os.path.exists(font_dir):
                for font_file in os.listdir(font_dir):
                    if font_file.endswith(".ttf") or font_file.endswith(".otf"):
                        path = os.path.join(font_dir, font_file)
                        font_id = QFontDatabase.addApplicationFont(path)
                        if font_id != -1:
                            families = QFontDatabase.applicationFontFamilies(font_id)
                            # Families usually contains ['Formula1 Display Bold']
                    
    def setup_ui(self):
        # Main Container
        self.main_container = QWidget()
        self.main_layout = QVBoxLayout(self.main_container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        self.setCentralWidget(self.main_container)

        # Top Bar (Navigation)
        self.top_bar = QFrame()
        self.top_bar.setObjectName("TopBar")
        self.top_bar.setFixedHeight(50)
        self.top_layout = QHBoxLayout(self.top_bar)
        self.top_layout.setContentsMargins(20, 0, 20, 0)
        self.top_layout.setSpacing(30)
        
        self.btn_dash_nav = QPushButton("MISSION DASHBOARD")
        self.btn_dash_nav.setObjectName("NavButtonActive")
        self.btn_dash_nav.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dash_nav.clicked.connect(lambda: self.switch_page(0))
        
        self.btn_set_nav = QPushButton("SYSTEM SETTINGS")
        self.btn_set_nav.setObjectName("NavButton")
        self.btn_set_nav.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_nav.clicked.connect(lambda: self.switch_page(1))
        
        self.top_layout.addWidget(self.btn_dash_nav)
        self.top_layout.addWidget(self.btn_set_nav)
        self.top_layout.addStretch()
        
        self.main_layout.addWidget(self.top_bar)
        
        # Divider line
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet(f"background-color: {Styles.CLAUDE_BORDER}; max-height: 1px;")
        self.main_layout.addWidget(divider)

        # Toast Notification
        self.toast_label = QLabel(self)
        self.toast_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toast_label.setStyleSheet(f"background-color: {Styles.CLAUDE_ACCENT}; color: white; font-weight: bold; padding: 12px 20px; border-radius: 8px; font-size: 14px;")
        self.toast_label.hide()

        self.stack = AnimatedStackedWidget()
        self.main_layout.addWidget(self.stack)
        
        # --- DASHBOARD ---
        self.dash_tab = QWidget()
        self.dash_tab.setObjectName("MainContainer")
        self.dash_layout = QHBoxLayout(self.dash_tab)
        self.dash_layout.setContentsMargins(0, 0, 0, 0)
        self.dash_layout.setSpacing(0)
        
        # Compact Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220) # Narrower sidebar
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(15, 20, 15, 20)
        sidebar_layout.setSpacing(12)
        
        # --- CONNECTION HUB ---
        sidebar_layout.addWidget(QLabel("SYSTEM HUB"))
        
        # (Auto-Connect Removed)
        
        self.port_combo = QComboBox()
        self.refresh_ports()
        sidebar_layout.addWidget(self.port_combo)
        
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "115200", "230400", "460800", "921600"])
        self.baud_combo.setCurrentText("115200")
        sidebar_layout.addWidget(self.baud_combo)
        
        self.btn_refresh = QPushButton("REFRESH PORTS")
        self.btn_refresh.clicked.connect(self.refresh_ports)
        sidebar_layout.addWidget(self.btn_refresh)
        
        self.btn_connect = QPushButton("CONNECT DEVICE")
        self.btn_connect.clicked.connect(self.toggle_connection)
        sidebar_layout.addWidget(self.btn_connect)
        
        self.status_label = QLabel("DISCONNECTED")
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setStyleSheet(f"color: {Styles.CLAUDE_ACCENT};")
        sidebar_layout.addWidget(self.status_label)
        
        # --- LINK QUALITY ---
        self.link_label = QLabel("LINK: -- Hz | 0 PKT")
        self.link_label.setObjectName("LinkLabel")
        self.link_label.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 9px;")
        sidebar_layout.addWidget(self.link_label)
        
        sidebar_layout.addSpacing(20)
        sidebar_layout.addWidget(self._create_section_header("MISSION CONTROL"))
        
        self.btn_start = QPushButton("START")
        self.btn_start.setObjectName("ActionStart") # Blue background
        self.btn_start.clicked.connect(self.send_start)
        sidebar_layout.addWidget(self.btn_start)
        
        self.btn_stop = QPushButton("STOP")
        self.btn_stop.setObjectName("ActionStop") # Red background
        self.btn_stop.clicked.connect(self.send_stop)
        sidebar_layout.addWidget(self.btn_stop)
        
        sidebar_layout.addSpacing(20)
        sidebar_layout.addWidget(self._create_section_header("DATA RECORDING"))
        
        # --- REC BUTTON ---
        self.btn_rec = QPushButton("START RECORDING")
        self.btn_rec.clicked.connect(self.toggle_recording)
        sidebar_layout.addWidget(self.btn_rec)
        
        self.rec_status_label = QLabel("")
        self.rec_status_label.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 8px;")
        self.rec_status_label.setWordWrap(True)
        sidebar_layout.addWidget(self.rec_status_label)
        
        sidebar_layout.addSpacing(20)
        sidebar_layout.addWidget(self._create_section_header("TEAM BROADCAST"))
        
        self.btn_broadcast = QPushButton("START BROADCASTING")
        self.btn_broadcast.setObjectName("ActionBroadcast")
        self.btn_broadcast.clicked.connect(self.toggle_broadcasting)
        sidebar_layout.addWidget(self.btn_broadcast)
        
        sidebar_layout.addStretch()
        
        # Guide Button
        self.btn_guide = QPushButton("SYSTEM STARTUP GUIDE")
        self.btn_guide.setObjectName("ActionGuide")
        self.btn_guide.clicked.connect(self.show_guide)
        sidebar_layout.addWidget(self.btn_guide)
        
        self.dash_layout.addWidget(sidebar)
        
        # Dashboard Content (Dynamic Flow)
        self.dash_content_widget = QWidget()
        self.dash_content = QVBoxLayout(self.dash_content_widget)
        self.dash_content.setContentsMargins(5, 5, 5, 0)
        self.dash_content.setSpacing(5)
        
        self.scroll_dash = QScrollArea()
        self.scroll_dash.setWidgetResizable(True)
        self.matrix_container = QWidget()
        self.matrix_container.setObjectName("MainContainer")
        self.matrix_grid = QGridLayout(self.matrix_container)
        self.matrix_grid.setSpacing(5)
        self.matrix_grid.setContentsMargins(5, 5, 5, 5)
        self.scroll_dash.setWidget(self.matrix_container)
        self.dash_content.addWidget(self.scroll_dash, 2)
        
        # Map Area (X-Y Spatial)
        self.map_widget = TrajectoryWidget()
        self.dash_content.addWidget(self.map_widget, 1)
        
        # --- MANUAL OVERLAY ---
        self.manual_overlay = QWidget()
        self.manual_overlay.setStyleSheet(f"background-color: {Styles.CLAUDE_BG};")
        overlay_layout = QVBoxLayout(self.manual_overlay)
        overlay_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        warning_icon = QLabel("⚠️")
        warning_icon.setStyleSheet("font-size: 120px; color: #FF4444;")
        warning_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        warning_text = QLabel("ARABA ŞU ANDA MANUEL KONTROL MODUNDA")
        warning_text.setStyleSheet(f"color: #FF4444; font-size: 32px; font-weight: bold;")
        warning_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        warning_sub = QLabel("Otonom moda geçilene kadar telemetri verileri gizlenmiştir.")
        warning_sub.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 16px;")
        warning_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        overlay_layout.addWidget(warning_icon)
        overlay_layout.addWidget(warning_text)
        overlay_layout.addWidget(warning_sub)
        
        self.dash_stack = QStackedWidget()
        self.dash_stack.addWidget(self.dash_content_widget)
        self.dash_stack.addWidget(self.manual_overlay)
        
        self.dash_layout.addWidget(self.dash_stack, 1)
        
        self.rebuild_dashboard()
        
        # --- SETTINGS ---
        self.settings_tab = SettingsTab(self.engine, self.settings_mgr)
        self.settings_tab.settings_saved.connect(self.rebuild_dashboard)
        
        self.stack.addWidget(self.dash_tab)
        self.stack.addWidget(self.settings_tab)

    def switch_page(self, index):
        if index == self.stack.currentIndex():
            return
        self.stack.setCurrentIndex(index)
        # Update button styles
        self.btn_dash_nav.setObjectName("NavButtonActive" if index == 0 else "NavButton")
        self.btn_set_nav.setObjectName("NavButtonActive" if index == 1 else "NavButton")
        self.btn_dash_nav.setStyle(self.btn_dash_nav.style())
        self.btn_set_nav.setStyle(self.btn_set_nav.style())

    def _create_section_header(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("SectionHeader")
        return lbl

    def rebuild_dashboard(self):
        # Clear existing
        for i in reversed(range(self.matrix_grid.count())): 
            widget = self.matrix_grid.itemAt(i).widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        self.metric_widgets = []
        
        # Sync spatial keys with engine
        map_config = self.settings_mgr.get_map_mapping()
        self.engine.set_spatial_keys(map_config.get("X"), map_config.get("Y"))
        
        metrics = [m for m in self.settings_mgr.get_metrics() if m.get("label") and m.get("key")]
        if not metrics:
            empty_lbl = QLabel("NO DATA METRICS CONFIGURED. GO TO SETTINGS.")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 14px;")
            self.matrix_grid.addWidget(empty_lbl, 0, 0)
            return

        # Auto-scale columns based on count
        ncols = 3 if len(metrics) > 2 else len(metrics)
        if len(metrics) > 6: ncols = 4
        
        # Dynamic Layout Balancing
        if len(metrics) <= ncols:
            self.dash_content.setStretch(0, 1)
            self.dash_content.setStretch(1, 3)
        else:
            self.dash_content.setStretch(0, 2)
            self.dash_content.setStretch(1, 1)
            
        pattern = [Styles.CLAUDE_ACCENT, Styles.SOFT_BLUE, Styles.SOFT_GREEN]
        
        for i, m in enumerate(metrics):
            row = i // ncols
            col = i % ncols
            card_color = pattern[i % len(pattern)]
            card = MetricGraphCard(
                m["label"], 
                color=card_color,
                unit=m.get("unit", ""),
                min_threshold=m.get("min_threshold"),
                max_threshold=m.get("max_threshold"),
                alert_callback=self.assistant.alert
            )
            self.matrix_grid.addWidget(card, row, col)
            self.metric_widgets.append((m["key"], card))

    def refresh_ports(self):
        current = self.port_combo.currentText()
        self.port_combo.clear()
        ports = self.engine.get_available_ports()
        self.port_combo.addItems(ports)
        if current in ports:
            self.port_combo.setCurrentText(current)


    def toggle_connection(self):
        if not self.engine.running:
            port = self.port_combo.currentText()
            baud = int(self.baud_combo.currentText())
            # Session Reset: Clear local data and UI
            self._latest_data = {}
            self.rebuild_dashboard()
            self.engine.connect_device(port, baud, mock=False)
        else:
            self.engine.disconnect_device()

    def on_status_changed(self, msg, active):
        self.status_label.setText(f"STATUS: {msg}")
        self.btn_connect.setText("KILL CONNECTION" if active else "CONNECT DEVICE")
        color = Styles.SOFT_GREEN if active else Styles.CLAUDE_ACCENT
        self.status_label.setStyleSheet(f"color: {color};")

    def on_link_quality(self, hz, total_packets):
        self.link_label.setText(f"LINK: {hz} Hz | {total_packets} PKT")
        # Color code: green if > 5 Hz, yellow if > 1 Hz, red if < 1 Hz
        if hz >= 5:
            color = Styles.SOFT_GREEN
        elif hz >= 1:
            color = "#FFD700"  # Gold/Yellow
        else:
            color = Styles.SOFT_RED
        self.link_label.setStyleSheet(f"color: {color}; font-size: 9px;")

    def on_trajectory_received(self, x, y):
        self._latest_traj = (x, y)
        self._update_ui_graphs()

    def on_data_received(self, data):
        self._latest_data.update(data)
        self._update_ui_graphs()

    def _update_ui_graphs(self):
        # 1. Route to Dynamic Cards (Throttled)
        if self._latest_data:
            data = self._latest_data.copy()
            self._latest_data.clear()
            
            # --- AUTONOMOUS OVERLAY LOGIC ---
            auto_key = self.settings_mgr.get_autonomous_mapping()
            if auto_key and auto_key in data:
                # Assuming 0 is Manual, >0 or 1 is Auto.
                self._last_auto_state = data[auto_key]['val']
                
            if self._last_auto_state == 0:
                if self.dash_stack.currentIndex() != 1:
                    self.dash_stack.setCurrentIndex(1)
                return # Completely skip updating graphs/maps so they are "frozen" and hidden
            else:
                if self.dash_stack.currentIndex() != 0:
                    self.dash_stack.setCurrentIndex(0)
                    
            for m_key, widget in self.metric_widgets:
                if m_key in data:
                    info = data[m_key]
                    widget.update_data(info['val'], info['avg'])
            
            # 1.1 Update Broadcaster (Only mapped metrics)
            if self.broadcaster.active:
                active_keys = [m['key'] for m in self.settings_mgr.get_metrics()]
                filtered_data = {k: v for k, v in data.items() if k in active_keys}
                if filtered_data:
                    self.broadcaster.update_data(filtered_data)
                    
        # 2. Update Spatial Map (Throttled)
        if self._latest_traj:
            self.map_widget.update_position(*self._latest_traj)
            self._latest_traj = None

    def toggle_recording(self):
        if not self.data_logger.is_active:
            log_dir = self.settings_mgr.get_log_directory()
            self.data_logger.start(log_dir=log_dir)
            self.btn_rec.setText("STOP RECORDING")
            self.btn_rec.setObjectName("ActionStop")
            self.btn_rec.setStyle(self.btn_rec.style()) # Trigger refresh
            self.rec_status_label.setText(f"REC: {self.data_logger.filepath}")
            self.rec_status_label.setStyleSheet(f"color: {Styles.SOFT_RED}; font-size: 8px; font-weight: bold;")
        else:
            self.data_logger.stop()
            self.btn_rec.setText("START RECORDING")
            self.btn_rec.setObjectName("") # Back to default
            self.btn_rec.setStyle(self.btn_rec.style())
            self.rec_status_label.setText("RECORDING SAVED")
            self.rec_status_label.setStyleSheet(f"color: {Styles.SOFT_GREEN}; font-size: 8px; font-weight: bold;")

    def toggle_broadcasting(self):
        if not self.broadcaster.active:
            # Try to start
            if self.broadcaster.start():
                self.btn_broadcast.setText("LIVE BROADCASTING")
                self.btn_broadcast.setProperty("active", "true")
                self.btn_broadcast.setStyle(self.btn_broadcast.style())
                self._pulse_counter = 0
                self._pulse_timer.start(50) # Very fast for smooth sine movement
            else:
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "NO CONNECTION", "Internet connection is required for broadcasting!")
        else:
            self.broadcaster.stop()
            self._pulse_timer.stop()
            self.btn_broadcast.setText("START BROADCASTING")
            self.btn_broadcast.setProperty("active", "false")
            self.btn_broadcast.setStyle(self.btn_broadcast.style())

    def _toggle_pulse_visual(self):
        # Smooth Sinusoidal Glow
        self._pulse_counter = (self._pulse_counter + 1) % 100
        # sin goes from -1 to 1, we map it to 0.1 to 0.8 alpha
        alpha = 0.45 + 0.35 * math.sin(self._pulse_counter * 0.15)
        self.btn_broadcast.setStyleSheet(
            f"background-color: rgba(255, 82, 82, {alpha}); color: white; border: 1px solid rgba(255, 255, 255, {alpha});"
        )
            
    def show_toast(self, message, color=Styles.SOFT_BLUE):
        """Show a temporary floating notification."""
        toast = QLabel(message, self)
        toast.setObjectName("Toast")
        toast.setStyleSheet(f"""
            QLabel#Toast {{
                background-color: {Styles.CLAUDE_CARD};
                color: {color};
                border: 1px solid {color};
                border-radius: 10px;
                padding: 10px 20px;
                font-size: 11px;
                font-weight: bold;
            }}
        """)
        toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
        toast.adjustSize()
        
        # Position at bottom center
        x = (self.width() - toast.width()) // 2
        y = self.height() - toast.height() - 80
        toast.move(x, y)
        toast.show()
        
        # Fade out / Close after 2000ms
        QTimer.singleShot(2000, toast.deleteLater)

    def send_start(self):
        cmd = self.settings_mgr.get_command("START")
        self.engine.send_cmd(cmd)
        self.show_toast("COMMAND SENT: START SEQUENCE", Styles.SOFT_GREEN)

    def send_stop(self):
        cmd = self.settings_mgr.get_command("STOP")
        self.engine.send_cmd(cmd)
        self.show_toast("COMMAND SENT: EMERGENCY STOP", Styles.SOFT_RED)

    def show_guide(self):
        SystemGuideDialog(self).exec()

    def closeEvent(self, event):
        """Clean shutdown of all subsystems."""
        self.broadcaster.stop()
        if self.engine.running:
            self.engine.disconnect_device()
        if self.data_logger.is_active:
            self.data_logger.stop()
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Keep manual mode warning centered if it exists
        if hasattr(self, 'manual_warning_lbl') and self.manual_warning_lbl.isVisible():
            self.manual_warning_lbl.setGeometry(0, 0, self.width(), self.height())
            
        # Keep toast centered if it exists
        if hasattr(self, 'toast_label') and self.toast_label.isVisible():
            x = (self.width() - self.toast_label.width()) // 2
            self.toast_label.move(x, 60)

    def show_toast_warning(self, start_id, end_id, count):
        """Show a temporary floating notification for dropped packets."""
        msg = f"⚠️ KAYIP PAKET: {count} Paket Düştü (ID: {start_id} - {end_id})"
        self.toast_label.setText(msg)
        self.toast_label.adjustSize()
        x = (self.width() - self.toast_label.width()) // 2
        self.toast_label.move(x, 60)
        self.toast_label.show()
        self.toast_label.raise_()
        
        # Hide after 5 seconds
        QTimer.singleShot(5000, self.toast_label.hide)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set Global Font for the whole application
    f1_font = QFont("Formula1 Display Bold")
    if f1_font.exactMatch() or True: # Force it
        app.setFont(f1_font)
        
    window = CockpitApp()
    window.show()
    sys.exit(app.exec())
