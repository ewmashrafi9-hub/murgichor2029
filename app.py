# -*- coding: utf-8 -*-
import asyncio
import hashlib
import hmac
import json
import os
import random
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import aiohttp.web
import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 8080))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
SAVE_FILE = os.path.join(BASE_DIR, "generated_accounts.json")
os.makedirs(TEMPLATES_DIR, exist_ok=True)


class Config:
    API_SECRET_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
    AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

    APP_ID = 100067
    RELEASE_VER = "OB55"
    GAME_VERSION = "1.132.21"
    GA_SV = "1794926872"
    UNITY_VERSION = "2018.4.12f1"

    URL_GUEST_REGISTER = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
    URL_TOKEN_GRANT = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"

    REGION_LANG = {
        "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
        "ME": "ar", "TH": "th", "VN": "vi", "BR": "pt", "NA": "en",
    }


REGIONAL_IPS = {
    "BD": ["103.145.210.140", "103.191.178.178", "103.191.179.228", "103.205.180.12"],
    "IND": ["103.212.144.10", "49.36.128.45", "106.51.72.18", "117.211.89.20"],
    "ME": ["178.130.120.15", "82.167.12.33", "212.100.220.14"],
    "SG": ["103.252.112.5", "118.189.15.22", "165.225.112.44"],
    "ID": ["103.10.66.12", "180.252.88.19", "114.124.200.55"],
    "PK": ["110.37.224.15", "182.185.120.25"],
}

REGIONAL_AREAS = {
    "BD": [("Dhaka", "A"), ("Chittagong", "B"), ("Rajshahi", "C"), ("Sylhet", "E")],
    "IND": [("Mumbai", "A"), ("Delhi", "B"), ("Bangalore", "C"), ("Kolkata", "D")],
    "ME": [("Riyadh", "A"), ("Dubai", "B"), ("Jeddah", "C")],
    "SG": [("Singapore", "A")],
    "ID": [("Jakarta", "A"), ("Surabaya", "B")],
    "PK": [("Karachi", "A"), ("Lahore", "B")],
}

DEVICES = [
    ("Asus ASUS_AI2501_B", "Android OS 12 / API-31 (SP1A.210812.016.C2)", "Adreno (TM) 640", "OpenGL ES 3.2"),
    ("Redmi Note 12 Pro", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 618", "OpenGL ES 3.2"),
    ("Samsung SM-M135F", "Android OS 13 / API-33 (TP1A.220624.014)", "Mali-G68", "OpenGL ES 3.2"),
    ("Realme RMX3630", "Android OS 12 / API-31 (SP1A.210812.016)", "Adreno (TM) 610", "OpenGL ES 3.2"),
    ("OnePlus CPH2411", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 730", "OpenGL ES 3.2"),
]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(Redmi Note 12 Pro;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Samsung SM-M135F;Android 13;bn;BD;app 1.132.21 2019121229;)",
    "GarenaMSDK/4.0.44(Realme RMX3630;Android 12;bn;BD;app 1.132.21 2019121229;)",
]

FIELD_22 = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab"
    "91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb"
    "0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa8"
    "78bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e"
    "5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70"
    "a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf7"
    "1e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8af"
    "d66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303df"
    "b846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd"
    "5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d064"
    "40aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c"
    "79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)
KEYSTREAM = bytes([0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30])

_VERSION_CACHE: Dict[str, Tuple[str, str, str, str, str]] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {}
DEFAULT_VERCFG_SIGN = "1.ca0297f5195a4bdf"


def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    res = bytearray()
    while True:
        towrite = n & 0x7F
        n >>= 7
        if n:
            res.append(towrite | 0x80)
        else:
            res.append(towrite)
            break
    return bytes(res)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result, shift = 0, 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def decode_protobuf_dict(data: bytes) -> dict:
    result: Dict[str, Any] = {}
    offset = 0
    while offset < len(data):
        tag, offset = decode_varint(data, offset)
        if tag is None:
            break
        wt, fn = tag & 0x07, str(tag >> 3)
        if wt == 0:
            val, offset = decode_varint(data, offset)
            result[fn] = {"type": "int", "data": val}
        elif wt == 2:
            ln, offset = decode_varint(data, offset)
            if ln is None or offset + ln > len(data):
                break
            vb = data[offset:offset + ln]
            offset += ln
            try:
                result[fn] = {"type": "str", "data": vb.decode("utf-8")}
            except Exception:
                result[fn] = {"type": "bytes", "data": vb}
        else:
            break
    return result


def create_proto(fields: Dict[Any, Any]) -> bytes:
    buf = bytearray()
    for fn in sorted(int(k) for k in fields.keys()):
        value = fields[fn] if fn in fields else fields.get(str(fn))
        if value is None:
            continue
        if isinstance(value, bool):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(int(value)))
        elif isinstance(value, int):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = create_proto(value)
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(sub)))
            buf.extend(sub)
    return bytes(buf)


