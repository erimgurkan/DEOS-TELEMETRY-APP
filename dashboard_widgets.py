import pyqtgraph as pg
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QDialog, QMenu, QPushButton
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
import numpy as np
from styles import Styles

class MetricGraphCard(QFrame):
    def __init__(self, display_title, color=Styles.TEXT_MUTE, unit="", 
                 min_threshold=None, max_threshold=None, alert_callback=None, parent=None):
        super().__init__(parent)
        self.setObjectName("DashboardCard")
        self.display_title = display_title
        self.unit = unit
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
        self.alert_callback = alert_callback
        self._paused = False
        self._alert_active = False
        
        # Interpolation / Smoothness (Removed artificial animation)
        self.current_display_val = 0.0
        self.target_val = 0.0
        
        self._expanded_curve = None
        self._expanded_val_lbl = None
        
        self.card_layout = QVBoxLayout(self)
        self.card_layout.setContentsMargins(10, 10, 10, 5)
        self.card_layout.setSpacing(2)
        
        # Header
        self.header_layout = QHBoxLayout()
        
        self.trend_label = QLabel("")
        self.trend_label.setStyleSheet("color: white; font-weight: bold; font-size: 14px;")
        self.trend_label.setFixedWidth(20)
        
        self.title_label = QLabel(display_title.upper())
        self.title_label.setObjectName("MetricTitle")
        
        # Unit label next to title
        unit_text = f" [{self.unit}]" if self.unit else ""
        self.unit_label = QLabel(unit_text)
        self.unit_label.setStyleSheet(f"color: {Styles.SOFT_BLUE}; font-size: 9px; font-weight: 600;")
        
        self.value_label = QLabel("--")
        self.value_label.setObjectName("MetricValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        # Alert icon (hidden by default)
        self.alert_icon = QLabel("⚠")
        self.alert_icon.setStyleSheet(f"color: {Styles.SOFT_RED}; font-size: 18px; font-weight: bold;")
        self.alert_icon.setFixedWidth(22)
        self.alert_icon.hide()
        
        self.header_layout.addWidget(self.trend_label)
        self.header_layout.addWidget(self.title_label)
        self.header_layout.addWidget(self.unit_label)
        self.header_layout.addWidget(self.alert_icon)
        self.header_layout.addStretch()
        self.header_layout.addWidget(self.value_label)
        self.card_layout.addLayout(self.header_layout)
        
        self.last_value = None
        self._normal_border = f"1px solid {Styles.CLAUDE_BORDER}"
        
        # AVG + Threshold info
        self.info_layout = QHBoxLayout()
        self.avg_label = QLabel("AVG: --")
        self.avg_label.setObjectName("MetricAvg")
        self.info_layout.addWidget(self.avg_label)
        
        # Show threshold range if set
        thresh_parts = []
        if self.min_threshold is not None:
            thresh_parts.append(f"MIN: {self.min_threshold}")
        if self.max_threshold is not None:
            thresh_parts.append(f"MAX: {self.max_threshold}")
        thresh_text = "  |  ".join(thresh_parts) if thresh_parts else ""
        
        self.thresh_label = QLabel(thresh_text)
        self.thresh_label.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 8px;")
        self.info_layout.addStretch()
        self.info_layout.addWidget(self.thresh_label)
        self.card_layout.addLayout(self.info_layout)
        
        # Pause indicator
        self.pause_label = QLabel("")
        self.pause_label.setStyleSheet(f"color: {Styles.SOFT_RED}; font-size: 8px; font-weight: 600;")
        self.pause_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.card_layout.addWidget(self.pause_label)
        
        # Plot
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground(Styles.CLAUDE_BG)
        self.plot_widget.setContentsMargins(0, 0, 0, 0)
        self.plot_widget.setMouseEnabled(x=False, y=False)
        
        # Grid setup
        self.plot_widget.getAxis('left').setPen(Styles.CLAUDE_BORDER)
        self.plot_widget.getAxis('bottom').setPen(Styles.CLAUDE_BORDER)
        
        axis_font = QFont('Formula1 Display Bold', 7)
        self.plot_widget.getAxis('left').setStyle(tickLength=5, showValues=True)
        self.plot_widget.getAxis('left').setTextPen(Styles.TEXT_MUTE)
        self.plot_widget.getAxis('left').setTickFont(axis_font)
        self.plot_widget.getAxis('bottom').setStyle(tickLength=0, showValues=False)
        
        self.plot_widget.setFixedHeight(130)
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        
        # --- DYNAMIC RANGE OPTIMIZATION ---
        # Make small changes visible by tight auto-scaling
        self.plot_widget.enableAutoRange(axis='y')
        self.plot_widget.setClipToView(True) 
        
        self.pen = pg.mkPen(color=color, width=4, antialias=True)
        self._color = color
        self.data_buffer = np.zeros(200)
        # We don't use fillLevel=0 anymore because it forces the Y-axis to include 0, 
        # which makes high-value data (like 78V) look like a flat line.
        self.curve = self.plot_widget.plot(self.data_buffer, pen=self.pen)
        
        # Threshold lines on graph
        self.min_line = None
        self.max_line = None
        if self.min_threshold is not None:
            self.min_line = pg.InfiniteLine(
                pos=self.min_threshold, angle=0,
                pen=pg.mkPen(Styles.SOFT_RED, width=1, style=Qt.PenStyle.DashLine)
            )
            self.plot_widget.addItem(self.min_line)
        if self.max_threshold is not None:
            self.max_line = pg.InfiniteLine(
                pos=self.max_threshold, angle=0,
                pen=pg.mkPen(Styles.SOFT_RED, width=1, style=Qt.PenStyle.DashLine)
            )
            self.plot_widget.addItem(self.max_line)
        
        self.card_layout.addWidget(self.plot_widget)
        
        # Enable context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def mouseDoubleClickEvent(self, event):
        """Double-click to open expanded view in a separate dialog."""
        self._open_expanded_dialog()
        super().mouseDoubleClickEvent(event)

    def _show_context_menu(self, pos):
        """Right-click context menu for pause/resume."""
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {Styles.CLAUDE_CARD};
                color: {Styles.TEXT_WHITE};
                border: 1px solid {Styles.CLAUDE_BORDER};
                font-family: 'Exo 2', sans-serif;
                font-size: 10px;
                padding: 5px;
            }}
            QMenu::item:selected {{
                background-color: {Styles.SOFT_BLUE};
            }}
        """)
        
        if self._paused:
            action_pause = menu.addAction("▶ RESUME GRAPH")
        else:
            action_pause = menu.addAction("⏸ PAUSE GRAPH")
        
        action_expand = menu.addAction("⬜ EXPAND VIEW")
        
        action = menu.exec(self.mapToGlobal(pos))
        if action == action_pause:
            self._toggle_pause()
        elif action == action_expand:
            self._open_expanded_dialog()

    def _toggle_pause(self):
        """Toggle pause state."""
        self._paused = not self._paused
        if self._paused:
            self.pause_label.setText("⏸ PAUSED")
            self.plot_widget.setMouseEnabled(x=True, y=True)  # Allow zoom/pan when paused
        else:
            self.pause_label.setText("")
            self.plot_widget.setMouseEnabled(x=False, y=False)
            self.plot_widget.enableAutoRange()  # Reset view

    def _open_expanded_dialog(self):
        """Open a large dialog showing the same graph data."""
        dialog = QDialog(self.window())
        dialog.setWindowTitle(f"EXPANDED: {self.display_title.upper()}")
        dialog.resize(900, 500)
        dialog.setStyleSheet(Styles.QSS)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Header
        header = QLabel(f"{self.display_title.upper()}  {self.unit}")
        header.setStyleSheet(f"color: {Styles.TEXT_WHITE}; font-size: 18px; font-weight: bold;")
        layout.addWidget(header)
        
        val_text = self.value_label.text()
        val_lbl = QLabel(f"CURRENT: {val_text}  |  {self.avg_label.text()}")
        val_lbl.setStyleSheet(f"color: {Styles.TEXT_MUTE}; font-size: 14px;")
        layout.addWidget(val_lbl)
        
        # Big plot with same data
        big_plot = pg.PlotWidget()
        big_plot.setBackground(Styles.CLAUDE_CARD)
        big_plot.showGrid(x=True, y=True, alpha=0.5)
        big_plot.setMouseEnabled(x=True, y=True)  # Full interaction in expanded view
        
        axis_font = QFont('Formula1 Display Bold', 9)
        big_plot.getAxis('left').setPen(Styles.CLAUDE_BORDER)
        big_plot.getAxis('bottom').setPen(Styles.CLAUDE_BORDER)
        big_plot.getAxis('left').setTextPen(Styles.TEXT_MUTE)
        big_plot.getAxis('left').setTickFont(axis_font)
        
        fill_brush = pg.mkBrush(self._color + '28')
        self._expanded_curve = big_plot.plot(self.data_buffer, pen=self.pen, fillLevel=0, fillBrush=fill_brush)
        self._expanded_val_lbl = val_lbl
        
        if self.min_threshold is not None:
            big_plot.addItem(pg.InfiniteLine(
                pos=self.min_threshold, angle=0,
                pen=pg.mkPen(Styles.SOFT_RED, width=1, style=Qt.PenStyle.DashLine)
            ))
        if self.max_threshold is not None:
            big_plot.addItem(pg.InfiniteLine(
                pos=self.max_threshold, angle=0,
                pen=pg.mkPen(Styles.SOFT_RED, width=1, style=Qt.PenStyle.DashLine)
            ))
        
        layout.addWidget(big_plot)
        
        btn_close = QPushButton("CLOSE")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)
        
        dialog.finished.connect(lambda: setattr(self, '_expanded_curve', None))
        dialog.finished.connect(lambda: setattr(self, '_expanded_val_lbl', None))
        
        dialog.exec()

    def _check_threshold(self, val):
        """Check if value is outside threshold and update visual alert."""
        if not isinstance(val, (int, float)):
            return
        
        in_alarm = False
        alert_msg = ""
        if self.min_threshold is not None and val < self.min_threshold:
            in_alarm = True
            alert_msg = "too low"
        elif self.max_threshold is not None and val > self.max_threshold:
            in_alarm = True
            alert_msg = "too high"
            
        if in_alarm:
            if not self._alert_active:
                self._alert_active = True
                self.alert_icon.show()
                # Use a very specific selector to override global QSS
                self.setStyleSheet(f"QFrame#DashboardCard {{ border: 2px solid {Styles.SOFT_RED}; border-radius: 24px; }}")
                self.value_label.setStyleSheet(f"color: {Styles.SOFT_RED}; font-family: 'Formula1 Display Bold'; font-size: 28px; font-weight: bold;")
                
            # Call voice assistant alert (has its own internal cooldown)
            if self.alert_callback and alert_msg:
                try:
                    self.alert_callback(self.display_title, alert_msg)
                except Exception as e:
                    print(f"Voice alert error: {e}")
        elif self._alert_active:
            self._alert_active = False
            self.alert_icon.hide()
            self.setStyleSheet("") # Revert to global QSS
            self.value_label.setStyleSheet("")
            self.value_label.setObjectName("MetricValue")

    def update_data(self, val, avg):
        if self._paused:
            return
            
        if isinstance(val, (int, float)):
            # Update Trend Arrow
            if self.target_val is not None:
                if val > self.target_val:
                    self.trend_label.setText("▲")
                elif val < self.target_val:
                    self.trend_label.setText("▼")
            
            self.target_val = val
            self.current_display_val = val
            
            # Check threshold alarm (on actual raw data)
            self._check_threshold(val)
            
            # Update Visuals and Buffer synchronously with data
            unit_suffix = f" {self.unit}" if self.unit else ""
            self.value_label.setText(f"{self.current_display_val:.2f}{unit_suffix}")
            
            self.data_buffer[:-1] = self.data_buffer[1:]
            self.data_buffer[-1] = self.current_display_val
            self.curve.setData(self.data_buffer)
            if self._expanded_curve:
                self._expanded_curve.setData(self.data_buffer)
            if self._expanded_val_lbl:
                self._expanded_val_lbl.setText(f"CURRENT: {self.value_label.text()}  |  {self.avg_label.text()}")
        else:
            self.value_label.setText(str(val))
            self.target_val = 0.0 # reset for non-numeric
            
        if avg is not None:
            unit_suffix = f" {self.unit}" if self.unit else ""
            self.avg_label.setText(f"AVG: {avg:.2f}{unit_suffix}")

    def reset_data(self):
        """Reset the graph buffers for a fresh start."""
        self.data_buffer = np.zeros(200)
        self.curve.setData(self.data_buffer)
        if self._expanded_curve:
            self._expanded_curve.setData(self.data_buffer)
        self.value_label.setText("--")
        self.avg_label.setText("AVG: --")
        self.trend_label.setText("")
        self.target_val = 0.0
        self.current_display_val = 0.0

class TrajectoryWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DashboardCard")
        self.traj_layout = QVBoxLayout(self)
        self.traj_layout.setContentsMargins(10, 10, 10, 10)
        
        self.header = QLabel("SPATIAL LOCALIZATION - TRAJECTORY")
        self.header.setObjectName("MetricTitle")
        self.traj_layout.addWidget(self.header)
        
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('transparent')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        
        # Meters Labeling
        label_style = {'color': Styles.TEXT_MUTE, 'font-size': '10px', 'font-family': 'Formula1 Display Bold'}
        self.plot_widget.setLabel('bottom', 'X Local (m)', **label_style)
        self.plot_widget.setLabel('left', 'Y Local (m)', **label_style)
        
        # Grid lines color and fonts
        self.plot_widget.getAxis('left').setPen(Styles.CLAUDE_BORDER)
        self.plot_widget.getAxis('bottom').setPen(Styles.CLAUDE_BORDER)
        self.plot_widget.getAxis('left').setTextPen(Styles.TEXT_MUTE)
        self.plot_widget.getAxis('bottom').setTextPen(Styles.TEXT_MUTE)
        axis_font = QFont('Formula1 Display Bold', 8)
        self.plot_widget.getAxis('left').setTickFont(axis_font)
        self.plot_widget.getAxis('bottom').setTickFont(axis_font)
        
        self.path_curve = self.plot_widget.plot(pen=pg.mkPen(Styles.TEXT_WHITE, width=4, antialias=True))
        
        self.current_pos = pg.ScatterPlotItem(
            pen=None, symbol='t1', brush=Styles.CLAUDE_ACCENT, size=18
        )
        self.plot_widget.addItem(self.current_pos)
        
        self.x_data = []
        self.y_data = []
        
        self.traj_layout.addWidget(self.plot_widget)

    def update_position(self, x, y, yaw=0.0):
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            return
        self.x_data.append(x)
        self.y_data.append(y)
        
        if len(self.x_data) > 2000:
            self.x_data.pop(0)
            self.y_data.pop(0)
            
        self.path_curve.setData(self.x_data, self.y_data)
        
        # Use -yaw to assume clockwise rotation from north (t1 points up at 0 deg)
        self.current_pos.setData(x=[x], y=[y], symbolAngle=[-yaw])

    def reset_data(self):
        """Clear the trajectory trail."""
        self.x_data = []
        self.y_data = []
        self.path_curve.setData([], [])
        self.current_pos.setData(x=[], y=[])
