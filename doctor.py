"""Check local prerequisites without installing anything or submitting a job."""
import json,os,platform,shutil,subprocess as sp,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
failed=[]
def report(label,ok,hint,detail=''):
    print((' OK  ' if ok else 'FIX  ')+label+('   '+detail if ok and detail else ''))
    if not ok:failed.append(hint)
def text(program,*args):
    try:
        p=sp.run([str(program),*args],cwd=root,capture_output=True,encoding='utf8',errors='replace',timeout=15)
        return p.stdout.strip() if p.returncode==0 else ''
    except (OSError,sp.TimeoutExpired):return ''
def checksums():
    entries=(root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
    for entry in entries:
        h,name=entry.split('  ',1)
        f=root/name
        if not f.is_file() or h!=hashlib.sha256(f.read_bytes()).hexdigest():
            print('NOTE  Different from the distributed file   '+name)
def finish(next_step):
    if failed:
        for item in failed:print('  '+item)
        return 1
    print(next_step)
    return 0
def windows():
    report('Windows x64',os.name=='nt' and platform.machine().lower() in ('amd64','x86_64'),'Use a 64-bit Windows system with Direct3D feature level 11 or higher.')
    report('Python 3.9+',sys.version_info>=(3,9),'Use Python 3.9 or newer.',platform.python_version())
    tool=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Microsoft Visual Studio/Installer/vswhere.exe'
    compiler=text(tool,'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath')
    available=(bool(compiler) and (Path(compiler)/'VC/Auxiliary/Build/vcvars64.bat').is_file()) or bool(shutil.which('cl'))
    report('MSVC x64',available,'Install Visual Studio Build Tools, including Desktop development with C++ and the Windows SDK, or open an x64 Native Tools Command Prompt.')
    encoders=text('ffmpeg','-hide_banner','-encoders')
    report('FFmpeg with libx264',any(' libx264 ' in line for line in encoders.splitlines()),'Put a build of FFmpeg that includes the libx264 encoder on PATH.')
    report('FFprobe',text('ffprobe','-version').startswith('ffprobe version'),'Add FFprobe to PATH alongside FFmpeg.')
    checksums()
    return finish('Run python guide.py starter to test the Windows SDK, GPU, video encoder and playback file together.')
def linux():
    os_name=text('sh','-c','. /etc/os-release 2>/dev/null && printf %s "$PRETTY_NAME"') or 'Linux'
    family=text('sh','-c','. /etc/os-release 2>/dev/null && printf "%s %s" "$ID" "$ID_LIKE"').split()
    if 'arch' in family:install='sudo pacman -S --needed base-devel clang ffmpeg python'
    elif family and set(family)&{'debian','ubuntu'}:install='sudo apt install build-essential python3 ffmpeg'
    elif family and set(family)&{'fedora','rhel'}:install='sudo dnf install gcc-c++ python3 ffmpeg'
    elif family and set(family)&{'suse','opensuse'}:install='sudo zypper install gcc-c++ python3 ffmpeg'
    else:install='Install a C++17 compiler, Python 3.9+ and FFmpeg with libx264 and ffprobe.'
    report('Linux x64',platform.machine().lower() in ('x86_64','amd64','aarch64','arm64'),'Use a 64-bit Linux system.',os_name+' · '+platform.release()+' · '+platform.machine())
    report('Python 3.9+',sys.version_info>=(3,9),'Use Python 3.9 or newer.',platform.python_version())
    found=None
    for name in (os.environ.get('CXX'),'clang++','g++'):
        if name and shutil.which(name):
            found=name;break
    version=text(found,'--version').splitlines()[0] if found else ''
    report('C++17 compiler (clang++ or g++)',bool(found),'Install a C++17 compiler: '+install,version)
    encoders=text('ffmpeg','-hide_banner','-encoders')
    report('FFmpeg with libx264',any(' libx264 ' in line for line in encoders.splitlines()),'Install FFmpeg with libx264: '+install)
    report('FFprobe',text('ffprobe','-version').startswith('ffprobe version'),'Install FFmpeg, which supplies FFprobe: '+install)
    checksums()
    return finish('Run python3 linux_guide.py starter to test the CPU renderer, video encoder and playback file together.')
def run():
    if sys.platform.startswith('linux'):return linux()
    if os.name=='nt':return windows()
    print('Use mac_guide.py on macOS. This check covers Windows and Linux.')
    return 1
if __name__=='__main__':sys.exit(run())