_FIELD_102_BYTES = create_proto({8: 3602980918476556118})


def generate_random_name(prefix: str = "EW") -> str:
    clean_pfx = (prefix or "EW").strip().rstrip("_")[:7]
    sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    digit_len = max(3, min(7, 12 - len(clean_pfx)))
    suffix = "".join(str(random.randint(0, 9)) for _ in range(digit_len)).translate(sup)
    return f"{clean_pfx}{suffix}"


def generate_password() -> str:
    return hashlib.sha256((str(uuid.uuid4()) + str(time.time())).encode()).hexdigest().upper()


def fetch_version_config(region: str = "BD", session: Optional[requests.Session] = None) -> Tuple[str, str, str, str, str]:
    reg = region.upper()
    if reg in _VERSION_CACHE:
        return _VERSION_CACHE[reg]
    app_version = "1.132.21"
    lang = Config.REGION_LANG.get(reg, "en")
    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    s = session or requests.Session()
    res = ("OB55", "1.132.21", "https://loginbp.ppmainecoonghj.com/", "https://ffmconnect.ppmainecoonghj.com", app_version)
    try:
        r = s.get(url, timeout=5, verify=False)
        if r.status_code == 200:
            j = r.json()
            server_url = j.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
            remote_version = j.get("remote_version") or "1.132.21"
            latest_release = j.get("latest_release_version") or "OB55"
            gops = [u.strip() for u in j.get("gop_url", "").split(";") if u.strip()]
            gop_1 = gops[0] if gops else "https://ffmconnect.ppmainecoonghj.com"
            if j.get("vercfg_sign"):
                _VERCFG_SIGN_CACHE[reg] = str(j["vercfg_sign"])
            res = (latest_release, remote_version, server_url, gop_1, app_version)
    except Exception:
        pass
    _VERSION_CACHE[reg] = res
    return res


_REAL_CLIENT_PROFILE = {
    8: "Android OS 10 / API-29 (QQ3A.200805.001/135998ea76)",
    9: "Handheld", 12: 1666, 13: 750, 14: "400",
    15: "ARM64 FP ASIMD AES | 2304 | 8", 16: 5602,
    17: "Adreno (TM) 618",
    18: "OpenGL ES 3.2 V@415.0 (GIT@29668c6, I386ada412e, 1599643163) (Date:09/09/20)",
    24: "Handheld", 25: "Xiaomi POCO X3",
    57: "7428b253defc164018c604a1ebbfebdf",
    60: 107339, 61: 98183, 62: 2477, 63: 673, 64: 98311, 65: 107339, 66: 98311, 67: 107339,
    74: "/data/app/com.dts.freefireth-cXks8_q21Wm61sLpm1Mwkw==/lib/arm64",
    77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/com.dts.freefireth-cXks8_q21Wm61sLpm1Mwkw==/base.apk",
    90: "Mymensingh", 91: "H",
    94: "KqsHTwUcsotzm7T5wpHoa7zprR/0nb96MPMDflVhet3xaqMVtM9nR8cyff0bn0DL/AqN+M57YFwW+60+kUocBgoAwICMqslgRX9NHghmHqoVcF9O",
    96: '{"cur_rate":[50,30,60,90,120],"support_etc2":false}',
    104: 25589, 105: 1,
    106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|a4332cb1c1a84e51dd77441e4856ed5a",
    107: DEFAULT_VERCFG_SIGN,
}


