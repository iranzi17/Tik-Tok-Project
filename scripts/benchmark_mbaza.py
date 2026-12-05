"""Research-only Mbaza CPU comparison, using separately cached upstream code.

This is not a production provider: runtime compatibility, frontend rights and
native-speaker pronunciation must pass review first. No hosted inference calls.
"""
import argparse
import csv
import json
import sys
import threading
import time
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / ".tools/mbaza-source"))
    import models
    import numpy as np
    import psutil
    import soundfile as sf
    import torch
    from common.text.text_processing import TextProcessing
    from waveglow.denoiser import Denoiser
    from waveglow.model import WaveGlow

    torch.set_num_threads(4)
    start = time.perf_counter()
    process = psutil.Process()
    peak = [process.memory_info().rss]
    stop = threading.Event()

    def monitor():
        while not stop.wait(0.05):
            peak[0] = max(peak[0], process.memory_info().rss)

    threading.Thread(target=monitor, daemon=True).start()
    torch.serialization.add_safe_globals([argparse.Namespace])
    parser = models.parse_model_args("FastPitch", argparse.ArgumentParser(add_help=False))
    args = parser.parse_args(["--energy-conditioning"])
    args.symbol_set = "kinyarwanda"
    args.n_speakers = 1
    pitch = models.get_model("FastPitch", models.get_model_config("FastPitch", args), torch.device("cpu"))
    checkpoint = torch.load(root / ".tools/models/mbaza/kinyarwanda_fastpitch_checkpoint_2000.pt",
                            map_location="cpu", weights_only=True, mmap=True)
    state_key = "ema_state_dict" if checkpoint.get("ema_state_dict") else "state_dict"
    state = {k.removeprefix("module."): v for k, v in checkpoint[state_key].items()}
    pitch.load_state_dict(state, strict=True)
    pitch.eval()
    del checkpoint, state
    checkpoint = torch.load(root / ".tools/models/mbaza/nvidia_waveglow256pyt_fp16.pt",
                            map_location="cpu", weights_only=True)
    vocoder_key = "ema_state_dict" if checkpoint.get("ema_state_dict") else "state_dict"
    state = {k.removeprefix("module."): v for k, v in checkpoint[vocoder_key].items()}
    del checkpoint
    parser = models.parse_model_args("WaveGlow", argparse.ArgumentParser(add_help=False))
    args = parser.parse_args(["--wn-channels", "256"])
    glow = models.get_model("WaveGlow", models.get_model_config("WaveGlow", args), torch.device("cpu"))
    glow.load_state_dict(state, strict=True)
    del state
    glow.eval()
    glow = WaveGlow.remove_weightnorm(glow)
    denoiser = Denoiser(glow)
    load_seconds = time.perf_counter() - start
    frontend = TextProcessing("kinyarwanda", ["kinyar_cleaners"], p_arpabet=0.0)
    with (root / ".tools/mbaza-text/kinyar_transliterations.csv").open(encoding="utf-8") as stream:
        replacements = list(csv.reader(stream))[1:]
    source = root / "projects/mini_dramas/tts_benchmark/kinya_flex/request.json"
    samples = [s for s in json.loads(source.read_text(encoding="utf-8"))["samples"]
               if s["character"] == "Aline" or (s["character"] == "Mugabo" and s["case"] == "pilot")]
    output = root / "projects/mini_dramas/tts_benchmark/mbaza"
    output.mkdir(parents=True, exist_ok=True)
    results = []
    try:
        for item in samples:
            torch.manual_seed(42)
            text = item["text"]
            for before, after in replacements:
                text = text.replace(before, after)
            text = ". " + text + " ."
            x = torch.tensor(frontend.encode_text(text), dtype=torch.long).unsqueeze(0)
            started = time.perf_counter()
            with torch.inference_mode():
                mel, mel_lens, *_ = pitch.infer(x, pace=0.8, speaker=0)
                raw = glow.infer(mel, sigma=0.9)
                waveform = denoiser(raw.float(), strength=0.01).reshape(-1).cpu().numpy()
                waveform = waveform[:int(mel_lens[0]) * 256]
            elapsed = time.perf_counter() - started
            if not waveform.size or not np.isfinite(waveform).all():
                raise ValueError("Invalid vocoder output")
            gain = min(1.0, 0.98 / max(float(np.max(np.abs(waveform))), 1e-12))
            path = output / f"single_female_{item['character']}_{item['case']}.wav"
            sf.write(path, waveform * gain, 22050, subtype="PCM_16")
            result = {"text": item["text"], "case": item["case"], "script_character": item["character"],
                      "voice": "single female, including Mugabo's text", "output": str(path),
                      "seconds": len(waveform) / 22050, "generation_seconds": elapsed,
                      "peak_rss_bytes": peak[0], "output_gain": gain,
                      "denoiser": "reference strength 0.01",
                      "pronunciation_review": "pending native-speaker listening"}
            results.append(result)
            print(json.dumps(result), flush=True)
    finally:
        stop.set()
        (output / "metrics.json").write_text(json.dumps({
            "engine": "mbaza-fastpitch-waveglow", "load_seconds": load_seconds,
            "peak_rss_bytes": peak[0], "samples": results,
            "production_approved": False, "sample_rate": 22050,
            "pitch_weights": state_key, "vocoder_weights": vocoder_key,
        }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
