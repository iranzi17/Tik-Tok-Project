"""Isolated CPU inference; run with .venv-kinyarwanda, never the voice environment."""
import argparse
import json
import sys
import threading
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / ".tools/kinya-flex-source"))
    import numpy as np
    import psutil
    import soundfile as sf
    import torch
    from deepkin.data.kinya_norm import text_to_sequence
    from deepkin.modules.tts_arguments import TTSArguments
    from deepkin.modules.tts_commons import intersperse
    from deepkin.modules.tts_modules import FlexTTS

    request = json.loads(args.request.read_text(encoding="utf-8"))
    torch.set_num_threads(4)
    process = psutil.Process()
    peak = [process.memory_info().rss]
    stop = threading.Event()

    def sample():
        while not stop.wait(0.05):
            peak[0] = max(peak[0], process.memory_info().rss)

    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    started = time.perf_counter()
    # Safe tensor-only loading; mmap avoids materializing training optimizer tensors.
    checkpoint = torch.load(request["checkpoint"], map_location="cpu", weights_only=True, mmap=True)
    state = checkpoint["model_state_dict"]
    model = FlexTTS(TTSArguments().from_dict(state["tts_args"]))
    model.load_state_dict(state["flex_tts"], strict=True)
    model.eval()
    model.remove_weight_norm()
    del model.enc_q
    del checkpoint, state
    load_seconds = time.perf_counter() - started
    results = []
    try:
        for item in request["samples"]:
            torch.manual_seed(item.get("seed", 42))
            sequence = intersperse(text_to_sequence(item["text"], norm=True), 0)
            x = torch.tensor(sequence, dtype=torch.long).unsqueeze(0)
            start = time.perf_counter()
            with torch.inference_mode():
                waveform = model.infer(
                    x, torch.tensor([x.size(1)]), torch.tensor([item["speaker_id"]]),
                    noise_scale=0.667, length_scale=1.0,
                )[0][0].cpu().float().numpy().reshape(-1)
            elapsed = time.perf_counter() - start
            if not waveform.size or not np.isfinite(waveform).all():
                raise ValueError("Invalid generated waveform")
            output = Path(item["output"])
            output.parent.mkdir(parents=True, exist_ok=True)
            peak_amplitude = float(np.max(np.abs(waveform)))
            # Preserve raw benchmark measurements, but avoid clipping PCM exports.
            output_gain = min(1.0, 0.98 / max(peak_amplitude, 1e-12))
            sf.write(output, waveform * output_gain, 24000, subtype="PCM_16")
            result = dict(item, seconds=len(waveform) / 24000, generation_seconds=elapsed,
                          peak_rss_bytes=peak[0], clipping_fraction=float(np.mean(np.abs(waveform) >= 1)),
                          rms=float(np.sqrt(np.mean(waveform ** 2))),
                          peak_amplitude=peak_amplitude, output_gain=output_gain,
                          pronunciation_review="pending native-speaker listening",
                          emotion_control="text punctuation only; no explicit emotion conditioning")
            results.append(result)
            print(json.dumps(result, ensure_ascii=True), flush=True)
    finally:
        stop.set()
        monitor.join()
        Path(request["metrics"]).write_text(json.dumps({
            "engine": "kinya-flex", "load_seconds": load_seconds, "peak_rss_bytes": peak[0],
            "sample_rate": 24000, "samples": results,
        }, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
