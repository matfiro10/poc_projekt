import inspect
from pathlib import Path
import torch
from torch import nn

SRC_DIR = Path(__file__).resolve().parent
PTH_DIR = SRC_DIR / "models" / "pth"
ONNX_DIR = SRC_DIR / "models" / "onnx"


class SRCNN(nn.Module):
    def __init__(self, num_channels: int = 1) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(num_channels, 64, kernel_size=9, padding=9 // 2)
        self.conv2 = nn.Conv2d(64, 32, kernel_size=5, padding=5 // 2)
        self.conv3 = nn.Conv2d(32, num_channels, kernel_size=5, padding=5 // 2)
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.relu(self.conv1(x))
        x = self.relu(self.conv2(x))
        return self.conv3(x)


def convert_all(pth_dir: Path = PTH_DIR, onnx_dir: Path = ONNX_DIR) -> None:
    onnx_dir.mkdir(parents=True, exist_ok=True)

    dummy_input = torch.randn(1, 1, 64, 64)
    export_kwargs: dict = {
        "opset_version": 12,
        "input_names": ["input"],
        "output_names": ["output"],
        "dynamic_axes": {
            "input": {2: "height", 3: "width"},
            "output": {2: "height", 3: "width"},
        },
    }
    if "dynamo" in inspect.signature(torch.onnx.export).parameters:
        export_kwargs["dynamo"] = False

    for scale in (2, 3, 4):
        pth_path = pth_dir / f"srcnn_x{scale}.pth"
        onnx_path = onnx_dir / f"srcnn_x{scale}.onnx"

        if not pth_path.is_file():
            print(f"Pominięto (brak pliku): {pth_path}")
            continue

        model = SRCNN(num_channels=1)
        state_dict = torch.load(pth_path, map_location="cpu", weights_only=True)
        model.load_state_dict(state_dict)
        model.eval()

        torch.onnx.export(model, dummy_input, str(onnx_path), **export_kwargs)
        print(f"Wygenerowano: {onnx_path}")


if __name__ == "__main__":
    convert_all()