import os
import threading
from datetime import datetime

class DataLogger:
    """CSV-based telemetry data logger for standard analysis in Excel/MATLAB."""
    
    LOG_DIR = "logs"
    SEPARATOR = ","
    
    def __init__(self):
        self.file = None
        self.headers_written = False
        self.known_keys = []
        self.is_active = False
        self.filepath = ""
        self.lock = threading.Lock()
    
    def start(self, log_dir=None):
        """Start a new logging session. Creates a timestamped CSV file."""
        with self.lock:
            if self.is_active:
                return
            
            save_dir = log_dir if log_dir else self.LOG_DIR
            os.makedirs(save_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            self.filepath = os.path.join(save_dir, f"MISSION_{timestamp}.csv")
            
            self.file = open(self.filepath, 'w', encoding='utf-8')
            self.headers_written = False
            self.known_keys = []
            self.is_active = True
    
    def log_row(self, data: dict):
        """Log a single data row to CSV. Header is written on first call."""
        with self.lock:
            if not self.is_active or not self.file:
                return
            
            # Extract values
            flat = {}
            for k, v in data.items():
                if isinstance(v, dict):
                    flat[k] = v.get("val", "")
                else:
                    flat[k] = v
            
            # Write header
            current_keys = sorted(flat.keys())
            if not self.headers_written or current_keys != self.known_keys:
                if current_keys != self.known_keys:
                    self.known_keys = current_keys
                    header = self.SEPARATOR.join(["Timestamp"] + self.known_keys)
                    self.file.write(header + "\n")
                    self.headers_written = True
            
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            values = [str(flat.get(k, "")) for k in self.known_keys]
            line = self.SEPARATOR.join([timestamp] + values)
            self.file.write(line + "\n")
            self.file.flush() 
            
    def log_dropped_packets(self, start_id: int, end_id: int):
        """Inject explicit missing packet markers into the CSV."""
        with self.lock:
            if not self.is_active or not self.file or not self.headers_written:
                return
                
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            count = (end_id - start_id) - 1
            if count <= 0: return
            
            # Create a row where all columns are '---' except the first column which indicates the loss
            for missing_id in range(start_id + 1, end_id):
                values = ["---"] * len(self.known_keys)
                if "pkt_id" in self.known_keys:
                    idx = self.known_keys.index("pkt_id")
                    values[idx] = f"LOST_{missing_id}"
                
                line = self.SEPARATOR.join([timestamp] + values)
                self.file.write(line + "\n")
            self.file.flush()
    
    def stop(self):
        with self.lock:
            self.is_active = False
            if self.file:
                try:
                    self.file.close()
                except Exception:
                    pass
                self.file = None
    
    def get_filepath(self):
        return self.filepath if self.is_active else ""
