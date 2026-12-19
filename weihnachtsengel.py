import datetime as dt, hashlib, os, pathlib, time
import publish as p
target=dt.datetime(2026,12,20,18,0,tzinfo=p.zone)
media=pathlib.Path("media/weihnachtsengel-reel.mp4")
caption=("Ein kleiner Engel inmitten handgenähter Herzen ✨\n"
         "Unser Weihnachtsengel bringt Rot, Dunkelgrün und festliche Stoffmuster an deine Tür oder Wand. "
         "Jedes Stück entsteht mit viel Liebe zum Detail in unserem Atelier.\n\n"
         "Entdecke den Kranz auf Etsy über den Link im Profil.\n"
         "#Herzensfäden #Weihnachtsdeko #Herzkranz #Handarbeit #Weihnachtsengel")
assert hashlib.sha256(media.read_bytes()).hexdigest()=="ba965803579195e2482420e97c1f8ee0930cbbe6e57533182f67aea66a2f13c6"
assert os.environ["GITHUB_REPOSITORY"]==p.repo and os.environ["GITHUB_REF"]=="refs/heads/main"
me=p.ig("17841438750247333?fields=id,username")
assert me["id"]=="17841438750247333" and me["username"].lower()=="kartyx.de"
print("Account and media verified")
if os.environ["GITHUB_EVENT_NAME"]!="schedule": raise SystemExit(0)
key="weihnachtsengel-20261220-1800"
if p.marker("done-"+key): raise SystemExit(0)
if p.marker("claim-"+key): raise RuntimeError("Previous attempt requires review")
delay=target.timestamp()-time.time()
if delay>1800 or delay< -3600: raise RuntimeError("Outside publication window")
time.sleep(max(0,delay))
p.publish({"file":str(media).replace("\\","/"),"caption":caption},me["id"],key)
