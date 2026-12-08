"""Read-aloud audio for chart cells and diagram boxes (iTalmud's Listen mode).

The renderer puts what each cell or box says on it as data-say (outline-renderer.js, sayText/sayJoin);
AnyDafWeb/demo-video/capture/say_collect.mjs gathers those strings per daf from the built site. This script
speaks each string with the YCT read-aloud voices (same ElevenLabs model, format and voices as the YCT Torah
site), saves it to outline/say_audio/<voice>/<sha1>.mp3 and uploads it to R2 as italmud-say/v1/<voice>/<sha1>.mp3,
where sha1 is the hex SHA-1 of the data-say string exactly as shown (the page computes the same hash).
The text sent to the voice is cleaned for speech first (R. -> Rabbi, b. -> ben, ! -> ., brackets); the hash is
always of the displayed string, so cleanup changes need a new version folder (V) to take effect.

    python say_audio.py SAY.json [--keys k1,k2] [--voices eve,adam] [--dry-run]
Writes outline/say_audio/dafim.json ({key: [voices]}), which build_prototype.py reads to mark dafim with audio.
Costs ElevenLabs credits: the dry run prints the character count. Ledger: outline/say_audio/ledger.jsonl.
"""
import argparse, hashlib, json, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

DP = Path(__file__).parent
OUT = DP / "outline" / "say_audio"
ENV = DP.parent.parent / "AnyYCTorah" / "scripts" / "content_index" / ".env"
MODEL, FORMAT = "eleven_v4_turbo", "mp3_44100_64"            # as YCT_TL_Read_Aloud on the YCT site
VOICES = {"eve": "UQHKaPIsnu6XebhUDDKk", "adam": "TLHd3XWAGqpJNKv8pGt3"}
V = "v3"
PREFIX = f"italmud-say/{V}/"
RAV = {"Ashi", "Papa", "Pappa", "Huna", "Hisda", "Chisda", "Nachman", "Nahman", "Sheshet", "Kahana", "Hamnuna",
       "Safra", "Zevid", "Zebid", "Amram", "Ada", "Dimi", "Idi", "Yeimar", "Ravina", "Mesharsheya"}

for line in open(ENV, encoding="utf-8"):
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.strip().split("=", 1)
        os.environ.setdefault(k, v.strip().strip('"').strip("'"))


def sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


# Transliterated terms the voice mispronounces, sent to it as pointed Hebrew instead (the hash stays that of the
# displayed string, so adding a term re-voices only the strings that contain it). Longest phrases first.
HEBREW = {"modeh be'miktzat": "מוֹדֶה בְּמִקְצָת", "mah ha'tzad": "מַה הַצַּד", "gilgul shevuah": "גִּלְגּוּל שְׁבוּעָה",
          "modeh": "מוֹדֶה", "kenas": "קְנָס", "korban": "קֹרְבָּן", "asham": "אָשָׁם", "kafran": "כַּפְרָן",
          "hazamah": "הַזָּמָה"}
NUM = {str(i + 1): w for i, w in enumerate("One Two Three Four Five Six Seven Eight Nine".split())}
_HEB = re.compile(r"\b(" + "|".join(sorted(map(re.escape, HEBREW), key=len, reverse=True)) + r")\b", re.I)


def spoken(text):
    """The displayed string as the voice should get it (ported from class-read-aloud.php's English rules)."""
    text = re.sub(r"[׳‘’′]", "'", text)
    if _HEB.search(text):    # in Hebrew mode the voice reads a leading "1." as "Rishon": say the numeral in English
        text = re.sub(r"(^|\n)(\d+)\.\s+", lambda m: m.group(1) + NUM.get(m.group(2), m.group(2)) + ": ", text)
    text = _HEB.sub(lambda m: HEBREW[m.group(1).lower()], text)
    t = re.sub(r"[״“”″„]", '"', text)
    t = re.sub(r"[׳‘’′]", "'", t)
    t = re.sub(r"\bs\.\s?v\.,?", "dibbur ha'matchil", t)
    t = re.sub(r"!*\?[!?]*|\?+!+", "?", t)
    t = re.sub(r"!+", ".", t)
    t = t.replace("[", "(").replace("]", ")")
    t = re.sub(r"\bR(?:\.|')\s*(?=([A-Z][a-z]+))", lambda m: ("Rav" if m.group(1) in RAV else "Rabbi") + " ", t)
    t = re.sub(r"(?<=[A-Za-z]) b\.\s+(?=[A-Z])", " ben ", t)
    t = re.sub(r"\s+vs?\.\s+", " versus ", t)
    return t.strip()


