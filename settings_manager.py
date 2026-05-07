import json
import os

class SettingsManager:
    FILE_PATH = "settings.json"
    
    DEFAULT_SETTINGS = {
        "metrics": [], 
        "map_mapping": {"X": "", "Y": "", "YAW": ""},
        "autonomous_mapping": "",
        "commands": {
            "START": "*START#",
            "STOP": "*STOP#"
        },
        "log_directory": os.path.join(os.path.expanduser("~"), "Documents", "DEOS_Telemetry", "Logs")
    }

    def __init__(self):
        self.settings = self.load()

    def reset_to_defaults(self):
        """Purge all temporary mappings for a clean mission start."""
        self.settings["metrics"] = []
        self.settings["map_mapping"] = {"X": "", "Y": "", "YAW": ""}
        self.settings["autonomous_mapping"] = ""
        self.settings["commands"] = self.DEFAULT_SETTINGS["commands"].copy()
        self.settings["log_directory"] = self.DEFAULT_SETTINGS["log_directory"]
        self.save()

    def load(self):
        if os.path.exists(self.FILE_PATH):
            try:
                with open(self.FILE_PATH, 'r') as f:
                    data = json.load(f)
                    # Migrate old mappings to new metrics if needed
                    if "mappings" in data:
                        new_metrics = []
                        for k, v in data["mappings"].items():
                            if v: new_metrics.append({"label": k, "key": v})
                        data["metrics"] = new_metrics
                        del data["mappings"]
                    # Migrate metrics missing new fields
                    for m in data.get("metrics", []):
                        if "unit" not in m:
                            m["unit"] = ""
                        if "min_threshold" not in m:
                            m["min_threshold"] = None
                        if "max_threshold" not in m:
                            m["max_threshold"] = None
                    return data
            except:
                return self.DEFAULT_SETTINGS.copy()
        return self.DEFAULT_SETTINGS.copy()

    def save(self):
        try:
            with open(self.FILE_PATH, 'w') as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def add_metric(self, label, key, unit="", min_threshold=None, max_threshold=None):
        self.settings["metrics"].append({
            "label": label, 
            "key": key,
            "unit": unit,
            "min_threshold": min_threshold,
            "max_threshold": max_threshold
        })
        self.save()

    def remove_metric(self, index):
        if 0 <= index < len(self.settings["metrics"]):
            self.settings["metrics"].pop(index)
            self.save()

    def update_map(self, axis, key):
        self.settings["map_mapping"][axis] = key
        self.save()

    def update_command(self, label, value):
        self.settings["commands"][label] = value
        self.save()

    def get_metrics(self):
        return self.settings.get("metrics", [])

    def get_map_mapping(self):
        return self.settings.get("map_mapping", {})

    def get_autonomous_mapping(self):
        return self.settings.get("autonomous_mapping", "")

    def update_autonomous_mapping(self, key):
        self.settings["autonomous_mapping"] = key
        self.save()

    def get_command(self, label):
        return self.settings.get("commands", {}).get(label, "")

    def get_log_directory(self):
        return self.settings.get("log_directory", "logs")

    def update_log_directory(self, path):
        self.settings["log_directory"] = path if path else "logs"
        self.save()
