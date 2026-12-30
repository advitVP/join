import json
import os
import urllib.request
import urllib.error
import base64

PLACE_ID = "81184490179594"
REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CHANNEL_ID = os.environ["DISCORD_CHANNEL_ID"]
STATE_PATH = "bot/seen-servers.json"

def request(url, headers=None, data=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read()

def github_get_state():
    url = f"https://api.github.com/repos/{REPO}/contents/{STATE_PATH}"
    try:
        raw = json.loads(request(url, {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}))
        return json.loads(base64.b64decode(raw["content"]).decode()), raw["sha"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"seen": []}, None
        raise

def github_save_state(state, sha):
    url = f"https://api.github.com/repos/{REPO}/contents/{STATE_PATH}"
    body = {"message": "Update seen Height RNG servers", "content": base64.b64encode(json.dumps(state, indent=2).encode()).decode()}
    if sha:
        body["sha"] = sha
    request(url, {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "Content-Type": "application/json"}, json.dumps(body).encode(), "PUT")

def discord_send(message):
    url = f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages"
    payload = json.dumps({"content": message, "allowed_mentions": {"parse": []}}).encode()
    request(url, {"Authorization": f"Bot {BOT_TOKEN}", "Content-Type": "application/json"}, payload, "POST")

def main():
    api = f"https://games.roblox.com/v1/games/{PLACE_ID}/servers/Public?sortOrder=2&excludeFullGames=true&limit=100"
    result = json.loads(request(api, {"User-Agent": "HeightRNGServerNotifier/1.0"}))
    servers = result.get("data", [])
    state, state_sha = github_get_state()
    seen = set(state.get("seen", []))
    fresh = [s for s in servers if s.get("id") and s["id"] not in seen]
    if fresh:
        # Keep Discord posts readable and avoid flooding the channel.
        fresh = fresh[:8]
        lines = ["**New Height RNG public servers**"]
        for s in fresh:
            join = f"https://www.roblox.com/games/{PLACE_ID}?gameInstanceId={s['id']}"
            alfie_style = f"https://www.roblox.com/games/start?placeId={PLACE_ID}&gameInstanceId={s['id']}"
            lines.append(f"👥 **{s.get('playing', '?')}/{s.get('maxPlayers', '?')} players** — [Join server]({alfie_style})")
        discord_send("\\n".join(lines))
        seen.update(s["id"] for s in fresh)
        # Bound state size so the repository file stays small.
        state = {"seen": list(seen)[-5000:]}
        github_save_state(state, state_sha)
    print(f"Checked {len(servers)} servers; {len(fresh)} new server(s) posted.")

if __name__ == "__main__":
    main()
