"""Dang ky thu muc DLL CUDA 12 cua cac goi nvidia-*-cu12 truoc khi import faster_whisper/ctranslate2.
ctranslate2 nap cublas/cudnn bang LoadLibrary thuong, nen phai dua thu muc vao PATH
(os.add_dll_directory mot minh khong du)."""
import glob, os, site

def setup(verbose=False):
    found = []
    for sp in site.getsitepackages():
        for d in sorted(glob.glob(os.path.join(sp, "nvidia", "*", "bin"))):
            os.add_dll_directory(d)
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            found.append(d)
            if verbose:
                print("dll dir", d, "->", sorted(os.listdir(d))[:8])
    return found