def build_login_and_data_payloads(access_token, open_id, platform, game_version, lang_code="en", region="BD", client_ip=None, device_id=None, device_profile=None):
    device_id = device_id or f"Google|{uuid.uuid4()}"
    plat_str = str(platform)
    plat_int = int(platform) if str(platform).isdigit() else 4
    now_str_val = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    reg_upper = region.upper()
    if not client_ip:
        client_ip = random.choice(REGIONAL_IPS.get(reg_upper, REGIONAL_IPS["BD"]))

    major_login = dict(_REAL_CLIENT_PROFILE)
    area_city, area_state = random.choice(REGIONAL_AREAS.get(reg_upper, REGIONAL_AREAS["BD"]))
    major_login[90] = area_city
    major_login[91] = area_state
    major_login[107] = _VERCFG_SIGN_CACHE.get(reg_upper, DEFAULT_VERCFG_SIGN)
    if isinstance(device_profile, dict):
        for k, fnum in (("system_software", 8), ("gpu_renderer", 17), ("gpu_version", 18), ("model", 25)):
            if device_profile.get(k):
                major_login[fnum] = str(device_profile[k])
    major_login.update({
        3: now_str_val, 4: "free fire", 5: 1 if plat_str in ("1", "4") else plat_int,
        7: str(game_version), 11: "WIFI", 19: device_id, 20: client_ip,
        21: lang_code, 22: str(open_id), 23: plat_str, 29: str(access_token),
        30: 1, 42: "WIFI", 73: 2, 76: 1, 78: 3, 79: 2, 81: "64", 83: "2019121229",
        85: 3, 86: "OpenGLES2", 87: 4095, 88: plat_int, 92: random.randint(5000, 9000),
        93: "android", 95: 111207, 97: 1, 98: 1, 99: plat_str, 100: plat_str, 102: _FIELD_102_BYTES,
    })

    get_login_data = dict(major_login)
    get_login_data[99] = "0"
    get_login_data[103] = 1

    enc_ml = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(create_proto(major_login), AES.block_size))
    enc_ld = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(create_proto(get_login_data), AES.block_size))
    return enc_ml, enc_ld


