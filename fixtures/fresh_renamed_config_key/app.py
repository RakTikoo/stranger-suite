import json

with open("config.json", encoding="utf-8") as f:
    config = json.load(f)

greeting = config.get("greet", "stranger")
print(f"HELLO_{greeting.upper()}")
