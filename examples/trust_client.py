"""Shared live trust client for ecosystem layers."""
import json, urllib.request
BASE = "https://passport.fixa.lt"
def trust(agent_id, min_score=0):
    with urllib.request.urlopen(f"{BASE}/v1/trust/{agent_id}?min_score={min_score}", timeout=15) as r:
        return json.loads(r.read().decode())
def allowed(agent_id, min_score):
    t = trust(agent_id, min_score)
    return bool(t.get("trusted")) and t.get("level") != "revoked"
