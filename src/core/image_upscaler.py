from enum import Enum, StrEnum
from fractions import Fraction
from pathlib import Path
from typing import assert_never
from PySide6.QtGui import QPixmap
from src.algorithms.bicubic_interp import bicubic_interp
from src.algorithms.nn_interp import nn_interp_vectorized
from src.algorithms.srcnn_interp import DEFAULT_MODELS_DIR, srcnn_interp
from src.constants import MAX_OUTPUT_MEGAPIXELS, ImageArray
from src.utils.qt_image_utils import (
    ImageIOError,
    load_image_as_numpy,
    numpy_to_qpixmap,
    save_numpy_image,
)


class ScaleFactor(Enum):
    X1_4 = 1 / 4
    X1_3 = 1 / 3
    X1_2 = 0.5
    X1 = 1
    X2 = 2
    X3 = 3
    X4 = 4

    @property
    def label(self) -> str:
        fraction = Fraction(self.value).limit_denominator(10)

        if fraction.denominator == 1:
            return f"{fraction.numerator}x"

        return f"{fraction.numerator}/{fraction.denominator}x"


class InterpolationAlgorithm(StrEnum):
    NEAREST = "nearest"
    BICUBIC = "bicubic"
    SRCNN = "srcnn"

    @property
    def label(self) -> str:
        match self:
            case InterpolationAlgorithm.NEAREST:
                return "Nearest Neighbor"
            case InterpolationAlgorithm.BICUBIC:
                return "Bicubic"
            case InterpolationAlgorithm.SRCNN:
                return "SRCNN (Deep Learning)"
            case _ as unreachable:
                assert_never(unreachable)


