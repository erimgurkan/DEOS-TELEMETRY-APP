from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QLineEdit, QPushButton, QScrollArea, QFrame, QMessageBox, QFileDialog, QSizePolicy
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon
from styles import Styles
from settings_manager import SettingsManager
from mapping_dialog import MappingDialog, InfoDialog
import os

class SettingsTab(QWidget):
    settings_saved = pyqtSignal()
    
    def __init__(self, engine, settings_mgr, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsTab")
        self.engine = engine
        self.settings_mgr = settings_mgr
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(30, 30, 30, 30)
        self.layout.setSpacing(20)
        
        # --- TOP BUTTONS ---
        top_btn_layout = QHBoxLayout()
        
        self.btn_add = QPushButton("ADD DATA METRIC")
        self.btn_add.setObjectName("ActionAdd") # Ferrari Red
        self.btn_add.clicked.connect(self.show_add_dialog)
        
        self.btn_info = QPushButton("DATA PROTOCOL (?)")
        self.btn_info.setFixedWidth(180)
        self.btn_info.clicked.connect(self.show_info_dialog)
        
        top_btn_layout.addWidget(self.btn_add)
        top_btn_layout.addWidget(self.btn_info)
        self.layout.addLayout(top_btn_layout)
        
        # --- SCROLL AREA for Dynamic metrics ---
        self.layout.addWidget(self._create_header("ACTIVE DATA MAPPINGS"))
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.metrics_list_layout = QVBoxLayout(self.scroll_content)
        self.metrics_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        scroll.setWidget(self.scroll_content)
        self.layout.addWidget(scroll)  # Removed stretch factor 2 to stop aggressive squishing
        
        # --- CONFIG ROW (MAP & AUTONOMOUS) ---
        config_row = QHBoxLayout()
        config_row.setSpacing(20)
        
        # Left Side: Spatial Map
        map_col = QVBoxLayout()
        map_col.addWidget(self._create_header("SPATIAL MAP CONFIGURATION (METERS)"))
        
        map_container = QFrame()
        map_container.setStyleSheet(f"background: {Styles.CLAUDE_CARD}; border: 1px solid {Styles.CLAUDE_BORDER}; border-radius: 12px;")
        map_layout = QVBoxLayout(map_container)
        
        map_conf = self.settings_mgr.get_map_mapping()
        self.x_combo = self._create_map_row("X", map_conf.get("X", ""))
        self.y_combo = self._create_map_row("Y", map_conf.get("Y", ""))
        
        map_layout.addWidget(self.x_combo.parent_widget)
        map_layout.addWidget(self.y_combo.parent_widget)
        
        self.map_ui = {"X": self.x_combo, "Y": self.y_combo}
        map_col.addWidget(map_container)
        
        # Right Side: Autonomous & Gyro Mode
        auto_col = QVBoxLayout()
        auto_col.addWidget(self._create_header("AUTONOMOUS & GYRO CONFIG"))
        
        auto_container = QFrame()
        auto_container.setStyleSheet(f"background: {Styles.CLAUDE_CARD}; border: 1px solid {Styles.CLAUDE_BORDER}; border-radius: 12px;")
        auto_layout = QVBoxLayout(auto_container)
        
        self.auto_combo = self._create_map_row("MODE", self.settings_mgr.get_autonomous_mapping())
        self.yaw_combo = self._create_map_row("YAW", map_conf.get("YAW", ""))
        self.map_ui["YAW"] = self.yaw_combo
        
        auto_layout.addWidget(self.auto_combo.parent_widget)
        auto_layout.addWidget(self.yaw_combo.parent_widget)
        auto_col.addWidget(auto_container)
        
        config_row.addLayout(map_col)
        config_row.addLayout(auto_col)
        self.layout.addLayout(config_row)
        
        # Connect to engine for live discovery updates
        self.engine.new_key_detected.connect(self.refresh_spatial_dropdowns)
        
        # --- COMMANDS ---
        self.layout.addWidget(self._create_header("COMMAND PACKET SEQUENCES"))
        cmd_container = QFrame()
        cmd_container.setStyleSheet(f"background: {Styles.CLAUDE_CARD}; border: 1px solid {Styles.CLAUDE_BORDER}; border-radius: 12px;")
        cmd_layout = QVBoxLayout(cmd_container)
        
        self.cmd_ui = {}
        for label in ["START", "STOP"]:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 4, 8, 4)
            lbl = QLabel(f"{label}:")
            lbl.setObjectName("SettingsSmallLabel")
            lbl.setFixedWidth(80)
            edit = QLineEdit(self.settings_mgr.get_command(label))
            edit.setMinimumHeight(28)
            self.cmd_ui[label] = edit
            row_layout.addWidget(lbl)
            row_layout.addWidget(edit)
            cmd_layout.addWidget(row)
            
        self.layout.addWidget(cmd_container)
        
        # --- LOG DIRECTORY ---
        self.layout.addWidget(self._create_header("DATA RECORDING DIRECTORY"))
        log_container = QFrame()
        log_container.setStyleSheet(f"background: {Styles.CLAUDE_CARD}; border: 1px solid {Styles.CLAUDE_BORDER}; border-radius: 12px;")
        log_row_layout = QHBoxLayout(log_container)
        log_row_layout.setContentsMargins(12, 8, 12, 8)
        
        current_log_dir = self.settings_mgr.get_log_directory()
        self.log_dir_edit = QLineEdit(self.mask_path(current_log_dir))
        self.log_dir_edit.setMinimumHeight(28)
        self.log_dir_edit.setPlaceholderText("Default: logs/")
        # Tooltip to show full path if needed
        self.log_dir_edit.setToolTip(current_log_dir)
        
        self.btn_browse = QPushButton("BROWSE")
        self.btn_browse.setFixedWidth(100)
        self.btn_browse.clicked.connect(self.browse_log_directory)
        
        lbl_path = QLabel("PATH:")
        lbl_path.setObjectName("SettingsSmallLabel")
        lbl_path.setStyleSheet(f"color: {Styles.TEXT_MUTE};")
        
        log_row_layout.addWidget(lbl_path)
        log_row_layout.addWidget(self.log_dir_edit)
        log_row_layout.addWidget(self.btn_browse)
        self.layout.addWidget(log_container)
        
        # Final Save
        self.btn_save_all = QPushButton("SAVE SYSTEM CONFIGURATION")
        self.btn_save_all.setObjectName("ActionSave")
        self.btn_save_all.setIcon(QIcon())  # Clear any default icon
        self.btn_save_all.clicked.connect(self.save_all)
        self.layout.addWidget(self.btn_save_all)
        
        self.layout.addStretch()
        
        self.refresh_metrics_list()

    def showEvent(self, event):
        """Automatically purge hardware keys and refresh when entering settings."""
        self.engine.reset_buffers()
        self.refresh_spatial_dropdowns()
        super().showEvent(event)

    def _create_header(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("SectionHeader")
        return lbl

    def get_all_available_keys(self):
        # Combine keys found in live data + keys already in settings
        keys = set(self.engine.discovered_keys)
        for m in self.settings_mgr.get_metrics():
            if m.get("key"): keys.add(m["key"])
        return sorted(list(keys))

    def _create_map_row(self, axis, current_val):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 4, 8, 4)
        lbl = QLabel(f"{axis} SOURCE:")
        lbl.setObjectName("SettingsSmallLabel")
        lbl.setFixedWidth(120)
        combo = QComboBox()
        combo.setMinimumHeight(28)
        combo.setObjectName(f"{axis}_Axis_Combo")
        combo.addItem("--- SELECT ---", "")
        
        all_keys = self.get_all_available_keys()
        for key in all_keys:
            combo.addItem(key, key)
            
        if current_val:
            index = combo.findData(current_val)
            if index >= 0: combo.setCurrentIndex(index)
            else:
                combo.addItem(current_val, current_val)
                combo.setCurrentIndex(combo.count()-1)
        layout.addWidget(lbl)
        layout.addWidget(combo)
        
        # Store for later refresh
        combo.parent_widget = row
        return combo

    def refresh_spatial_dropdowns(self):
        """ Refresh X, Y, Yaw and Autonomous dropdowns with latest discovered/mapped keys """
        all_keys = self.get_all_available_keys()
        
        for combo in [self.x_combo, self.y_combo, self.auto_combo, self.yaw_combo]:
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("--- SELECT ---", "")
            for key in all_keys:
                combo.addItem(key, key)
            
            # Restore selection
            if current:
                idx = combo.findData(current)
                if idx >= 0: combo.setCurrentIndex(idx)
            combo.blockSignals(False)

    def mask_path(self, path):
        """Mask personal info in paths for professional display."""
        if not path: return "Not Set"
        try:
            # Normalize for comparison
            p = os.path.normpath(path).replace('\\', '/')
            home = os.path.normpath(os.path.expanduser("~")).replace('\\', '/')
            
            if p.startswith(home):
                return p.replace(home, "~")
            
            # More aggressive fallback for OneDrive/Documents scenarios
            import re
            p = re.sub(r'([Cc]:/Users/)[^/]+', r'\1~', p)
            return p
        except:
            return "Mission_Control/Logs"

    def refresh_metrics_list(self):
        # Clear
        for i in reversed(range(self.metrics_list_layout.count())):
            self.metrics_list_layout.itemAt(i).widget().setParent(None)
            
        metrics = self.settings_mgr.get_metrics()
        for i, m in enumerate(metrics):
            card = QFrame()
            card.setObjectName("MetricListCard")
            card.setStyleSheet(f"""
                QFrame#MetricListCard {{
                    background: {Styles.CLAUDE_BG}; 
                    border: 1px solid {Styles.CLAUDE_BORDER}; 
                    border-radius: 10px;
                    padding: 6px;
                    margin-bottom: 6px;
                    min-height: 55px;
                }}
            """)
            rl = QHBoxLayout(card)
            rl.setContentsMargins(15, 8, 15, 8)
            
            # Info Column
            info_layout = QVBoxLayout()
            info_layout.setSpacing(4)
            
            title_lbl = QLabel(f"{m['label'].upper()}")
            title_lbl.setStyleSheet(f"color: {Styles.CLAUDE_ACCENT}; font-size: 13px; font-weight: bold;")
            
            key_text = f"DATA SOURCE: {m['key']}"
            if m.get('unit'): key_text += f" | UNIT: {m['unit']}"
            key_lbl = QLabel(key_text)
            key_lbl.setStyleSheet(f"color: {Styles.TEXT_WHITE}; font-size: 10px; opacity: 0.8;")
            
            info_layout.addWidget(title_lbl)
            info_layout.addWidget(key_lbl)
            
            # Threshold Column
            thresh_layout = QVBoxLayout()
            thresh_layout.setAlignment(Qt.AlignmentFlag.AlignRight)
            
            thresh_parts = []
            if m.get("min_threshold") is not None: thresh_parts.append(f"MIN {m['min_threshold']}")
            if m.get("max_threshold") is not None: thresh_parts.append(f"MAX {m['max_threshold']}")
            
            if thresh_parts:
                t_lbl = QLabel(" | ".join(thresh_parts))
                t_lbl.setStyleSheet(f"color: {Styles.SOFT_RED}; font-size: 9px; font-weight: bold;")
                thresh_layout.addWidget(t_lbl)
            
            btn_del = QPushButton("REMOVE")
            btn_del.setFixedWidth(90)
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; 
                    color: {Styles.CLAUDE_ACCENT}; 
                    border: none;
                    border-radius: 8px;
                    font-size: 10px;
                    font-weight: bold;
                    text-align: center;
                    padding: 6px;
                }}
                QPushButton:hover {{ background: rgba(224, 30, 34, 0.1); }}
            """)
            btn_del.clicked.connect(lambda checked, idx=i: self.delete_metric(idx))
            
            rl.addLayout(info_layout)
            rl.addStretch()
            rl.addLayout(thresh_layout)
            rl.addSpacing(25)
            rl.addWidget(btn_del)
            
            self.metrics_list_layout.addWidget(card)

    def show_add_dialog(self):
        all_keys = self.get_all_available_keys()
        dial = MappingDialog(all_keys, self)
        if dial.exec():
            data = dial.get_data()
            if data["label"] and data["key"]:
                self.settings_mgr.add_metric(
                    data["label"], 
                    data["key"],
                    data.get("unit", ""),
                    data.get("min_threshold"),
                    data.get("max_threshold")
                )
                self.refresh_metrics_list()
                self.refresh_spatial_dropdowns()
                self.save_all() # Auto-save and rebuild dashboard

    def show_info_dialog(self):
        InfoDialog(self).exec()

    def delete_metric(self, idx):
        self.settings_mgr.remove_metric(idx)
        self.refresh_metrics_list()
        self.refresh_spatial_dropdowns()
        self.save_all() # Auto-save and rebuild dashboard

    def save_all(self):
        # Map
        for axis, combo in self.map_ui.items():
            self.settings_mgr.update_map(axis, combo.currentData())
            
        # Autonomous
        self.settings_mgr.update_autonomous_mapping(self.auto_combo.currentData())
        
        # Cmds
        for label, edit in self.cmd_ui.items():
            self.settings_mgr.update_command(label, edit.text())
        # Log directory
        self.settings_mgr.update_log_directory(self.log_dir_edit.text().strip())
            
        self.settings_mgr.save()
        self.settings_saved.emit()

    def browse_log_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "SELECT LOG DIRECTORY")
        if directory:
            self.log_dir_edit.setText(directory)
