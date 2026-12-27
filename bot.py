import json
import os
import re
import sys
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path

APP_ID = "3393110"
STATE_PATH = Path("data/seen_announcements.json")
STEAM_URL = (
    "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
    f"?appid={APP_ID}&count=50&maxlength=0"
)
KEYWORDS = ("coupon", "promo code", "redeem code")
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()


def fetch_json(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "AION2PromoBot/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def clean_steam_text(value):
    text = unescape(value or "")
    text = re.sub(r"<[^>]*>", " ", text)
    text = re.sub(r"\[[/?][a-zA-Z0-9=_\"' -]*\]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_codes(contents):
    text = clean_steam_text(contents)
    # Matches examples such as "Coupon Code: AION2WITHYOU".
    matches = re.findall(
        r"\bCoupon\s*Code\s*[:：]?\s*([A-Z0-9][A-Z0-9_-]{3,})\b",
        text,
        flags=re.IGNORECASE,
    )
    # Keep order and remove duplicates.
    return list(dict.fromkeys(code.upper() for code in matches))


def is_promo_announcement(item):
    title = (item.get("title") or "").lower()
    return any(keyword in title for keyword in KEYWORDS)


def send_to_discord(title, codes):
    if not DISCORD_WEBHOOK:
        raise RuntimeError("Missing DISCORD_WEBHOOK_URL environment variable.")

    code_lines = "\n".join(f"🎁 Coupon Code: `{code}`" for code in codes)
    message = (
        "🎉🎉 **NEW AION 2 PROMO CODE!**\n\n"
        f"Announcement: {title}\n\n"
        f"{code_lines}"
    )
    payload = json.dumps({"content": message}).encode("utf-8")
    request = urllib.request.Request(
        DISCORD_WEBHOOK,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status not in (200, 204):
                raise RuntimeError(f"Discord returned HTTP {response.status}.")
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Discord webhook failed: HTTP {exc.code}: {details}") from exc


def load_state():
    if not STATE_PATH.exists():
        return {"initialized": False, "seen": []}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        return {
            "initialized": bool(data.get("initialized", False)),
            "seen": list(data.get("seen", [])),
        }
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {"initialized": False, "seen": []}


def save_state(seen):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
        json.dumps(
            {"initialized": True, "seen": sorted(set(seen))},
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def main():
    response = fetch_json(STEAM_URL)
    items = response.get("appnews", {}).get("newsitems", [])
    state = load_state()
    seen = set(str(value) for value in state["seen"])

    # First run: establish a baseline without reposting old announcements.
    if not state["initialized"]:
        baseline_ids = [str(item.get("gid", "")) for item in items if item.get("gid")]
        save_state(baseline_ids)
        print(f"Initialized baseline with {len(baseline_ids)} announcements. No messages sent.")
        return

    new_seen = set(seen)
    sent_count = 0

    # Steam returns newest first. Process unseen announcements oldest-to-newest.
    unseen = [
        item for item in items
        if item.get("gid") and str(item["gid"]) not in seen
    ]
    unseen.reverse()

    for item in unseen:
        gid = str(item["gid"])
        new_seen.add(gid)

        if not is_promo_announcement(item):
            continue

        codes = extract_codes(item.get("contents", ""))
        if not codes:
            print(f"Skipped promo-like announcement without an extractable code: {item.get('title', '')}")
            continue

        send_to_discord(item.get("title", "AION 2 announcement"), codes)
        sent_count += 1
        print(f"Posted {item.get('title', '')}: {', '.join(codes)}")

    # Retain previously seen IDs as well as all IDs from this API response.
    # This prevents the same announcement being posted on later hourly checks.
    save_state(new_seen)
    print(f"Finished. New announcements checked: {len(unseen)}; Discord posts: {sent_count}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
