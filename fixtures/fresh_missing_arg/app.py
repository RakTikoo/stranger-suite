import sys

if len(sys.argv) != 2:
    print("Usage: python3 app.py <name>", file=sys.stderr)
    sys.exit(2)

print(f"HELLO_{sys.argv[1].upper()}")
