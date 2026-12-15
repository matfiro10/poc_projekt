import sys
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort
from src.constants import ImageArray


def _get_default_models_dir() -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and meipass is not None:
        base = Path(meipass)
        if (base / "src" / "models" / "onnx").is_dir():
            return base / "src" / "models" / "onnx"
        return base / "models" / "onnx"
    return Path(__file__).resolve().parents[1] / "models" / "onnx"


DEFAULT_MODELS_DIR = _get_default_models_dir()
SUPPORTED_SCALES = frozenset({2, 3, 4})

_SESSION_CACHE: dict[Path, ort.InferenceSession] = {}


def _get_session(model_path: Path) -> ort.InferenceSession:
    cached = _SESSION_CACHE.get(model_path)
    if cached is not None:
        return cached

    if not model_path.is_file():
        raise FileNotFoundError(f"Brak pliku modelu SRCNN: {model_path}")

    session = ort.InferenceSession(
        str(model_path), providers=["CPUExecutionProvider"]
    )
    _SESSION_CACHE[model_path] = session
    return session


def _infer_luminance(session: ort.InferenceSession, y_channel: np.ndarray) -> np.ndarray:
    blob = (y_channel.astype(np.float32) / 255.0)[np.newaxis, np.newaxis, :, :]
    input_name = session.get_inputs()[0].name
    output = session.run(None, {input_name: blob})[0][0, 0]

    if output.shape != y_channel.shape:
        pad_y = (y_channel.shape[0] - output.shape[0]) // 2
        pad_x = (y_channel.shape[1] - output.shape[1]) // 2
        patched = y_channel.astype(np.float32) / 255.0
        patched[
            pad_y : pad_y + output.shape[0],
            pad_x : pad_x + output.shape[1],
        ] = output
        output = patched

    return np.clip(output * 255.0, 0.0, 255.0).astype(np.uint8)


def srcnn_interp(
        image: ImageArray,
        scale: int,
        models_dir: Path | str = DEFAULT_MODELS_DIR,
) -> ImageArray:
    if scale not in SUPPORTED_SCALES:
        allowed = sorted(SUPPORTED_SCALES)
        raise ValueError(
            f"SRCNN obsługuje tylko skale {allowed}, otrzymano: {scale}x."
        )

    model_path = Path(models_dir) / f"srcnn_x{scale}.onnx"
    session = _get_session(model_path)

    height, width = image.shape[:2]
    target_size = (width * scale, height * scale)
    bicubic = cv2.resize(image, target_size, interpolation=cv2.INTER_CUBIC)

    if bicubic.ndim == 2:
        return _infer_luminance(session, bicubic)

    has_alpha = bicubic.shape[2] == 4
    rgb = bicubic[:, :, :3] if has_alpha else bicubic

    ycrcb = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    out_y = _infer_luminance(session, y)

    merged = cv2.merge([out_y, cr, cb])
    out_rgb = cv2.cvtColor(merged, cv2.COLOR_YCrCb2RGB)

    if has_alpha:
        alpha = bicubic[:, :, 3:4]
        return np.concatenate([out_rgb, alpha], axis=2)

    return out_rgb