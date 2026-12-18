"""Build a C++ motion guide on Linux (Debian, Ubuntu, Arch, CachyOS, ...) with the portable CPU renderer."""
import argparse
from functools import partial
import hashlib
import os
import platform
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

import guide

FLAGS = ["-std=c++17", "-O3", "-pthread", "-I", guide.engine]


def os_release():
    values = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"')
    except OSError:
        pass
    return values


def distro():
    # os-release gives a friendly name on Debian, Ubuntu, Arch, CachyOS, Fedora and Fedora-likes.
    return os_release().get("PRETTY_NAME") or platform.system()


def install_hint():
    release = os_release()
    family = {release.get("ID", ""), *release.get("ID_LIKE", "").split()}
    if family & {"debian", "ubuntu"}:
        return "sudo apt install build-essential python3 ffmpeg"
    if family & {"fedora", "rhel"}:
        return "sudo dnf install gcc-c++ python3 ffmpeg"
    if family & {"suse", "opensuse"}:
        return "sudo zypper install gcc-c++ python3 ffmpeg"
    if "arch" in family:
        return "sudo pacman -S --needed base-devel clang ffmpeg python"
    return "Install a C++17 compiler, Python 3.9+ and FFmpeg with libx264 and ffprobe."


def compiler():
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Use this launcher on Linux. On Mac, use python3 mac_guide.py. "
                           "On Windows, use python guide.py starter.")
    if sys.version_info < (3, 9):
        raise RuntimeError("Use Python 3.9 or newer.")
    for name in (os.environ.get("CXX"), "clang++", "g++"):
        if not name:
            continue
        path = shutil.which(name)
        if not path:
            continue
        command = [path]
        version = sp.check_output([*command, "--version"], text=True).strip()
        return command, version
    raise RuntimeError("Install a C++17 compiler. " + install_hint())


def check_sources():
    for part in ("cpu.cpp", "api.hpp", "film.hpp", "scene.hpp"):
        if not (guide.engine / part).is_file():
            raise RuntimeError("Missing engine/" + part + ". Extract the full ZIP.")


def check():
    cxx, version = compiler()
    check_sources()
    print(distro(), platform.release(), platform.machine())
    print("Python", platform.python_version())
    print(version.splitlines()[0])
    # Verify both the engine and the sample film compile with the current headers.
    sp.run([*cxx, *FLAGS, "-fsyntax-only", guide.engine / "cpu.cpp"], check=True)
    sp.run([*cxx, *FLAGS, "-fsyntax-only", guide.films / "starter" / "film.cpp"], check=True)
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            raise RuntimeError("Cannot find " + program + ". " + install_hint())
        print(sp.check_output([program, "-version"], text=True).splitlines()[0])
    encoders = sp.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    if not any(" libx264 " in line for line in encoders.splitlines()):
        raise RuntimeError("Install an FFmpeg build with the libx264 encoder. " + install_hint())
    print("Tools ready for CPU. Render the starter to verify the pipeline.")


def build(name, backend="cpu"):
    folder = guide.namecheck(name)
    source = folder / "film.cpp"
    if not source.is_file():
        raise ValueError("Unknown film. Try python3 linux_guide.py --list")
    if backend != "cpu":
        raise ValueError("Linux uses the portable CPU renderer.")
    cxx, version = compiler()
    check_sources()
    engine_src = guide.engine / "cpu.cpp"
    inputs = [engine_src, guide.engine / "api.hpp", Path(__file__).resolve()]
    engine_hash = guide.key(inputs)
    tool_id = version + platform.machine() + platform.release() + engine_hash
    cache = guide.cache / "linux" / hashlib.sha256(tool_id.encode()).hexdigest()[:16]
    cache.mkdir(parents=True, exist_ok=True)
    sources = [p for p in folder.rglob("*") if p.is_file()
               and p.suffix.lower() in (".cpp", ".h", ".hpp", ".inc", ".inl", ".hxx")]
    film_hash = guide.key([*sources, guide.engine / "scene.hpp", guide.engine / "film.hpp"])
    obj = cache / "cpu.o"
    target = cache / (name + "-" + film_hash[:16])
    record = dict(renderer="cpu", engine_source=engine_hash, film_source=film_hash,
                  engine_rebuilt=False, film_rebuilt=False,
                  architecture=platform.machine(), compiler=version.splitlines()[0])
    for kind, output, args in [("engine", obj, ["-c", engine_src]),
                               ("film", target, [source, obj])]:
        if (output.is_file() and output.stat().st_size and
                (kind == "engine" or not record["engine_rebuilt"])):
            print("Reusing", kind, flush=True)
            continue
        print("Building", kind, flush=True)
        start = time.perf_counter()
        # Never reuse a partially written executable after an interrupted build.
        with tempfile.TemporaryDirectory(dir=cache) as temp:
            tmp = Path(temp) / output.name
            sp.run([*cxx, *FLAGS, *args, "-o", tmp], check=True)
            tmp.replace(output)
        record[kind + "_seconds"] = round(time.perf_counter() - start, 4)
        record[kind + "_rebuilt"] = True

    lines = sp.check_output([target], cwd=cache, text=True).splitlines()
    fps = int(lines.pop(0))
    first, shots = 0, []
    for index, line in enumerate(lines, 1):
        size, title = line.split("\t", 1)
        shots.append(dict(shot=index, name=title, first=first, frames=int(size),
                          seconds=round(first / fps, 5)))
        first += int(size)
    return target, dict(film=name, fps=fps, film_frames=first, shots=shots,
                        renderer_sha256=guide.digest(obj), film_exe_sha256=guide.digest(target),
                        **record)


def nvenc():
    if not (Path("/dev/nvidiactl").exists() and shutil.which("ffmpeg")):
        return False
    encoders = sp.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    return any(" h264_nvenc " in line for line in encoders.splitlines())


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--renderer", choices=("auto", "cpu"), default="auto")
    parser.add_argument("--check", action="store_true")
    options, rest = parser.parse_known_args()
    if options.check and rest:
        parser.error("Use --check by itself or with --renderer")
    if "--nv" in rest and not nvenc():
        raise ValueError("--nv needs an NVIDIA GPU and FFmpeg with h264_nvenc. "
                         "Omit --nv on this machine; FFmpeg encodes on the CPU with libx264.")
    sys.argv[1:] = rest
    guide.__doc__ = (__doc__ + " Use --check to verify the tools. "
                     "Linux renders on the multi-threaded CPU engine and encodes with libx264.")
    if options.check:
        return check()
    # Keep the shared CLI, scene selection, timing, encoder and validation in
    # guide.py. Only the compiler, cache folder and renderer change on Linux.
    guide.build = partial(build, backend="cpu")
    guide.main()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, sp.CalledProcessError) as error:
        sys.exit(str(error))
