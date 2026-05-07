from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QPushButton
from PyQt6.QtCore import Qt
from styles import Styles

class MappingDialog(QDialog):
    def __init__(self, discovered_keys, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ADD NEW TELEMETRY METRIC")
        self.setFixedWidth(450)
        self.setStyleSheet(Styles.QSS)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(30, 30, 30, 30)
        self.layout.setSpacing(15)
        
        # Display Name
        self.layout.addWidget(QLabel("DISPLAY NAME (INTERFACE):"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. BATTERY VOLTAGE")
        self.layout.addWidget(self.name_edit)
        
        # Serial Key
        self.layout.addWidget(QLabel("SERIAL DATA SOURCE (KEY):"))
        self.key_combo = QComboBox()
        self.key_combo.addItem("--- SELECT FROM HARDWARE ---", "")
        for key in sorted(discovered_keys):
            self.key_combo.addItem(key, key)
        self.layout.addWidget(self.key_combo)
        
        # Unit Selection
        self.layout.addWidget(QLabel("UNIT:"))
        self.unit_combo = QComboBox()
        self.unit_combo.setEditable(True)  # Allow custom units
        self.unit_combo.addItems(["", "V", "A", "W", "°C", "km/h", "m/s", "RPM", "%", "m", "mm", "ms", "Hz", "bar", "PSI", "g", "°"])
        self.unit_combo.setCurrentText("")
        self.layout.addWidget(self.unit_combo)
        
        # Threshold Row
        self.layout.addWidget(QLabel("ALARM THRESHOLDS (OPTIONAL):"))
        thresh_row = QHBoxLayout()
        
        self.min_edit = QLineEdit()
        self.min_edit.setPlaceholderText("MIN (e.g. 10)")
        self.max_edit = QLineEdit()
        self.max_edit.setPlaceholderText("MAX (e.g. 80)")
        
        thresh_row.addWidget(QLabel("MIN:"))
        thresh_row.addWidget(self.min_edit)
        thresh_row.addSpacing(10)
        thresh_row.addWidget(QLabel("MAX:"))
        thresh_row.addWidget(self.max_edit)
        self.layout.addLayout(thresh_row)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.btn_cancel = QPushButton("CANCEL")
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_save = QPushButton("ADD METRIC")
        self.btn_save.setObjectName("ActionStart")
        self.btn_save.clicked.connect(self.accept)
        
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_save)
        self.layout.addLayout(btn_layout)

    def _parse_float(self, text):
        """Parse text to float, return None if empty/invalid."""
        text = text.strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None

    def get_data(self):
        return {
            "label": self.name_edit.text().strip(),
            "key": self.key_combo.currentData(),
            "unit": self.unit_combo.currentText().strip(),
            "min_threshold": self._parse_float(self.min_edit.text()),
            "max_threshold": self._parse_float(self.max_edit.text())
        }
    
class InfoDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("TEK-TELEMETRY DATA PROTOCOL")
        self.setFixedWidth(500)
        self.setStyleSheet(Styles.QSS)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30,30,30,30)
        
        title = QLabel("HARDWARE INTEGRATION GUIDE")
        title.setStyleSheet(f"color: {Styles.CLAUDE_ACCENT}; font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        content = QLabel(
            "To capture data dynamically, ensure your vehicle sends a JSON block\n"
            "over the serial port (LoRa/USB). The system will auto-detect keys.\n\n"
            "EXAMPLE JSON STRUCTURE:\n"
            "{\n"
            "  \"speed_v\": 45.2,\n"
            "  \"v_bat\": 12.4,\n"
            "  \"gps_x\": 102.1,\n"
            "  \"gps_y\": 50.4\n"
            "}\n\n"
            "Note: Use clean key names (no special chars) for best results."
        )
        content.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px;")
        layout.addWidget(content)
        
        btn = QPushButton("UNDERSTOOD")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)

class SystemGuideDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SYSTEM STARTUP & OPERATIONAL GUIDE")
        self.setFixedWidth(550)
        self.setStyleSheet(Styles.QSS)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        title = QLabel("HOW TO INITIALIZE THE COCKPIT")
        title.setStyleSheet(f"color: {Styles.SOFT_GREEN}; font-weight: bold; font-size: 14px; letter-spacing: 1px;")
        layout.addWidget(title)
        
        guide_text = (
            "<b>1. REFRESH PORTS:</b> Click this to scan your computer (Device Manager) for active hardware connections. "
            "If your device isn't listed, check your USB/LoRa cable.\n\n"
            "<b>2. SELECT COM PORT:</b> Pick the specific port assigned to your telemetry hardware (e.g., COM3, COM9).\n\n"
            "<b>3. BAUD RATE:</b> Set the communication speed. For most LoRa/High-speed modules, <b>115200</b> is standard.\n\n"
            "<b>4. CONNECT DEVICE:</b> Click to open the data stream. If the status bar turns <b>GREEN</b>, you are receiving data.\n\n"
            "<b>5. DYNAMIC MAPPING:</b> Go to the 'SYSTEM SETTINGS' tab to add meters, graphs, and map coordinates. "
            "The system will automatically detect incoming keys once connected.\n\n"
            "<b>6. MISSION CONTROL:</b> Once mapped, use START MISSION to send the initiation packet to your vehicle."
        )
        
        lbl = QLabel(guide_text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-size: 11px; line-height: 150%;")
        layout.addWidget(lbl)
        
        btn_close = QPushButton("CLOSE GUIDE")
        btn_close.setObjectName("ActionGuide")
        btn_close.setFixedWidth(120)
        btn_close.setStyleSheet("text-align: center; border: none; font-size: 10px; color: #8E8E8E;")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignCenter)
