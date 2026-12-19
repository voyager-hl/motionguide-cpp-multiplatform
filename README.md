[![C++ Motion Guide by Chase AI. An orange plane banks over the Alps as the preview moves between the shaded and wireframe renders.](docs/assets/alpine.webp)](films/alpine/film.cpp)

<p align="center">
  <strong><a href="https://github.com/voyager-hl/motionguide-cpp-multiplatform/archive/refs/heads/main.zip">Download ZIP</a></strong> &nbsp;·&nbsp;
  <a href="https://www.youtube.com/watch?v=ezoixH2YtUQ">Tutorial</a> &nbsp;·&nbsp;
  <a href="WHITEOUT.md">Prompts</a>
</p>

**C++ Motion Guide** lets you test camera moves and cuts before spending AI video credits. Write a scene with a coding assistant and render a silent **1080p MP4** on [Mac](#mac-quick-start), [Windows](#windows-quick-start) or [Linux](#linux-quick-start).

Give the video model your MP4 for timing and stills for the look. [Watch WHITEOUT · 25s](https://www.youtube.com/watch?v=ezoixH2YtUQ&t=821s).

## Quick start with AI

Open an empty folder or the unzipped project in **Codex** or **Claude Code**. Paste the prompt for your computer into chat. You'll get a five-second MP4 of the flight in the banner.

**Mac**

```text
On my Mac, download https://github.com/cth9191/cpp-motion-guide if needed. Run python3 mac_guide.py --check, then python3 mac_guide.py alpine. Ask before installing tools. Open the MP4 and tell me whether it rendered on Metal or CPU.
```

**Windows**

```text
On Windows, download https://github.com/cth9191/cpp-motion-guide if needed. Run python doctor.py, then python guide.py alpine. Ask before installing tools. Open the MP4 and tell me which GPU rendered it.
```

**Linux · Debian, Ubuntu, Arch and CachyOS**

```text
On Linux, download https://github.com/voyager-hl/motionguide-cpp-multiplatform if needed. Run python3 linux_guide.py --check, then python3 linux_guide.py alpine. Ask before installing tools. Open the MP4 and tell me which renderer and export time the JSON beside it reports.
```

Already have a shot list? [Skip to the prompt for your own film](#direct-your-own-film).

<a name="run-your-first-scene"></a>

## Run the demo from a terminal

[Download the ZIP](https://github.com/voyager-hl/motionguide-cpp-multiplatform/archive/refs/heads/main.zip), extract it and open the folder containing `guide.py` (or the launcher for your platform). Both examples run locally with **no API key, subscription or credits**.

<a name="mac-conversion-prompt"></a>

### Mac quick start

**Apple Silicon and Intel** · [Install tools](docs/SETUP.md#mac)

In Terminal, type `cd` followed by a space, drag the extracted folder in and press Return. Run both lines.

```sh
python3 mac_guide.py --check
python3 mac_guide.py alpine
```

Metal runs by default. Look for `Metal /` and your GPU name in Terminal. If Metal is unavailable, the launcher explains why and retries on the CPU. No conversion prompt is needed.

<a name="play-your-first-four-seconds-on-windows"></a>

### Windows quick start

**Windows x64** · [Install tools](docs/SETUP.md#windows)

Right-click inside the extracted folder, choose **Open in Terminal** and run both lines.

```powershell
python doctor.py
python guide.py alpine
```

Windows draws the frames on a Direct3D 11 GPU. For the original four-second ball test, you can also double-click **Run Starter.cmd**.

<a name="linux-quick-start"></a>

### Linux quick start

**Debian, Ubuntu, Arch Linux, CachyOS and other distributions** · [Install tools](docs/SETUP.md#linux)

Open a terminal in the extracted folder and run both lines.

```sh
python3 linux_guide.py --check
python3 linux_guide.py alpine
```

Linux builds the portable C++ renderer on the CPU and pipes raw frames to FFmpeg. No GPU SDK is needed. On Debian or Ubuntu, install the tools with `sudo apt install build-essential python3 ffmpeg`; on Arch or CachyOS use `sudo pacman -S --needed base-devel clang ffmpeg python`. Look for `CPU (C++ software renderer, 4 workers)` in Terminal. The launcher prefers `clang++`, falls back to `g++`, and honours `CXX`.

### Play the result

Open **`renders/alpine/alpine-guide.mp4`**. The plane banks above the mountains for five seconds. Add `--pass wire` to the render command to see the geometry. The banner combines those two exports with a title and a moving divider.

| Scene | What to try |
| --- | --- |
| [`alpine`](films/alpine/film.cpp) · 5 seconds | Follow the plane in one continuous shot. In a [copy](docs/DIRECTING.md#change-one-lens), change `lens` in `fly()` from `38` to `32` to show more of the valley. |
| [`starter`](films/starter/film.cpp) · 4 seconds | Replace `alpine` with `starter` in the command. Watch the ball cut from a wide shot to a close tracking shot at two seconds. |

<a name="how-linux-support-works"></a>

## How Linux / Debian support works

This fork — [`voyager-hl/motionguide-cpp-multiplatform`](https://github.com/voyager-hl/motionguide-cpp-multiplatform) — adds a portable Linux CPU path to the original C++ Motion Guide. No GPU SDK, Vulkan driver or CUDA toolkit is required.

**Render pipeline on Debian**

```text
film.cpp + shot → linux_guide.py → g++ -std=c++17 -O3 -pthread
                → engine/cpu.cpp (software renderer, 4 workers)
                → raw RGB24 pipe → FFmpeg libx264 → MP4 1920×1080 24 fps
```

| Layer | Before (`59217c6`) | Added for Debian/Linux |
| --- | --- | --- |
| `engine/api.hpp` | `GUIDE_LINK` used MSVC-only `__declspec` | `c38d6a4`: `_WIN32` guard + `__attribute__((visibility("default")))` for GCC/Clang |
| Renderer | Windows Direct3D / macOS Metal | `engine/cpu.cpp`: portable C++17 multithreaded software renderer (4 workers), no GPU required |
| Launcher | `guide.py` (Windows) and `mac_guide.py` (macOS) | `linux_guide.py`: compiles engine + film, caches builds, reuses the shared CLI from `guide.py` |
| Encoder | Platform-specific encoder path | Pipes raw RGB24 frames to system FFmpeg → `libx264`, 24 fps, `bt709` |
| Distro adaptation | Arch/CachyOS hints and docs (`pacman`) | `ccfb0fc`: distro-aware `install_hint()` with `apt` for Debian/Ubuntu, Debian docs, regenerated `SHA256SUMS.txt` |
| Tested toolchain | — | `g++ 14.2.0` · Python `3.13.5` · FFmpeg `7.1.6-0+deb13u1` (`libx264` + `ffprobe`) |

**Verified live on Debian 13 (trixie) x86_64**

- [x] `python3 doctor.py` → exit 0, 5 OK checks (compiler, FFmpeg `libx264`, `ffprobe`)
- [x] `python3 linux_guide.py --check` → exit 0
- [x] `python3 tests/starter.py --long` → `PASS Linux x86_64`, including the synthetic 600-frame export
- [x] Alpine render: 120 frames, 1920×1080, H.264, `bt709` → renderer `cpu`, `CPU (C++ software renderer, 4 workers)`, ~2.66 s, 0 credits
- [x] Optional `--nv` works via `h264_nvenc` on an RTX 4060 Ti; the CPU default needs no GPU

**Performance:** 120 frames at 1920×1080 / 24 fps render in ~2.66 seconds on CPU with 0 credits and 0 GPU-broker VRAM.

**Attribution:** Linux and CachyOS support came from Igor Muntoreanu's commit `2d3e9a3`, cherry-picked as `c38d6a4` with authorship preserved. The fork-specific Debian adaptation is `ccfb0fc`.

<a name="direct-a-scene"></a>
<a name="mac-prompt-for-your-own-film"></a>

## Direct your own film

Open the extracted folder in Codex or another coding assistant that can edit files and run commands. Start with a [shot list](WORKFLOW.md#1-write-the-shot-list). Paste the prompt below with your list.

<details>
<summary><strong>Copy the starter prompt</strong></summary>

```text
Turn my shot list into a silent 1080p motion guide using this repository.

Read README.md, films/starter/film.cpp and engine/scene.hpp. Detect my OS.
On Mac, check the tools with python3 mac_guide.py --check and use
python3 mac_guide.py for the commands below. Let it select Metal or CPU.
On Windows, run python doctor.py and use python guide.py.
On Linux, check the tools with python3 linux_guide.py --check and use
python3 linux_guide.py for the commands below.
If a tool is missing, tell me which one and link its setup step.

Use --new with a unique lowercase name. Edit only that new film folder.
Block the action with simple shapes and clear silhouettes. Set each camera
position, lens and move. Keep scale and screen direction consistent.
Use whole frames and check that the shots add up to the requested length.

Run the launcher with the film name and --info. Preview the hardest shot
with --shot N,
then render the full film. Inspect the start, middle and end of each shot
and both sides of every cut in the MP4. Fix unclear action and render again.

Return the MP4 path, shot timings, renderer, export time and replay command.
Keep authoring time separate from export time. Stop before any cloud job.

My idea, duration and shot list go here.
```

[Open as plain text](PROMPT.txt)

</details>

<a name="work-on-one-shot-at-a-time"></a>

Prefer writing the scene yourself? [Create a film, change the camera and export one shot](docs/DIRECTING.md).

<a name="what-the-download-includes"></a>
<a name="if-something-goes-wrong"></a>

## How I made WHITEOUT

A soldier looks into a blizzard. The first draft showed the creature too soon. I kept the soldier and wreck still, made a short replacement shot where the snow clears, then cut it into the film. [Watch the fix](https://www.youtube.com/watch?v=ezoixH2YtUQ&t=630s).

| Guide | What's inside |
| --- | --- |
| [Five-step workflow](WORKFLOW.md) | Go from a shot list to reference images, a video prompt and the final cut. |
| [WHITEOUT prompt library](WHITEOUT.md) | Copy the templates or open the actual prompts for the film, including the eye reveal and ending. |
| [C++ vs. Three.js vs. Blender](BENCHMARK.md) | Review time, estimated API cost and what was already built for the Windows test. |
| [Setup and troubleshooting](docs/SETUP.md) | Install dependencies, check GPU access and update an older copy. |

The download includes both example scenes, source code and prompts. The production files for WHITEOUT stay separate. Any paid video generation happens in your chosen video tool.

[Chase AI](https://www.youtube.com/@Chase-H-AI) · [MIT license](LICENSE) · [Mac test results](https://github.com/cth9191/cpp-motion-guide/actions/runs/49210920524)
