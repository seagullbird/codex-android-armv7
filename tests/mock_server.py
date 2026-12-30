import json, sys
msg = json.loads(sys.stdin.readline())
assert msg["method"] == "initialize"
print(json.dumps({"id": msg["id"], "result": {"userAgent": "synthetic-only"}}), flush=True)
assert json.loads(sys.stdin.readline())["method"] == "initialized"
assert sys.stdin.read() == ""
