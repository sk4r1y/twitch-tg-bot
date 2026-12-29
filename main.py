# loading everything what is needed
import os                                # os module to get .env
import requests                          # is needed for the APIs
from dotenv import load_dotenv           # loading the exact .env command
from datetime import datetime, timezone  # for calculating stream duration
import json                              # for creating json files

# loading the .env
load_dotenv()

# getting the token
token = os.getenv('tgtoken')

# checking if the token exists
if not token:
    raise ValueError("no token found")

# reading the user id
userid = os.getenv("userid")

# checking if the user id exists
if not userid:
    raise ValueError("no user id found")

# function to send a message
def send(text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": userid, "text": text, "parse_mode": "HTML"}
    requests.post(url, json=payload)

# function to send text with photo
def sendphoto(text, photourl):
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    payload = {"chat_id": userid, "photo": photourl, "caption": text, "parse_mode": "HTML"}
    response = requests.post(url, json=payload)
    return response.json()["result"]["message_id"]

# function for deleting messages
def deletemsg(message_id):
    url = f"https://api.telegram.org/bot{token}/deleteMessage"
    payload = {"chat_id": userid, "message_id": message_id}
    requests.post(url, json=payload)

# function for editing caption of existing photo message
def editcaption(message_id, text):
    url = f"https://api.telegram.org/bot{token}/editMessageCaption"
    payload = {"chat_id": userid, "message_id": message_id, "caption": text, "parse_mode": "HTML"}
    response = requests.post(url, json=payload)
    data = response.json()
    if not data.get("ok") and "message is not modified" not in data.get("description", ""):
        print("editcaption error:", data)

# reading the client id and secret
clientid = os.getenv("tclientid")
clientsecret = os.getenv("tclientsecret")

# checking if the client id and secret exist
if not clientid or not clientsecret:
    raise ValueError("no client id or secret found")

# variables for getting the authorization
regurl = "https://id.twitch.tv/oauth2/token"
regpayload = {
    "client_id": clientid,
    "client_secret": clientsecret,
    "grant_type": "client_credentials"
}

# getting the response
answer = requests.post(regurl, data=regpayload)

# writing the response in a variable
t_token = answer.json()["access_token"]
teime = answer.json()['expires_in']
print(f"The access token expires in: {teime // 86400}d {teime // 3600 - (teime // 86400 * 24)}h")

# variables for checking if stream is running
stream_url = "https://api.twitch.tv/helix/streams"
stream_payload = {"user_login": "t2x2"}

# variable for registration to ask
ask = {
    "Client-ID": clientid,
    "Authorization": f"Bearer {t_token}"
}

# getting the avatar url
userurl = "https://api.twitch.tv/helix/users"
user_response = requests.get(userurl, headers=ask, params={"login": "t2x2"})
avatar_url = user_response.json()["data"][0]["profile_image_url"]

lsi = None      # last stream id
lmi = None      # last message id

if os.path.exists("state.json"):
    with open("state.json", "r") as f:
        state = json.load(f)
    lsi = state.get("last_stream_id")
    lmi = state.get("last_message_id")
else:
    lsi = None
    lmi = None

# sending and getting the answer
stream_answer = requests.get(stream_url, headers=ask, params=stream_payload)

# making a variable for the results and writing if streamer is online
stdata = stream_answer.json()["data"]

print("stdata:", bool(stdata), "| lsi:", lsi, "| lmi:", lmi)

if stdata:
    streamid = stdata[0]["id"]
    print("streamid:", streamid)

    name = stdata[0]["title"]
    game = stdata[0]["game_name"]
    viewers = stdata[0]["viewer_count"]
    started_at = stdata[0]["started_at"]
    preview_url = stdata[0]["thumbnail_url"]
    preview_url = preview_url.replace("{width}", "1280").replace("{height}", "720")
    link = f"https://twitch.tv/{stdata[0]['user_login']}"

    start_time = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    duration = datetime.now(timezone.utc) - start_time
    totalseconds = int(duration.total_seconds())
    hours = totalseconds // 3600
    mins = (totalseconds % 3600) // 60

    onlinemessage = (
        f"""
<b>ТОХА СТРИМИТ!</b> \n
<b>{name}</b>\n
Тематика стрима: {game}
Трансляция длится уже {hours} часов {mins} минут \n
Аж {viewers} зрителей уже смотрят, а ты нет, <a href="{link}">присоединяйся!</a> 
        """
    )

    if streamid != lsi:
        if lmi is not None:
            deletemsg(lmi)
        lmi = sendphoto(onlinemessage, preview_url)
        lsi = streamid
    else:
        if lmi is not None:
            editcaption(lmi, onlinemessage)
else:
    if lsi is not None:
        if lmi is not None:
            deletemsg(lmi)

        offline_msg = "<b>Трансляция закончилась!</b>\nПридётся ждать следующей)"
        lmi = sendphoto(offline_msg, avatar_url)
        lsi = None

with open("state.json", "w") as f:
    json.dump({"last_stream_id": lsi, "last_message_id": lmi}, f)
