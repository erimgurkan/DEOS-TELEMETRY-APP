import serial
import serial.tools.list_ports
import threading
import time
import random
import logging
import numpy as np
import math
from PyQt6.QtCore import QObject, pyqtSignal
from parser import TelemetryParser

class TelemetryEngine(QObject):
    data_received = pyqtSignal(dict)
    status_changed = pyqtSignal(str, bool)
    new_key_detected = pyqtSignal(str) # For dynamic dropdown updates
    trajectory_received = pyqtSignal(float, float, float) # X_meters, Y_meters, Yaw_degrees
    link_quality_updated = pyqtSignal(float, int) # Hz, total_packets
    packet_loss_detected = pyqtSignal(int, int, int) # start_id, end_id, dropped_count
    
    MAX_RECONNECT_ATTEMPTS = 5
    RECONNECT_DELAY = 3  # seconds
    
    def __init__(self):
        super().__init__()
        self.serial_inst = None
        self.thread = None
        self.running = False
        self.is_mock = False
        
        self.discovered_keys = set()
        self.buffers = {} 
        self.max_buffer_size = 600
        self._lock = threading.Lock()  # Thread-safe buffer access
        
        # Spatial Processing State
        self.spatial_keys = {"X": None, "Y": None, "YAW": None}
        self.origin = {"lat": None, "lon": None}
        
        # Link Quality Tracking
        self._packet_count = 0
        self._packet_timestamps = []  # Last N timestamps for Hz calc
        self._hz_window = 50  # Calculate Hz over last 50 packets
        self._last_pkt_id = None
        
        # Data Logger (optional, injected from outside)
        self.data_logger = None
        
        # Connection params for auto-reconnect
        self._last_port = None
        self._last_baud = None

    def reset_buffers(self):
        with self._lock:
            self.buffers = {}
            self.discovered_keys = set()
            self._packet_count = 0
            self._packet_timestamps = []
            self._last_pkt_id = None

    @staticmethod
    def get_available_ports():
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]

    def connect_device(self, port: str, baudrate: int, mock: bool = False):
        # Prevent double-connect
        if self.running:
            return False
        
        # Store for auto-reconnect
        self._last_port = port
        self._last_baud = baudrate
        self._packet_count = 0
        self._packet_timestamps = []
        
        self.is_mock = mock
        if self.is_mock:
            self._start_engine_thread(target=self._mock_loop)
            self.status_changed.emit("MOCK SIMULATION ACTIVE", True)
            return True
        
        # Connection attempted in background to prevent UI freeze
        def _attempt_connection():
            try:
                inst = serial.Serial(port, baudrate, timeout=1)
                inst.reset_input_buffer() # Clear old data from OS buffer
                self.serial_inst = inst
                self.reset_buffers() # Clear internal UI buffers for fresh start
                self._start_engine_thread(target=self._read_loop)
                self.status_changed.emit(f"CONNECTED: {port}", True)
            except Exception as e:
                self.status_changed.emit(f"CONN ERROR: {str(e).upper()}", False)
        
        threading.Thread(target=_attempt_connection, daemon=True).start()
        self.status_changed.emit("CONNECTING...", False)
        return True

    def _start_engine_thread(self, target):
        self.running = True
        self.thread = threading.Thread(target=target, daemon=True)
        self.thread.start()

    def disconnect_device(self):
        self.running = False
        if self.serial_inst and self.serial_inst.is_open:
            try:
                self.serial_inst.close()
            except Exception:
                pass
        self.serial_inst = None
        # Reset origin on disconnect to allow re-zeroing
        self.origin = {"lat": None, "lon": None}
        self.status_changed.emit("DISCONNECTED", False)

    def set_spatial_keys(self, x_key, y_key):
        self.spatial_keys["X"] = x_key
        self.spatial_keys["Y"] = y_key
        # Reset origin when keys change
        self.origin = {"lat": None, "lon": None}

    def send_cmd(self, cmd: str):
        if self.is_mock:
            logging.info(f"MOCK TX: {cmd}")
            return
        
        if self.serial_inst and self.serial_inst.is_open:
            try:
                # User configures exact command string in settings
                self.serial_inst.write(f"{cmd}\n".encode('utf-8'))
            except Exception as e:
                logging.error(f"TX ERROR: {e}")

    def _read_loop(self):
        char_buffer = ""
        while self.running:
            try:
                if self.serial_inst and self.serial_inst.is_open:
                    if self.serial_inst.in_waiting > 0:
                        # Read all available data
                        new_data = self.serial_inst.read(self.serial_inst.in_waiting).decode('utf-8', errors='ignore')
                        char_buffer += new_data
                        
                        # --- LoRa Fragment Recovery Engine ---
                        # We look for complete JSON blocks strictly defined by { and }
                        while "}" in char_buffer:
                            end_idx = char_buffer.find("}")
                            start_idx = char_buffer.rfind("{", 0, end_idx)
                            
                            if start_idx != -1:
                                segment = char_buffer[start_idx:end_idx+1]
                                parsed = TelemetryParser.parse(segment)
                                if parsed:
                                    self._process_data(parsed)
                                
                                char_buffer = char_buffer[end_idx+1:]
                            else:
                                # Orphaned } marker without {, drop it as noise
                                char_buffer = char_buffer[end_idx+1:]
                        
                        # Keep buffer size reasonable (safety)
                        if len(char_buffer) > 2048:
                            char_buffer = char_buffer[-512:]
                    else:
                        time.sleep(0.001) # 1ms poll rate for max responsiveness
                else:
                    time.sleep(0.01)
            except (serial.SerialException, OSError) as e:
                # Connection lost — attempt auto-reconnect
                logging.error(f"CONNECTION LOST: {e}")
                self._auto_reconnect()
                return  # Exit this read loop; reconnect starts a new one
            except Exception as e:
                logging.error(f"RX LOOP ERROR: {e}")
                time.sleep(0.01)

    def _auto_reconnect(self):
        """Attempt to reconnect after connection loss."""
        if not self._last_port or not self._last_baud:
            self.status_changed.emit("CONNECTION LOST - NO RECONNECT INFO", False)
            self.running = False
            return
        
        # Close existing serial if any
        if self.serial_inst:
            try:
                self.serial_inst.close()
            except Exception:
                pass
            self.serial_inst = None
        
        for attempt in range(1, self.MAX_RECONNECT_ATTEMPTS + 1):
            if not self.running:
                return  # User manually disconnected during reconnect
            
            self.status_changed.emit(
                f"RECONNECTING... ATTEMPT {attempt}/{self.MAX_RECONNECT_ATTEMPTS}", False
            )
            time.sleep(self.RECONNECT_DELAY)
            
            try:
                inst = serial.Serial(self._last_port, self._last_baud, timeout=1)
                self.serial_inst = inst
                self.status_changed.emit(f"RECONNECTED: {self._last_port}", True)
                # Start a new read loop in a new thread
                self.thread = threading.Thread(target=self._read_loop, daemon=True)
                self.thread.start()
                return
            except Exception as e:
                logging.error(f"RECONNECT ATTEMPT {attempt} FAILED: {e}")
        
        # All attempts failed
        self.running = False
        self.status_changed.emit("RECONNECT FAILED - DEVICE LOST", False)

    def _mock_loop(self):
        # Mock keys that user can map in settings
        mock_keys = ["sens_v_1", "sens_rpm_main", "sens_temp_core", "cur_spd_kmh", "gps_lat_loc", "gps_lon_loc", "soc_perc", "amb_temp"]
        
        # for sinusoidal trajectory
        t = 0
        while self.running:
            mock_data = {}
            for k in mock_keys:
                if "lat" in k:
                    mock_data[k] = 38.4237 + 0.0002 * np.sin(t * 0.05)
                elif "lon" in k:
                    mock_data[k] = 27.1428 + 0.0002 * np.cos(t * 0.05)
                elif "rpm" in k:
                    mock_data[k] = random.randint(8000, 12000)
                elif "spd" in k:
                    mock_data[k] = random.randint(180, 320)
                else:
                    mock_data[k] = round(random.uniform(10, 100), 2)
            
            self._process_data(mock_data)
            t += 1
            time.sleep(0.1)

    def _update_link_quality(self):
        """Calculate and emit link quality metrics."""
        self._packet_count += 1
        now = time.time()
        self._packet_timestamps.append(now)
        
        # Keep only last N timestamps
        if len(self._packet_timestamps) > self._hz_window:
            self._packet_timestamps = self._packet_timestamps[-self._hz_window:]
        
        # Calculate Hz
        if len(self._packet_timestamps) >= 2:
            dt = self._packet_timestamps[-1] - self._packet_timestamps[0]
            if dt > 0:
                hz = round((len(self._packet_timestamps) - 1) / dt, 1)
            else:
                hz = 0.0
        else:
            hz = 0.0
        
        self.link_quality_updated.emit(hz, self._packet_count)

    def _process_data(self, data: dict):
        # Update link quality
        self._update_link_quality()
        
        # Get currently mapped keys to perform fuzzy recovery
        mapped_metrics = self.settings_mgr.get_metrics()
        mapped_keys = [m['key'] for m in mapped_metrics if m.get('key')]
        
        processed = {}
        for k, v in data.items():
            # --- LoRa Fuzzy Recovery ---
            target_key = k
            if k not in mapped_keys and len(k) >= 3:
                # Look for a mapped key that matches this fragment
                for m_key in mapped_keys:
                    if m_key.startswith(k) or k.startswith(m_key):
                        target_key = m_key
                        break
            
            if target_key not in self.discovered_keys:
                self.discovered_keys.add(target_key)
                self.new_key_detected.emit(target_key)
            
            if isinstance(v, (int, float)):
                with self._lock:
                    if target_key not in self.buffers:
                        self.buffers[target_key] = []
                    self.buffers[target_key].append(v)
                    if len(self.buffers[target_key]) > self.max_buffer_size:
                        self.buffers[target_key].pop(0)
                    avg = round(np.mean(self.buffers[target_key]), 2)
                processed[target_key] = {"val": v, "avg": avg}
            else:
                processed[target_key] = {"val": v, "avg": None}
        
        # Log data if logger is active
        if self.data_logger and self.data_logger.is_active:
            self.data_logger.log_row(processed)
        
        self.data_received.emit(processed)
        
        # --- Packet Loss Detection ---
        if "pkt_id" in processed and isinstance(processed["pkt_id"]["val"], (int, float)):
            current_id = int(processed["pkt_id"]["val"])
            if self._last_pkt_id is not None:
                diff = current_id - self._last_pkt_id
                if diff > 1:
                    # Packet drop detected
                    dropped_count = diff - 1
                    self.packet_loss_detected.emit(self._last_pkt_id, current_id, dropped_count)
                    if self.data_logger and self.data_logger.is_active:
                        self.data_logger.log_dropped_packets(self._last_pkt_id, current_id)
            self._last_pkt_id = current_id
        
        # Trajectory Processing (Background Thread)
        x_key = self.spatial_keys.get("X")
        y_key = self.spatial_keys.get("Y")
        yaw_key = self.spatial_keys.get("YAW")
        
        if x_key in processed and y_key in processed:
            curr_lon = processed[x_key]["val"]
            curr_lat = processed[y_key]["val"]
            
            # Default to 0 degrees if no yaw mapped or value invalid
            yaw_val = 0.0
            if yaw_key in processed and isinstance(processed[yaw_key]["val"], (int, float)):
                yaw_val = float(processed[yaw_key]["val"])
            
            if isinstance(curr_lon, (int, float)) and isinstance(curr_lat, (int, float)):
                if self.origin["lat"] is None:
                    self.origin["lat"] = curr_lat
                    self.origin["lon"] = curr_lon
                
                # Metric Conversion (Local Tangent Plane Approximation)
                d_lat = curr_lat - self.origin["lat"]
                d_lon = curr_lon - self.origin["lon"]
                
                y_meters = d_lat * 111320.0
                x_meters = d_lon * 111320.0 * math.cos(math.radians(self.origin["lat"]))
                
                self.trajectory_received.emit(x_meters, y_meters, yaw_val)
