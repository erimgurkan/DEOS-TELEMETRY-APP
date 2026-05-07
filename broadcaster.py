import threading
import time
import requests
import logging
import socket

class FirebaseBroadcaster:
    """Handles pushing telemetry data to Firebase Realtime Database via REST API."""
    def __init__(self, firebase_url):
        self.url = firebase_url.rstrip('/') + "/live_telemetry.json"
        self.active = False
        self._thread = None
        self._latest_data = {}
        self._lock = threading.Lock()
        
    def is_connected(self):
        """Check if internet is available by pinging google."""
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except OSError:
            return False

    def start(self):
        if not self.is_connected():
            return False
            
        self.active = True
        self._thread = threading.Thread(target=self._broadcast_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self.active = False
        # Clear live data on exit
        try:
            requests.delete(self.url, timeout=2)
        except:
            pass
        if self._thread:
            self._thread.join(timeout=1)

    def update_data(self, data):
        """Receive latest data dictionary from the main app."""
        with self._lock:
            self._latest_data = data

    def _broadcast_loop(self):
        while self.active:
            with self._lock:
                if not self._latest_data:
                    payload = None
                else:
                    # Flatten the data for easier web display
                    payload = {k: v['val'] for k, v in self._latest_data.items()}
                    payload["timestamp"] = time.time()
            
            if payload:
                try:
                    # Use PUT to overwrite the current live state
                    requests.put(self.url, json=payload, timeout=2)
                except Exception as e:
                    logging.error(f"Broadcast Error: {e}")
            
            time.sleep(0.05) # Ultra-high frequency (20Hz) for near-instant web sync
