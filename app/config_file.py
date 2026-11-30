"""
Creates / reads the encrypted config file in the same format as Config Creator.
The key is read from the bundled configFileCreator.jar at run time and proven
against a known value, so it is not stored in our source.
Requires pycryptodome (pip: "pycryptodome"; Ubuntu/Debian apt: "python3-pycryptodome", which installs
the module under the name "Cryptodome"). Padding is done here, so no Util.Padding helper is needed.
"""
import base64
import os
import struct
import zipfile

try:
    from Cryptodome.Cipher import DES3          # Ubuntu / Debian package python3-pycryptodome
except ImportError:
    from Crypto.Cipher import DES3              # pip pycryptodome (Windows) or older PyCrypto

KEY_BRANCH = "branch"
KEY_SERVER_IP = "branch.server.ip"
KEY_LOCAL_IP = "local.server.ip"
KEY_COMMON_PATH = "common_path"

# Config Creator always writes the word 'branch' encrypted as this text.
KNOWN_BRANCH_CIPHERTEXT = "ba38QfM5cik="


def _utf8_constants(data):
    pos = 8
    count = struct.unpack(">H", data[pos:pos + 2])[0]
    pos += 2
    out, i = [], 1
    while i < count:
        tag = data[pos]
        pos += 1
        if tag == 1:
            n = struct.unpack(">H", data[pos:pos + 2])[0]
            pos += 2
            out.append(data[pos:pos + n].decode("utf-8", "ignore"))
            pos += n
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            pos += 4
        elif tag in (5, 6):
            pos += 8
            i += 1
        elif tag in (7, 8, 16, 19, 20):
            pos += 2
        elif tag == 15:
            pos += 3
        else:
            raise ValueError(f"Unknown constant tag {tag}")
        i += 1
    return out


def _pad(data):                                  # PKCS5 padding, block size 8
    n = 8 - len(data) % 8
    return data + bytes([n]) * n


def _unpad(data):
    n = data[-1] if data else 0
    if n < 1 or n > 8 or data[-n:] != bytes([n]) * n:
        raise ValueError("bad padding")
    return data[:-n]


def _cipher(key_text):
    return DES3.new(key_text.encode("utf-8")[:24], DES3.MODE_ECB)


def _enc(text, key_text):
    return base64.b64encode(_cipher(key_text).encrypt(_pad(text.encode("utf-8")))).decode("ascii")


def _dec(b64, key_text):
    return _unpad(_cipher(key_text).decrypt(base64.b64decode(b64))).decode("utf-8")


def find_key(jar_path):
    with zipfile.ZipFile(jar_path) as z:
        for name in z.namelist():
            if not name.endswith(".class"):
                continue
            for cand in _utf8_constants(z.read(name)):
                if len(cand) >= 24 and cand.isascii():
                    try:
                        if _dec(KNOWN_BRANCH_CIPHERTEXT, cand) == KEY_BRANCH:
                            return cand
                    except Exception:
                        continue
    raise RuntimeError("Could not verify the Config Creator key from configFileCreator.jar.")


def common_path(drive, bank_code, branch_code):
    return f"{drive}{bank_code}\\{branch_code}"           # e.g. D:\MAHESH\MBR02


def write_config(out_dir, bank_code, branch_code, server_ip, local_server_ip, drive, jar_path):
    """Writes <out_dir>/config_<branch>.dat. Returns (path, key)."""
    key = find_key(jar_path)
    pairs = [(KEY_BRANCH, branch_code), (KEY_SERVER_IP, server_ip), (KEY_LOCAL_IP, local_server_ip),
             (KEY_COMMON_PATH, common_path(drive, bank_code, branch_code))]
    lines = [f"{_enc(k, key)};;{_enc(v, key)}" for k, v in pairs]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"config_{branch_code}.dat")
    with open(path, "w", newline="") as f:                # same layout as Config Creator
        f.write("\r\n" + "\r\n".join(lines))
    return path, key


def read_config(path, key):
    values = {}
    with open(path, "r", errors="ignore") as f:
        for line in f.read().splitlines():
            if ";;" in line:
                k, v = line.split(";;")
                values[_dec(k, key)] = _dec(v, key)
    return values
