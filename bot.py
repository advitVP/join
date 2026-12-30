import os
import json
import requests

PLACE_ID = "81184490179594"
CHANNEL_ID = "1587720803041026169"
SEEN_FILE = "seen_servers.json"
ROBLOX_API = f"https://games.roblox.com/v1/games/{PLACE_ID}/servers/Public?sortOrder=2&excludeFullGames=true&limit=100"

def main():
    token = os.environ["DISCORD_BOT_TOKEN"]
    headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}

    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            seen = set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        seen = set()

    response = requests.get(ROBLOX_API, timeout=20)
    response.raise_for_status()
    servers = response.json().get("data", [])

    current_ids = {s["id"] for s in servers}
    new_servers = [s for s in servers if s["id"] not in seen]

    # Only post a few at a time so the channel does not get flooded.
    for server in new_servers[:5]:
        join_url = (
            f"https://www.roblox.com/games/start?placeId={PLACE_ID}"
            f"&gameInstanceId={server['id']}"
        )
        message = (
            f"🎮 **Height RNG public server**\n"
            f"👥 Players: **{server.get('playing', '?')}/{server.get('maxPlayers', '?')}**\n"
            f"[Click to join server]({join_url})"
        )
        result = requests.post(
            f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages",
            headers=headers,
            json={"content": message},
            timeout=20,
        )
        result.raise_for_status()

    # Remember every server returned this run to avoid reposting old ones.
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen.union(current_ids)), f)

    print(f"Found {len(servers)} servers; posted {min(len(new_servers), 5)} new ones.")

if __name__ == "__main__":
    main()
