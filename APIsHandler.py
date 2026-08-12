import requests
import time

import os
from dotenv import load_dotenv

ASCENDING = "Asc"
DESCENDING = "Desc"

ROBLOX_URL = "https://www.roblox.com"
GET_PUBLIC_PLAYERS_API = "https://games.roblox.com/v1/games/{game_id}/servers/0?sortOrder=2&excludeFullGames=false&limit=100&cursor={cursor_id}"
GET_FRIENDS_API = "https://friends.roblox.com/v1/users/{user_id}/friends"
GET_PROFILE_URL = "https://www.roblox.com/users/{user_id}/profile"
POST_HEADSHOT_API = "https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={user_ids}&size=150x150&format=Png&isCircular=true"
POST_PROFILE_BATCH_API = "https://users.roblox.com/v1/users"

load_dotenv()
cookie_secret = os.getenv("ROBLOX_COOKIE")

HEADERS = {
    # please don't steal my cookie
    "cookie": cookie_secret,

    #tricking roblox it was accessed from web i think idk lol
    "Referer": "https://www.roblox.com/",
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9",
    "priority": "u=1, i",
    "sec-ch-ua": "\"Chromium\";v=\"148\", \"Google Chrome\";v=\"148\", \"Not/A)Brand\";v=\"99\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
}

USERS_BY_ID_TEMPLATE = {
  "userIds": None,
  "excludeBannedUsers": False
}

def get_profile_from_user_id(UserId):
    result = requests.get(url=GET_PROFILE_URL.format(UserId=UserId))
    if len(result.text) < 70000:
        print("Failed")
        return "User Not Found", "No TempHeadshot"
    
    Username = result.text.split("<title>")[1].split(" - Roblox")[0]
    TempHeadshot = result.text.split("30DAY-Avatar")[1].split("-")[1]

    return Username, TempHeadshot

def post_batch_profiles(user_ids : list[int]):
    new_data = USERS_BY_ID_TEMPLATE.copy()
    new_data["userIds"] = user_ids

    result = requests.post(url=POST_PROFILE_BATCH_API, json=new_data)

    return result.json()

def get_wrapper(Url, Headers=None):
    attempt = 1

    while True:
        result = requests.get(url=Url, headers=Headers)

        if result.status_code == 200:
            # Success
            return result

        if attempt >= 5:
            print("All attempt failed: ", result.json()["message"])
            return None
        
        duration = result.headers["x-ratelimit-reset"].split(", ")[0]
        print("Failed attempt to GET. Waiting for reset")
        print("Next Ratelimit reset: ", duration)
        time.sleep(int(duration)+3)
        attempt += 1

def GetGameServerCursors(GameId, CursorId=None):
    if CursorId == None:
        data = GetWrapper(GET_PUBLIC_PLAYERS_API.format(GameId=GameId, CursorId=""), Headers=Headers)
        NextCursor = data.get("nextPageCursor")

        if NextCursor == None:
            return []

        return [] + GetGameServerCursors(GameId=GameId, CursorId=NextCursor)
    else:
        data = GetWrapper(GET_PUBLIC_PLAYERS_API.format(GameId=GameId, CursorId=CursorId), Headers=Headers)

        NextCursor = data.get("nextPageCursor")
        PreviousCursor = data.get("previousPageCursor")

        if NextCursor is None and PreviousCursor is None:
            print(data)

        print("Found Cursor: ", PreviousCursor)

        if NextCursor == None:
            return [PreviousCursor]
        
        time.sleep(0.5)

        return [PreviousCursor] + GetGameServerCursors(GameId=GameId, CursorId=NextCursor)

def ScanGameServers(GameId):
    Tokens = set()

    for CursorId in Cursors:
        data = GetWrapper(GET_PUBLIC_PLAYERS_API.format(GameId=GameId, CursorId=CursorId), Headers=Headers)
        Servers = data["data"]

        for ServerInfo in Servers:
            print("Found Token: ", set(ServerInfo["playerTokens"]))

            Tokens = Tokens.union(set(ServerInfo["playerTokens"]))

        time.sleep(0.5)

    print(Tokens)

def get_user_details(user_ids):
    if not user_ids:
        return {}

    user_data = {}
    chunks = [user_ids[i:i + 100] for i in range(0, len(user_ids), 100)]
    for chunk in chunks:
        payload = {"userIds": chunk, "excludeBannedUsers": False}

        res = requests.post(POST_PROFILE_BATCH_API, json=payload)

        if res.status_code == 200:
            for user in res.json().get('data', []):
                user_data[user['id']] = {
                    'name': user.get('name', ''),
                    'displayName': user.get('displayName', '')
                }
    return user_data

def get_avatar_headshots(user_ids):
    if not user_ids:
        return {}
    
    avatar_urls = {}
    chunks = [user_ids[i:i + 100] for i in range(0, len(user_ids), 100)]

    for chunk in chunks:
        joined_user_ids = ",".join(map(str, chunk))
        res = requests.get(POST_HEADSHOT_API.format(user_ids=joined_user_ids))
        if res.status_code == 200:
            for item in res.json().get('data', []):
                avatar_urls[item['targetId']] = item.get('imageUrl', '')
    return avatar_urls

def get_friend_ids(user_id):
    result = get_wrapper(GET_FRIENDS_API.format(UserId=user_id, Headers=HEADERS))
    data = result.json()

    if data == None:
        print("Failed to fetch data for ", user_id)
        return set()

    page_items = data.get("data")
    ids = set()

    if not (page_items is None):
        ids = ids.union([id["id"] for id in page_items if id["id"] != -1 ])

    return list(ids)
