"""
Entry point that runs Demucs but saves audio via soundfile instead of
torchaudio.save. On this machine, torchaudio's save path requires the
torchcodec package, which in turn needs shared FFmpeg DLLs that aren't
available (only the statically-linked ffmpeg.exe is installed) - so
torchaudio.save always fails with a DLL load error. soundfile bundles
libsndfile and needs nothing external, so it's used here instead.
"""
from pathlib import Path

import soundfile as sf
import torchaudio as ta


def patched_save(path, wav, sample_rate, encoding=None, bits_per_sample=16, **kwargs):
    suffix = Path(str(path)).suffix.lower()
    data = wav.detach().cpu().numpy().T
    subtype = "FLOAT" if encoding == "PCM_F" else f"PCM_{bits_per_sample}"
    sf.write(str(path), data, sample_rate, subtype=subtype)


ta.save = patched_save

import torch  # noqa: E402
from demucs.__main__ import main  # noqa: E402

if __name__ == "__main__":
    if torch.cuda.is_available():
        print(f"[device] GPU kullaniliyor: {torch.cuda.get_device_name(0)}")
    else:
        print("[device] GPU bulunamadi, CPU kullaniliyor (yavas olabilir)")
    main()