class GarenaClient:
    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()

    def register_account(self, password: str, retries: int = 3) -> Optional[int]:
        headers = {
            "Accept": "application/json", "Content-Type": "application/json",
            "User-Agent": random.choice(USER_AGENTS), "X-GA-SV": Config.GA_SV, "ReleaseVersion": Config.RELEASE_VER,
        }
        body = {"password": password, "app_id": Config.APP_ID, "client_type": 2, "source": 2}
        data_str = json.dumps(body, separators=(",", ":"))
        headers["Authorization"] = f"Signature {hmac.new(Config.API_SECRET_KEY.encode(), data_str.encode(), hashlib.sha256).hexdigest()}"
        for _ in range(retries):
            try:
                resp = self.session.post(Config.URL_GUEST_REGISTER, headers=headers, data=data_str, verify=False, timeout=7)
                if resp.status_code == 200:
                    rj = resp.json()
                    uid = rj.get("data", {}).get("uid") or rj.get("uid")
                    if uid:
                        return int(uid)
            except Exception:
                time.sleep(0.15)
        return None

    def grant_token(self, uid: int, password: str, retries: int = 3) -> Optional[Dict[str, Any]]:
        headers = {
            "Accept": "application/json", "Content-Type": "application/json",
            "User-Agent": random.choice(USER_AGENTS), "X-GA-SV": Config.GA_SV, "ReleaseVersion": Config.RELEASE_VER,
        }
        body = {
            "uid": uid, "password": password, "client_id": Config.APP_ID,
            "client_secret": Config.CLIENT_SECRET, "client_type": 2, "response_type": "token",
        }
        for _ in range(retries):
            try:
                resp = self.session.post(Config.URL_TOKEN_GRANT, headers=headers, json=body, verify=False, timeout=7)
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    if "open_id" in data and "access_token" in data:
                        return data
            except Exception:
                time.sleep(0.15)
        return None

    def major_register(self, release_v: str, access_token: str, open_id: str, name: str, game_version: str, login_url: str, lang: str = "en") -> bool:
        url = f"{login_url.rstrip('/')}/MajorRegister"
        field14 = bytes(ord(c) ^ KEYSTREAM[i % 32] for i, c in enumerate(open_id))
        proto = create_proto({
            1: name, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1,
            13: 1, 14: field14, 15: lang, 16: 2, 20: game_version, 21: 1, 22: FIELD_22,
        })
        payload = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(proto, AES.block_size))
        hdrs = {
            "Accept": "*/*", "Accept-Encoding": "deflate, gzip", "Authorization": "Bearer ",
            "Content-Type": "application/x-www-form-urlencoded", "ReleaseVersion": str(release_v),
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "X-Unity-Version": Config.UNITY_VERSION,
        }
        for _ in range(2):
            try:
                resp = self.session.post(url, headers=hdrs, data=payload, verify=False, timeout=8)
                if resp.status_code == 200:
                    return True
            except Exception:
                time.sleep(0.15)
        return False

    def major_login(self, payload: bytes, login_url: str, release_version: str, retries: int = 3) -> Optional[Dict[str, Any]]:
        url = f"{login_url.rstrip('/')}/MajorLogin"
        hdrs = {
            "Host": "loginbp.ppmainecoonghj.com", "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
            "Authorization": "Bearer ", "Content-Type": "application/x-www-form-urlencoded",
            "ReleaseVersion": release_version,
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "X-Unity-Version": Config.UNITY_VERSION,
        }
        for _ in range(retries):
            try:
                resp = self.session.post(url, headers=hdrs, data=payload, verify=False, timeout=8)
                if resp.status_code != 200 or len(resp.content) < 40:
                    continue
                best, best_score = None, -1
                for offset in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                    if offset >= len(resp.content):
                        continue
                    cand = decode_protobuf_dict(resp.content[offset:])
                    if not cand:
                        continue
                    keys = set(cand.keys())
                    has_jwt, has_url = ("8" in keys or 8 in keys), ("10" in keys or 10 in keys)
                    score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                    if score > best_score:
                        best, best_score = cand, score
                    if has_jwt and has_url:
                        break
                if best and ("8" in best or 8 in best):
                    return best
            except Exception:
                time.sleep(0.1)
        return None

    def choose_region(self, region: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        url = f"{login_url.rstrip('/')}/ChooseRegion"
        payload = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(create_proto({1: region.upper()}), AES.block_size))
        hdrs = {
            "Accept-Encoding": "gzip", "Authorization": f"Bearer {jwt_token}", "Connection": "Keep-Alive",
            "Content-Type": "application/x-www-form-urlencoded", "ReleaseVersion": release_version,
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "X-Unity-Version": Config.UNITY_VERSION,
        }
        try:
            return self.session.post(url, data=payload, headers=hdrs, verify=False, timeout=6).status_code == 200
        except Exception:
            return False

    def choose_newbie_choice(self, access_token: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        payload = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV).encrypt(pad(create_proto({1: 1, 2: 1, 3: 1}), AES.block_size))
        hdrs = {
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*", "Accept-Encoding": "deflate, gzip", "Authorization": f"Bearer {jwt_token or access_token}",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "ReleaseVersion": str(release_version),
            "Content-Type": "application/x-www-form-urlencoded", "X-Unity-Version": Config.UNITY_VERSION,
        }
        try:
            return self.session.post(f"{login_url.rstrip('/')}/ChooseNewbieChoice", headers=hdrs, data=payload, verify=False, timeout=6).status_code == 200
        except Exception:
            return False

    def get_login_data(self, payload: bytes, jwt_token: str, server_url: str, release_version: str) -> Optional[Dict[str, Any]]:
        hdrs = {
            "Accept": "*/*", "Accept-Encoding": "deflate, gzip", "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/x-www-form-urlencoded", "ReleaseVersion": str(release_version),
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "X-Unity-Version": Config.UNITY_VERSION,
        }
        try:
            resp = self.session.post(f"{server_url.rstrip('/')}/GetLoginData", headers=hdrs, data=payload, verify=False, timeout=10)
            if resp.status_code != 200 or len(resp.content) < 50:
                return None
            for off in [0, 64, 48, 32, 16, 8, 4]:
                if off < len(resp.content):
                    cand = decode_protobuf_dict(resp.content[off:])
                    if cand and ("6" in cand or 6 in cand or "7" in cand or 7 in cand):
                        return cand
        except Exception:
            pass
        return None