def speak(voice, text):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICES[voice]}?output_format={FORMAT}",
        data=json.dumps({"text": text, "model_id": MODEL}).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json", "Accept": "audio/mpeg"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read(), r.headers.get("character-cost")
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504) and "quota" not in msg:
                time.sleep(min(60, 3 * 2 ** attempt)); continue
            raise RuntimeError(f"ElevenLabs {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(min(60, 3 * 2 ** attempt))
    raise RuntimeError("gave up after retries")


def r2():
    import boto3
    return boto3.client("s3", endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
                        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
                        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"], region_name="auto")


def stored(s3, voice):
    have, token = set(), None
    while True:
        kw = {"Bucket": os.environ["R2_BUCKET"], "Prefix": f"{PREFIX}{voice}/"}
        if token: kw["ContinuationToken"] = token
        r = s3.list_objects_v2(**kw)
        have |= {o["Key"].rsplit("/", 1)[1][:-4] for o in r.get("Contents", [])}
        if not r.get("IsTruncated"): return have
        token = r["NextContinuationToken"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("say"); ap.add_argument("--keys", default=""); ap.add_argument("--voices", default="eve,adam")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = json.load(open(a.say))
    keys = [k for k in (a.keys.split(",") if a.keys else data) if isinstance(data.get(k), list)]
    texts = sorted({t for k in keys for t in data[k] if t.strip()})
    voices = a.voices.split(",")
    s3 = r2()
    todo = []
    for v in voices:
        (OUT / v).mkdir(parents=True, exist_ok=True)
        have = stored(s3, v)    # local files not yet in this version's R2 folder are uploaded, not re-made
        todo += [(v, t) for t in texts if sha(t) not in have]
    chars = sum(len(spoken(t)) for v, t in todo if not (OUT / v / f"{sha(t)}.mp3").exists())
    print(f"{len(keys)} dafim, {len(texts)} strings, voices {voices}: {len(todo)} to make, {chars:,} characters")
    if a.dry_run:
        return
    lock, done, cost = __import__("threading").Lock(), 0, 0

    def one(v, t):
        h = sha(t); path = OUT / v / f"{h}.mp3"
        if not path.exists():
            audio, c = speak(v, spoken(t))
            path.write_bytes(audio)
            with lock, open(OUT / "ledger.jsonl", "a") as f:
                f.write(json.dumps({"voice": v, "sha": h, "chars": len(spoken(t)), "cost": c, "t": time.time()}) + "\n")
        else:
            c = None
        s3.put_object(Bucket=os.environ["R2_BUCKET"], Key=f"{PREFIX}{v}/{h}.mp3", Body=path.read_bytes(),
                      ContentType="audio/mpeg", CacheControl="public, max-age=31536000, immutable")
        return int(c or 0)

    with ThreadPoolExecutor(4) as ex:
        for f in as_completed([ex.submit(one, v, t) for v, t in todo]):
            cost += f.result(); done += 1
            if done % 25 == 0: print(f"  {done}/{len(todo)}, {cost:,} credits", flush=True)
    print(f"made {done}, {cost:,} credits")
    idx = OUT / "dafim.json"
    cur = json.loads(idx.read_text()) if idx.exists() else {}
    for k in keys:
        cur[k] = sorted(set(cur.get(k, [])) | set(voices))
    idx.write_text(json.dumps(cur, indent=1))


if __name__ == "__main__":
    main()