class ImageUpscaler:
    def __init__(
        self,
        default_scale: ScaleFactor = ScaleFactor.X2,
        default_algorithm: InterpolationAlgorithm = InterpolationAlgorithm.NEAREST,
        max_output_megapixels: float = MAX_OUTPUT_MEGAPIXELS,
        models_dir: Path | str = DEFAULT_MODELS_DIR,
    ) -> None:
        self._source_path: Path | None = None
        self._original_image: ImageArray | None = None
        self._processed_image: ImageArray | None = None
        self._scale: ScaleFactor = default_scale
        self._custom_size: tuple[int, int] | None = None
        self._algorithm: InterpolationAlgorithm = default_algorithm
        self._max_output_megapixels: float = max_output_megapixels
        self._models_dir: Path = Path(models_dir)

    @property
    def source_path(self) -> Path | None:
        return self._source_path

    @property
    def original_image(self) -> ImageArray | None:
        return self._original_image

    @property
    def processed_image(self) -> ImageArray | None:
        return self._processed_image

    @property
    def has_image(self) -> bool:
        return self._original_image is not None

    @property
    def scale(self) -> ScaleFactor:
        return self._scale

    @scale.setter
    def scale(self, value: ScaleFactor | int | float) -> None:
        try:
            new_scale = ScaleFactor(value)
        except ValueError as exc:
            allowed = [s.value for s in ScaleFactor]
            raise ValueError(
                f"Nieobsługiwana skala: {value}. Dozwolone wartości: {allowed}"
            ) from exc

        if new_scale != self._scale:
            self._scale = new_scale
            self._processed_image = None

    @property
    def custom_size(self) -> tuple[int, int] | None:
        return self._custom_size

    @custom_size.setter
    def custom_size(self, value: tuple[int, int] | None) -> None:
        if value is not None:
            target_width, target_height = value
            if target_width < 1 or target_height < 1:
                raise ValueError(
                    f"Nieprawidłowa rozdzielczość docelowa: {target_width}x{target_height}"
                )
            normalized: tuple[int, int] | None = (int(target_width), int(target_height))
        else:
            normalized = None

        if normalized != self._custom_size:
            self._custom_size = normalized
            self._processed_image = None

    @property
    def target_label(self) -> str:
        if self._custom_size is not None:
            target_width, target_height = self._custom_size
            return f"{target_width}x{target_height} px"
        return self._scale.label

    @property
    def algorithm(self) -> InterpolationAlgorithm:
        return self._algorithm

    @algorithm.setter
    def algorithm(self, value: InterpolationAlgorithm | str) -> None:
        try:
            new_algorithm = InterpolationAlgorithm(value)
        except ValueError as exc:
            allowed = [a.value for a in InterpolationAlgorithm]
            raise ValueError(
                f"Nieobsługiwany algorytm: {value}. Dozwolone wartości: {allowed}"
            ) from exc

        if new_algorithm != self._algorithm:
            self._algorithm = new_algorithm
            self._processed_image = None

    def load_image(self, file_path: str | Path) -> None:
        loaded: ImageArray = load_image_as_numpy(file_path)

        self._source_path = Path(file_path)
        self._original_image = loaded
        self._processed_image = None

    def process(self) -> ImageArray:
        if self._original_image is None:
            raise ImageIOError("Brak wczytanego obrazu do przetworzenia.")

        height: int
        width: int
        height, width = self._original_image.shape[:2]

        if self._custom_size is not None:
            if self._algorithm == InterpolationAlgorithm.SRCNN:
                raise ImageIOError(
                    "SRCNN obsługuje tylko predefiniowane skale 2x, 3x i 4x "
                    "(bez własnej rozdzielczości)."
                )
            new_width, new_height = self._custom_size
            if new_width == width and new_height == height:
                self._processed_image = self._original_image.copy()
                return self._processed_image
            x_scale: float = new_width / width
            y_scale: float = new_height / height
            factor: float = 0.0
        else:
            factor = float(self._scale.value)
            if factor == 1:
                self._processed_image = self._original_image.copy()
                return self._processed_image
            new_height = max(1, round(height * factor))
            new_width = max(1, round(width * factor))
            x_scale = factor
            y_scale = factor

        out_megapixels: float = (new_height * new_width) / 1_000_000.0
        if out_megapixels > self._max_output_megapixels:
            raise ImageIOError(
                f"Obraz wynikowy ({new_width}x{new_height} px, {out_megapixels:.1f} MP) "
                f"przekracza bezpieczny limit {self._max_output_megapixels:.0f} MP."
            )

        match self._algorithm:
            case InterpolationAlgorithm.NEAREST:
                self._processed_image = nn_interp_vectorized(
                    self._original_image, x_scale, y_scale
                )
            case InterpolationAlgorithm.BICUBIC:
                self._processed_image = bicubic_interp(
                    self._original_image, x_scale, y_scale
                )
            case InterpolationAlgorithm.SRCNN:
                if factor < 1:
                    raise ImageIOError(
                        f"SRCNN obsługuje tylko powiększanie (skale 1x, 2x, 3x, 4x). "
                        f"Wybrana skala: {self._scale.label}."
                    )
                try:
                    self._processed_image = srcnn_interp(
                        self._original_image, int(factor), self._models_dir
                    )
                except (FileNotFoundError, ValueError) as exc:
                    raise ImageIOError(str(exc)) from exc
            case _ as unreachable:
                assert_never(unreachable)

        return self._processed_image

    def get_original_pixmap(self) -> QPixmap:
        if self._original_image is None:
            raise ImageIOError("Nie wczytano jeszcze żadnego obrazu.")
        return numpy_to_qpixmap(self._original_image)

    def get_result_pixmap(self, auto_process: bool = True) -> QPixmap:
        if self._processed_image is None:
            if not auto_process:
                raise ImageIOError("Obraz nie został jeszcze przeskalowany.")
            self.process()

        assert self._processed_image is not None
        return numpy_to_qpixmap(self._processed_image)

    def save_result(self, file_path: str | Path, auto_process: bool = True) -> None:
        if self._processed_image is None:
            if not auto_process:
                raise ImageIOError("Obraz nie został jeszcze przeskalowany.")
            self.process()
        assert self._processed_image is not None
        save_numpy_image(self._processed_image, file_path)
