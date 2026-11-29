#!/usr/bin/env python3
"""Build and package the first DELE test kernel for Galaxy S25 (pa1q).

Put Android clang-r510928 and pahole 1.25 on PATH. Pass the original
S25 BakaSU g331a7ee811b9 release ZIP and an out-of-tree build directory.
"""

import argparse
import copy
import gzip
import hashlib
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
RELEASE = "6.6.98-android15-Kokuban-Herta-CZF1-BakaSU-g331a7ee811b9-4k"
TEMPLATE_SHA = "eee179cd2028326741c1b1125fb39db46c0beef6040e58c72e3b921df30f5b9d"
CERT_SHA = "485385b8cd7e6d309e50ddce1529cb6a7f990f18467a0742bc76b65644938c1a"
FILENAME = "DELE_Kernel_B01_S25_SM-S931B_BakaSU_6.6.98.zip"


def prepare_dependency():
    path = ROOT / "KernelSU"
    pin = (ROOT / "KERNELSU_VERSION.txt").read_text().strip()
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            checkout = Path(tmp) / "KernelSU"
            subprocess.run(["git", "init", "-q", checkout], check=True)
            git = ["git", "-C", checkout]
            subprocess.run(git + ["remote", "add", "origin",
                                  "https://github.com/YuzakiKokuban/BakaSU.git"], check=True)
            subprocess.run(git + ["fetch", "--quiet", "--depth=1", "origin", pin], check=True)
            subprocess.run(git + ["checkout", "--quiet", "--detach", "FETCH_HEAD"], check=True)
            checkout.rename(path)
    git = ["git", "-C", path]
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != pin:
        raise SystemExit(f"Expected the existing KernelSU checkout at {pin}")
    subprocess.run(git + ["diff", "--quiet", "HEAD", "--", "kernel"], check=True)


def build(out, ref_image, jobs):
    # Only this digest-pinned reference is accepted. Reuse its public trust
    # anchor so already-signed modules have the same verifier in this image.
    cert = ref_image[0x21ddb00:0x21ddb00 + 1357]
    if hashlib.sha256(cert).hexdigest() != CERT_SHA:
        raise SystemExit("Reference module certificate mismatch")
    cert_path = out / "dele-reference-public.pem"
    cert_path.write_text(ssl.DER_cert_to_PEM_cert(cert))

    pahole = os.environ.get("PAHOLE", "pahole")
    if "r510928)" not in subprocess.check_output(["clang", "--version"], text=True):
        raise SystemExit("Android clang-r510928 is required for this build")
    if subprocess.check_output([pahole, "--version"], text=True).strip() != "v1.25":
        raise SystemExit("This build uses pahole 1.25")
    make = ["make", "-C", ROOT, f"O={out}", "ARCH=arm64", "LLVM=1", "LLVM_IAS=1",
            f"PAHOLE={pahole}", f"CONFIG_MODULE_SIG_KEY={cert_path}", f"KERNELRELEASE={RELEASE}",
            "KBUILD_BUILD_USER=DELE", "KBUILD_BUILD_HOST=S25-B01", "KBUILD_BUILD_VERSION=1",
            "KBUILD_BUILD_TIMESTAMP=Sun Nov 29 12:00:00 UTC 2026"]
    subprocess.run(make + ["defconfig"], check=True)
    subprocess.run(make + [f"-j{jobs}", "Image"], check=True)
    image = (out / "arch/arm64/boot/Image").read_bytes()
    start = image.index(b"IKCFG_ST" + b"\x1f\x8b\x08") + 8
    config = gzip.decompress(image[start:image.index(b"IKCFG_ED", start)]).splitlines()
    if (image[56:60] != b"ARM\x64" or ((image[24] >> 1) & 3) != 1 or
            f"Linux version {RELEASE} (DELE@S25-B01)".encode() not in image or
            b"CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y" not in config or cert not in image):
        raise SystemExit("Built image does not match the B01 configuration")
    return image


def package(reference, out, image):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        target = Path(tmp) / FILENAME
        with ZipFile(target, "w") as dest:
            for info in reference.infolist():
                data = image if info.filename == "Image" else reference.read(info)
                if info.filename == "anykernel.sh":
                    data = data.replace(b"kernel.string=S25-Kokuban-Kernel",
                                        b"kernel.string=DELE Kernel B01 - Galaxy S25")
                    lines = [line for line in data.splitlines() if not line.startswith(b"device.name")]
                    lines.insert(lines.index(b"do.devicecheck=1") + 1, b"device.name1=pa1q")
                    data = b"\n".join(lines) + b"\n"
                entry = copy.copy(info)
                if info.filename in ("Image", "anykernel.sh"):
                    entry.date_time = (2026, 11, 29, 12, 0, 0)
                dest.writestr(entry, data)
        with ZipFile(target) as checked:
            if checked.testzip() is not None or checked.read("Image") != image:
                raise SystemExit("Packaged image verification failed")
        target.replace(out / FILENAME)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_zip", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("-j", "--jobs", type=int, default=len(os.sched_getaffinity(0)))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("jobs must be positive")
    out = args.out.resolve()
    if hashlib.sha256(args.reference_zip.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise SystemExit("Expected the Kokuban g331a7ee811b9 release ZIP from 2026-11-23")
    out.mkdir(parents=True, exist_ok=True)
    prepare_dependency()
    with ZipFile(args.reference_zip) as reference:
        image = build(out, reference.read("Image"), args.jobs)
        package(reference, out, image)
    print(out / FILENAME)


if __name__ == "__main__":
    main()
