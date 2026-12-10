from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QVBoxLayout, QWidget

from src.ui.styles import CANVAS_BG_COLOR, CANVAS_TEXT_COLOR
from src.ui.sync_image_view import SyncImageView


class ImageCard(QWidget):
    viewChanged = Signal()

    def __init__(
        self,
        placeholder: str = "",
        bg_color: str = CANVAS_BG_COLOR,
        text_color: str = CANVAS_TEXT_COLOR,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("image_card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(0)

        self._view = SyncImageView(
            placeholder=placeholder,
            bg_color=bg_color,
            text_color=text_color,
        )
        self._view.viewChanged.connect(self.viewChanged.emit)
        layout.addWidget(self._view, 1)

    @property
    def view(self) -> SyncImageView:
        return self._view

    def set_pixmap(
        self, pixmap: QPixmap, reference_size: QSize | None = None
    ) -> None:
        if reference_size is not None:
            self._view.set_pixmap(pixmap, reference_size=reference_size)
        else:
            self._view.set_pixmap(pixmap)

    def clear_image(self, text: str = "") -> None:
        self._view.clear_image(text)

    def fit_image(self) -> None:
        self._view.fit_image()

    def has_pixmap(self) -> bool:
        return self._view.has_pixmap()

    def sync_from(self, other: "ImageCard") -> None:
        self._view.sync_from(other.view)
