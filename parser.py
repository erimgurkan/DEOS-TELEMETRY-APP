import json
import logging

class TelemetryParser:
    @staticmethod
    def parse(data_str: str) -> dict:
        """
        Extracts and parses JSON from a string, even if surrounded by noise.
        Perfect for LoRa and noisy serial environments.
        """
        data_str = data_str.strip()
        if not data_str:
            return {}

        # --- FUZZY JSON EXTRACTION ---
        # Find the first '{' and last '}'
        start = data_str.find('{')
        end = data_str.rfind('}')
        
        if start != -1 and end != -1 and end > start:
            json_candidate = data_str[start:end+1]
            try:
                data = json.loads(json_candidate)
                if isinstance(data, dict):
                    clean_data = {}
                    for k, v in data.items():
                        if TelemetryParser._is_valid_key(k):
                            clean_data[k] = v
                    return clean_data
            except:
                pass # Not valid JSON

        # 2. Key-Value Pairs (Fallback)
        parsed_data = {}
        try:
            delimiters = [',', ';', '|']
            pairs = []
            for d in delimiters:
                if d in data_str:
                    pairs = data_str.split(d)
                    break
            else:
                if ':' in data_str or '=' in data_str:
                    pairs = [data_str]
                else:
                    return {}

            for pair in pairs:
                if ':' in pair:
                    k, v = pair.split(':', 1)
                elif '=' in pair:
                    k, v = pair.split('=', 1)
                else:
                    continue
                
                k = k.strip()
                v = v.strip()
                
                if TelemetryParser._is_valid_key(k):
                    try:
                        v = float(v) if '.' in v else int(v)
                    except ValueError:
                        pass
                    parsed_data[k] = v
            return parsed_data
        except Exception:
            return {}

    @staticmethod
    def _is_valid_key(key):
        """Checks if a key is a valid telemetry variable name (alphanumeric + underscores)."""
        # Key should be a reasonable length for a variable name
        if len(key) > 32 or len(key) < 1:
            return False
        return all(c.isalnum() or c == '_' for c in key)
