r"""Thu doan mau hieu chuan cho engine (cal_vi.wav, cal_en.wav). Chay bang python cua venv dataset_tools.
Dung: <python> .plans\owner\rec_cal.py --lang vi|en --device 1 [--out engine\calibration] [--seconds 13]
Chi dung sounddevice va wave (da co trong venv dt.py). Ghi WAV PCM 16 bit, mono, tan so goc cua thiet bi."""
import argparse, sys, time, wave
from pathlib import Path
import sounddevice as sd

TEXT = {
    "vi": ["Xin chào, đây là bài thử micro.", "Hôm nay trời nắng đẹp.", "Tôi đang đọc từng câu thật rõ ràng.",
           "Mỗi câu cách nhau một nhịp ngắn.", "Cảm ơn bạn đã lắng nghe."],
    "en": ["Hello, this is a microphone test.", "The weather is nice today.", "I am reading each sentence clearly.",
           "Each sentence has a short pause.", "Thank you for listening."],
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["vi", "en"], required=True)
    ap.add_argument("--device", type=int, required=True)
    ap.add_argument("--out", default=r"engine\calibration")
    ap.add_argument("--seconds", type=float, default=13.0)
    a = ap.parse_args()
    info = sd.query_devices(a.device)
    rate = int(info["default_samplerate"])
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    target = out / f"cal_{a.lang}.wav"
    if target.exists():
        sys.exit(f"{target} da ton tai. Doi ten hoac xoa tay truoc (script khong ghi de).")
    print(f"Thiet bi {a.device}: {info['name']} ({rate} Hz). Doc 5 cau, moi cau cach ~1 giay:")
    for i, s in enumerate(TEXT[a.lang], 1):
        print(f"  {i}. {s}")
    input("Enter de bat dau (dem 3 giay)...")
    for n in (3, 2, 1):
        print(n); time.sleep(1)
    print(f"DANG THU {a.seconds:.0f} giay - noi di")
    buf = sd.rec(int(a.seconds * rate), samplerate=rate, channels=1, dtype="int16", device=a.device)
    sd.wait()
    with wave.open(str(target), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(buf.tobytes())
    peak = int(abs(buf).max())
    import math
    db = 20 * math.log10(max(peak, 1) / 32768)
    print(f"Da ghi {target} ({a.seconds:.0f} s, dinh {db:.1f} dBFS). Dinh nen trong khoang -20..-9 dBFS.")

if __name__ == "__main__":
    main()
