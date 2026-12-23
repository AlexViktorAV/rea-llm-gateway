"""Install JDK 25, Ghidra and the JADX bridge for REA. Run: start.bat tools (or ./start.sh tools)."""
import hashlib, json, os, re, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = Path(os.environ.get("AI_GATEWAY_TOOLS") or Path.home() / "ai-gateway-tools")
STATE = ROOT / "gateway" / "tools.json"
GHIDRA_DIR = "ghidra_12.2_PUBLIC"
GHIDRA = ("https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip",
          "2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67")
JADX = ("https://github.com/1013503897/jadx-headless-mcp/releases/download/v0.8.0/jadx-headless-mcp-0.8.0-all.jar",
        "4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()

def download(url, path, want):
    if path.exists() and sha256(path) == want:
        return
    part = path.with_suffix(path.suffix + ".part")
    print(f"Downloading {path.name} ...")
    with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if sha256(part) != want:
        part.unlink()
        sys.exit(f"Checksum mismatch for {path.name}. Deleted it, nothing installed from it.")
    part.replace(path)

def jdk_version(home):
    javac = Path(home) / "bin" / ("javac.exe" if os.name == "nt" else "javac")
    if not javac.exists():
        return 0
    r = subprocess.run([str(javac), "-version"], capture_output=True, text=True)
    m = re.search(r"javac (\d+)", r.stdout + r.stderr)
    return int(m.group(1)) if m else 0

def find_jdk():
    homes = [os.environ.get("JAVA_HOME")]
    if os.name == "nt":
        base = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        homes += [*base.glob("Eclipse Adoptium/jdk-*"), *base.glob("Java/jdk-*")]
    elif sys.platform == "darwin":
        homes += Path("/Library/Java/JavaVirtualMachines").glob("*/Contents/Home")
    else:
        homes += Path("/usr/lib/jvm").glob("*")
    if javac := shutil.which("javac"):
        homes.append(Path(javac).resolve().parent.parent)
    return next((str(h) for h in homes if h and jdk_version(h) >= 25), None)

def install_jdk():
    if os.name == "nt":
        cmd = ["winget", "install", "-e", "--id", "EclipseAdoptium.Temurin.25.JDK",
               "--accept-package-agreements", "--accept-source-agreements"]
    elif sys.platform == "darwin":
        cmd = ["brew", "install", "--cask", "temurin@25"]
    else:
        cmd = ["sudo", "apt-get", "install", "-y", "openjdk-25-jdk"]
    if not shutil.which(cmd[0]) or (cmd[0] == "sudo" and not shutil.which("apt-get")):
        sys.exit("Install a 64-bit JDK 25 by hand, then run this again.")
    subprocess.call(cmd)

def unpack_ghidra(archive):
    target = DEST / GHIDRA_DIR
    if target.exists():
        return target
    print("Unpacking Ghidra ...")
    tmp = DEST / "unpack.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            out = z.extract(info, tmp)
            mode = info.external_attr >> 16
            if os.name != "nt" and mode & 0o111:  # zipfile drops the executable bit
                os.chmod(out, mode & 0o777)
    (tmp / GHIDRA_DIR).replace(target)
    shutil.rmtree(tmp, ignore_errors=True)
    return target

def main():
    if "--yes" not in sys.argv:
        print("Native analysis tools: JDK 25, Ghidra 12.2 (570 MB) and the JADX bridge. About 2 GB of disk.")
        if input("Install them? [y/N] ").strip().lower() != "y":
            if not STATE.exists():
                STATE.write_text("{}", encoding="utf-8")
            return print("Skipped. 'start.bat tools' or './start.sh tools' installs them later.")
    DEST.mkdir(parents=True, exist_ok=True)
    jdk = find_jdk()
    if not jdk:
        install_jdk()
        jdk = find_jdk()
    if not jdk:
        sys.exit("JDK 25 not found after install. Open a new window and run this again.")
    download(*[GHIDRA[0], DEST / "ghidra.zip", GHIDRA[1]])
    ghidra = unpack_ghidra(DEST / "ghidra.zip")
    jar = DEST / "jadx-headless-mcp-0.8.0-all.jar"
    download(JADX[0], jar, JADX[1])
    settings = {"GHIDRA_INSTALL_DIR": str(ghidra), "JAVA_HOME": jdk, "REA_JADX_MCP_JAR": str(jar)}
    STATE.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    rea = shutil.which("rea")
    if not rea:
        return print("Tools installed. REA itself is missing: npm install -g rea-agents@7.1.0, then run this again.")
    args = [a for k, v in settings.items() for a in ("--set", f"{k}={v}")]
    subprocess.call([rea, "config", *args])
    print("\nrea doctor (IDA, Hopper and other optional tools will show as not set up):")
    subprocess.call([rea, "doctor"], env={**os.environ, **settings})

if __name__ == "__main__":
    main()
