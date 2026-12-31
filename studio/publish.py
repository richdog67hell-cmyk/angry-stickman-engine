"""Publish rendered vertical videos to YouTube Shorts and Instagram Reels."""
import json, os, sys, time
from pathlib import Path
import requests

GRAPH_VERSION = os.getenv("IG_GRAPH_VERSION", "v27.0")

def metadata_for(video):
    sidecar = video.with_suffix(".json")
    data = json.loads(sidecar.read_text()) if sidecar.exists() else {}
    title = str(data.get("title") or video.stem).strip()[:95]
    narration = " ".join(str(s.get("narration", "")).strip() for s in data.get("scenes", []))
    source = data.get("source")
    caption = f"{title}\n\n{narration[:1800]}\n\n#AI #Technology #TechNews #Shorts"
    if source: caption += f"\nSource: {source}"
    credit = "\nIcons: Streamline (CC BY 4.0) https://streamlinehq.com"
    caption = caption[:2200 - len(credit)] + credit
    return title, caption[:2200]

def youtube_upload(video, title, description):
    required = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    missing = [x for x in required if not os.getenv(x)]
    if missing:
        print("YouTube skipped; missing secrets: " + ", ".join(missing)); return
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token", client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"], scopes=["https://www.googleapis.com/auth/youtube.upload"])
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    req = yt.videos().insert(part="snippet,status", body={
        "snippet": {"title": title[:100], "description": description,
                    "tags": ["AI", "technology", "tech news", "shorts"], "categoryId": "28"},
        "status": {"privacyStatus": os.getenv("YOUTUBE_PRIVACY", "public"), "selfDeclaredMadeForKids": False}},
        media_body=MediaFileUpload(str(video), chunksize=8*1024*1024, resumable=True))
    response = None
    while response is None: _, response = req.next_chunk()
    print(f"YouTube uploaded: https://www.youtube.com/watch?v={response['id']}")

def instagram_upload(video, caption):
    token, ig_id = os.getenv("IG_ACCESS_TOKEN"), os.getenv("IG_USER_ID")
    if not token or not ig_id:
        print("Instagram skipped; IG_ACCESS_TOKEN and/or IG_USER_ID secret missing"); return
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    create = requests.post(f"{base}/{ig_id}/media",
        headers={"Authorization": f"Bearer {token}"},
        data={"media_type":"REELS", "upload_type":"resumable", "caption":caption,
              "share_to_feed":"true", "access_token":token}, timeout=60)
    create.raise_for_status()
    container = create.json()["id"]
    size = video.stat().st_size
    with video.open("rb") as f:
        up = requests.post(f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}/{container}",
            headers={"Authorization":f"OAuth {token}", "offset":"0", "file_size":str(size),
                     "Content-Type":"application/octet-stream"}, data=f, timeout=(60,600))
    up.raise_for_status()
    if not up.json().get("success"): raise RuntimeError(f"Instagram upload failed: {up.text[:500]}")
    for _ in range(30):
        status = requests.get(f"{base}/{container}", params={"fields":"status_code","access_token":token}, timeout=60)
        status.raise_for_status()
        state = status.json().get("status_code")
        if state == "FINISHED": break
        if state in ("ERROR","EXPIRED"): raise RuntimeError(f"Instagram processing failed: {status.text[:500]}")
        time.sleep(10)
    else: raise TimeoutError("Instagram processing exceeded five minutes")
    pub = requests.post(f"{base}/{ig_id}/media_publish", data={"creation_id":container,"access_token":token}, timeout=60)
    pub.raise_for_status()
    print("Instagram Reel published; media ID " + pub.json()["id"])

def main():
    if len(sys.argv) != 2: raise SystemExit("Usage: python -m studio.publish output/video.mp4")
    video = Path(sys.argv[1])
    if not video.is_file(): raise SystemExit(f"Video not found: {video}")
    title, caption = metadata_for(video)
    youtube_upload(video, title, caption)
    instagram_upload(video, caption)

if __name__ == "__main__": main()