def create_one_account(region: str = "BD", prefix: str = "EW", active_mode: bool = True) -> Optional[Dict[str, Any]]:
    api = GarenaClient()

    def _gd(rj, k):
        if not rj:
            return None
        v = rj.get(str(k))
        if isinstance(v, dict) and "data" in v:
            return v["data"]
        return rj[k] if k in rj and not isinstance(rj[k], dict) else None

    release_v, game_version, login_url, _, _ = fetch_version_config(region, api.session)
    lang = Config.REGION_LANG.get(region.upper(), "en")

    for _ in range(3):
        try:
            password = generate_password()
            uid = api.register_account(password)
            if not uid:
                continue
            tok = api.grant_token(uid, password)
            if not tok:
                continue

            open_id, access_token, platform = tok["open_id"], tok["access_token"], tok.get("platform", 4)
            client_ip = random.choice(REGIONAL_IPS.get(region.upper(), REGIONAL_IPS["BD"]))
            device_id = f"Google|{uuid.uuid4()}"
            dt = random.choice(DEVICES)
            dev_prof = {"model": dt[0], "system_software": dt[1], "gpu_renderer": dt[2], "gpu_version": dt[3]}

            nick = generate_random_name(prefix)
            if not api.major_register(release_v, access_token, open_id, nick, game_version, login_url, lang):
                continue

            res_json, login_payload = None, b""
            for _ in range(3):
                mp, lp = build_login_and_data_payloads(access_token, open_id, platform, game_version, lang, region, client_ip, device_id, dev_prof)
                res_json = api.major_login(mp, login_url, release_v)
                if res_json and ("8" in res_json or 8 in res_json):
                    login_payload = lp
                    break
                time.sleep(0.05)
            if not res_json:
                continue

            jwt_token, server_url_raw, account_id = _gd(res_json, 8), _gd(res_json, 10), _gd(res_json, 1)
            if not jwt_token:
                continue

            if not server_url_raw:
                api.choose_region(region, jwt_token, login_url, release_v)
                time.sleep(0.05)
                for _ in range(3):
                    mp2, lp2 = build_login_and_data_payloads(access_token, open_id, platform, game_version, lang, region, client_ip, device_id, dev_prof)
                    rj2 = api.major_login(mp2, login_url, release_v)
                    if rj2 and ("10" in rj2 or 10 in rj2):
                        res_json, login_payload = rj2, lp2
                        break
                    time.sleep(0.05)
                jwt_token = _gd(res_json, 8) or jwt_token
                server_url_raw = _gd(res_json, 10)
                account_id = _gd(res_json, 1) or account_id
            if not server_url_raw:
                continue

            level, exp = 1, 0
            if active_mode:
                ld = api.get_login_data(login_payload, jwt_token, server_url_raw, release_v)
                if ld:
                    level = int((ld.get("6") or {}).get("data") or 2)
                    exp = int((ld.get("7") or {}).get("data") or 48)
                    nick = (ld.get("4") or {}).get("data") or nick
                    account_id = (ld.get("1") or {}).get("data") or account_id
                else:
                    level, exp = 2, 48
                api.choose_newbie_choice(access_token, jwt_token, login_url, release_v)

            return {
                "uid": str(uid),
                "password": password,
                "account_id": str(account_id or ""),
                "name": nick,
                "region": region.upper(),
                "level": level,
                "exp": exp,
                "status": "ACTIVE" if active_mode else "NON-ACTIVE",
                "jwt_token": jwt_token,
                "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception:
            time.sleep(0.1)
    return None


# ==================== WEB STATE & BACKGROUND GENERATOR ====================
_STATE_LOCK = threading.Lock()
_ACCOUNTS: List[Dict[str, Any]] = []
_JOB = {"running": False, "stop": False, "target": 0, "done": 0, "failed": 0, "region": "BD", "prefix": "EW", "msg": "Ready"}


def _load_saved():
    global _ACCOUNTS
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    _ACCOUNTS = d
        except Exception:
            pass


def _save_to_disk():
    try:
        tmp = SAVE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_ACCOUNTS, f, indent=2, ensure_ascii=False)
        os.replace(tmp, SAVE_FILE)
    except Exception:
        pass


