import base64,hashlib,http.cookiejar,json,os,plistlib,time,urllib.request,urllib.error,zipfile
from pathlib import Path
url=os.environ.get("SMOKE_URL","http://127.0.0.1:8089")
cookie=http.cookiejar.CookieJar()
client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie))
def call(path,data=None,headers=None,method=None):
    return client.open(urllib.request.Request(url+path,data=data,headers=headers or {},method=method),timeout=20)
def jsoncall(path):
    with call(path) as r:return json.load(r)
for i in range(100):
    try:
        with call("/apps") as r: assert r.status==200
        break
    except Exception:
        if i==99:raise
        time.sleep(3)
apps=jsoncall("/api/apps")
assert apps==[], "New instance not empty"
try: call("/api/admin/apps")
except urllib.error.HTTPError as e: assert e.code==401
else: raise AssertionError("Anonymous admin accepted")
csrf=jsoncall("/api/auth/csrf")
from urllib.parse import urlencode
env=dict(line.split("=",1) for line in Path(".env").read_text().splitlines() if "=" in line)
with call("/api/auth/login",urlencode({"username":"admin","password":env["ADMIN_PASSWORD"]}).encode(),{"Content-Type":"application/x-www-form-urlencoded",csrf["headerName"]:csrf["token"]}) as r: assert r.status==200
assert jsoncall("/api/auth/me")["username"]=="admin"
assert jsoncall("/api/admin/apps")==[]
# Synthetic IPA, no actual app, provisioning key or device data.
p=Path("qa");p.mkdir(exist_ok=True); ipa=p/"synthetic.ipa"
png=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAYAAADED76LAAAAFklEQVR4nGMUz7jynwEPYMInOXwUAABmlwJi2p7HpgAAAABJRU5ErkJggg==")
with zipfile.ZipFile(ipa,"w") as z:
    z.writestr("Payload/Demo.app/Info.plist",plistlib.dumps(dict(CFBundleDisplayName="Synthetic QA",CFBundleIdentifier="com.example.pkgqa",CFBundleShortVersionString="1.0",CFBundleVersion="1",MinimumOSVersion="15.0",CFBundleIconFile="Icon.png")))
    z.writestr("Payload/Demo.app/Icon.png",png)
    z.writestr("Payload/Demo.app/embedded.mobileprovision",plistlib.dumps(dict(ProvisionsAllDevices=True,TeamIdentifier=["DEMO"])))
csrf=jsoncall("/api/auth/csrf")
boundary="PkgManagerSyntheticFixture"
body=("--"+boundary+'\r\nContent-Disposition: form-data; name="file"; filename="synthetic.ipa"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+ipa.read_bytes()+("\r\n--"+boundary+"--\r\n").encode()
for i in range(20):
    try:
        with call("/api/packages?releaseType=test",body,{"Content-Type":"multipart/form-data; boundary="+boundary,csrf["headerName"]:csrf["token"]}) as r: result=json.load(r)
        break
    except urllib.error.HTTPError as e:
        if e.code<500 or i==19:raise
        time.sleep(3)
pid=result["id"]
with call("/p/"+pid) as r: assert r.read()==ipa.read_bytes()
with call("/p/"+pid,headers={"Range":"bytes=0-9"}) as r: assert r.status==206 and r.read()==ipa.read_bytes()[:10]
state=jsoncall("/api/packages/"+pid)
assert state["bundleID"]=="com.example.pkgqa"
with call("/api/packages/"+pid+"/icon") as r: assert r.status==200 and r.headers["Content-Type"].startswith("image/png") and r.read(8)==b"\x89PNG\r\n\x1a\n"
Path("qa/package-id").write_text(pid)
print("Fresh installation: anonymous authorization, admin login, synthetic IPA upload, object download, range and icon verified.")