def _run_batch(count: int, region: str, prefix: str, active_mode: bool):
    def _one(_):
        if _JOB["stop"]:
            return
        acc = create_one_account(region=region, prefix=prefix, active_mode=active_mode)
        with _STATE_LOCK:
            if acc:
                _ACCOUNTS.insert(0, acc)
                _JOB["done"] += 1
                _JOB["msg"] = f"Created {_JOB['done']}/{_JOB['target']} ({acc['name']})"
                _save_to_disk()
            else:
                _JOB["failed"] += 1

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(_one, range(count)))

    with _STATE_LOCK:
        _JOB["running"] = False
        _JOB["msg"] = "Stopped" if _JOB["stop"] else f"Completed: {_JOB['done']}/{_JOB['target']} accounts"


async def serve_index(request):
    with open(os.path.join(TEMPLATES_DIR, "index.html"), "r", encoding="utf-8") as f:
        return aiohttp.web.Response(text=f.read(), content_type="text/html")


async def api_status(request):
    with _STATE_LOCK:
        return aiohttp.web.json_response({"ok": True, "job": dict(_JOB), "total": len(_ACCOUNTS), "accounts": _ACCOUNTS})


async def api_generate(request):
    body = await request.json()
    count = max(1, int(body.get("count", 4)))
    region = str(body.get("region", "BD")).upper()
    prefix = str(body.get("prefix", "EW")).strip() or "EW"
    active_mode = bool(body.get("active_mode", True))

    with _STATE_LOCK:
        if _JOB["running"]:
            return aiohttp.web.json_response({"ok": False, "error": "Generation already running"})
        _JOB.update({
            "running": True, "stop": False, "target": count, "done": 0, "failed": 0,
            "region": region, "prefix": prefix, "msg": f"Generating {count} accounts ({region})...",
        })

    threading.Thread(target=_run_batch, args=(count, region, prefix, active_mode), daemon=True).start()
    return aiohttp.web.json_response({"ok": True})


async def api_stop(request):
    with _STATE_LOCK:
        _JOB["stop"] = True
        _JOB["msg"] = "Stopping..."
    return aiohttp.web.json_response({"ok": True})


async def api_clear(request):
    with _STATE_LOCK:
        _ACCOUNTS.clear()
        _save_to_disk()
    return aiohttp.web.json_response({"ok": True})


async def api_download(request):
    fmt = request.rel_url.query.get("fmt", "uidpass")
    with _STATE_LOCK:
        rows = list(_ACCOUNTS)

    if fmt == "json":
        return aiohttp.web.Response(
            text=json.dumps(rows, indent=2, ensure_ascii=False),
            headers={"Content-Disposition": 'attachment; filename="guest_accounts.json"'},
            content_type="application/json",
        )
    if fmt == "full":
        lines = [
            f"Name: {a.get('name')} | UID: {a.get('uid')} | Password: {a.get('password')} | "
            f"GameID: {a.get('account_id')} | Region: {a.get('region')} | Status: {a.get('status')} | Created: {a.get('date_created')}"
            for a in rows
        ]
        return aiohttp.web.Response(
            text="\r\n".join(lines),
            headers={"Content-Disposition": 'attachment; filename="guest_accounts_full.txt"'},
            content_type="text/plain",
        )

    lines = [f"{a.get('uid')}:{a.get('password')}" for a in rows]
    return aiohttp.web.Response(
        text="\r\n".join(lines),
        headers={"Content-Disposition": 'attachment; filename="guest_uid_pass.txt"'},
        content_type="text/plain",
    )


async def main():
    _load_saved()
    app = aiohttp.web.Application()
    app.router.add_get("/", serve_index)
    app.router.add_get("/api/status", api_status)
    app.router.add_post("/api/generate", api_generate)
    app.router.add_post("/api/stop", api_stop)
    app.router.add_post("/api/clear", api_clear)
    app.router.add_get("/api/download", api_download)

    runner = aiohttp.web.AppRunner(app)
    await runner.setup()
    await aiohttp.web.TCPSite(runner, WEB_HOST, WEB_PORT).start()
    print(f"Guest Generator running on http://localhost:{WEB_PORT}")
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())