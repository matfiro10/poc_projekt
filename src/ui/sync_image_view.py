from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QMouseEvent,
    QPainter,
    QPixmap,
    QResizeEvent,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QWidget,
)

MIN_RELATIVE_ZOOM: float = 0.25
MAX_RELATIVE_ZOOM: float = 80.0
ZOOM_STEP: float = 1.25
MIN_SCENE_PADDING: float = 2000.0
SCENE_PADDING_FACTOR: float = 16.0


class SyncImageView(QGraphicsView):
    viewChanged = Signal()

    def __init__(
        self,
        placeholder: str,
        bg_color: str,
        text_color: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._placeholder: str = placeholder
        self._bg_color: QColor = QColor(bg_color)
        self._text_color: QColor = QColor(text_color)
        self._syncing: bool = False
        self._relative_zoom: float = 1.0
        self._image_rect: QRectF = QRectF()

        self._scene: QGraphicsScene = QGraphicsScene(self)
        self.setScene(self._scene)

        self._pixmap_item: QGraphicsPixmapItem = QGraphicsPixmapItem()
        self._pixmap_item.setTransformationMode(
            Qt.TransformationMode.FastTransformation
        )
        self._scene.addItem(self._pixmap_item)

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setBackgroundBrush(self._bg_color)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.horizontalScrollBar().valueChanged.connect(self._on_scrollbar_changed)
        self.verticalScrollBar().valueChanged.connect(self._on_scrollbar_changed)

    def _on_scrollbar_changed(self) -> None:
        if not self._syncing and self.has_pixmap():
            self.viewChanged.emit()

    def _fit_scale(self) -> float:
        max_viewport: QSize = self.maximumViewportSize()
        vw: int = max_viewport.width()
        vh: int = max_viewport.height()
        if (
            self._image_rect.width() <= 0.0
            or self._image_rect.height() <= 0.0
            or vw <= 0
            or vh <= 0
        ):
            return 1.0
        return min(vw / self._image_rect.width(), vh / self._image_rect.height())

    def _apply_relative_zoom(self, relative_zoom: float) -> float:
        self._relative_zoom = max(
            MIN_RELATIVE_ZOOM, min(MAX_RELATIVE_ZOOM, relative_zoom)
        )
        scale: float = self._fit_scale() * self._relative_zoom
        self.setTransform(QTransform.fromScale(scale, scale))
        return scale

    def _normalized_center(self) -> tuple[float, float]:
        if self._image_rect.width() <= 0.0 or self._image_rect.height() <= 0.0:
            return (0.5, 0.5)
        scene_center: QPointF = self.mapToScene(self.viewport().rect().center())
        nx: float = (
            scene_center.x() - self._image_rect.left()
        ) / self._image_rect.width()
        ny: float = (
            scene_center.y() - self._image_rect.top()
        ) / self._image_rect.height()
        return (nx, ny)

    def _center_on_normalized(self, nx: float, ny: float) -> None:
        target_x: float = self._image_rect.left() + nx * self._image_rect.width()
        target_y: float = self._image_rect.top() + ny * self._image_rect.height()
        self.centerOn(target_x, target_y)

    def _update_padded_scene_rect(self) -> None:
        pad: float = max(
            max(self._image_rect.width(), self._image_rect.height())
            * SCENE_PADDING_FACTOR,
            MIN_SCENE_PADDING,
        )
        self._scene.setSceneRect(self._image_rect.adjusted(-pad, -pad, pad, pad))

    def has_pixmap(self) -> bool:
        return not self._pixmap_item.pixmap().isNull()

    def set_pixmap(
        self, pixmap: QPixmap, reference_size: QSize | None = None
    ) -> None:
        self._syncing = True
        try:
            self._relative_zoom = 1.0
            self._pixmap_item.setPixmap(pixmap)
            if pixmap.isNull():
                self._image_rect = QRectF()
                self._pixmap_item.setTransform(QTransform())
                self._scene.setSceneRect(QRectF())
                self.resetTransform()
                self.viewport().update()
                return

            if (
                reference_size is not None
                and pixmap.width() > 0
                and pixmap.height() > 0
            ):
                sx: float = reference_size.width() / pixmap.width()
                sy: float = reference_size.height() / pixmap.height()
                self._pixmap_item.setTransform(QTransform.fromScale(sx, sy))
                self._image_rect = QRectF(
                    0.0,
                    0.0,
                    float(reference_size.width()),
                    float(reference_size.height()),
                )
            else:
                self._pixmap_item.setTransform(QTransform())
                self._image_rect = QRectF(
                    0.0, 0.0, float(pixmap.width()), float(pixmap.height())
                )

            self._update_padded_scene_rect()
            self._apply_relative_zoom(1.0)
            self.centerOn(self._image_rect.center())
            self.viewport().update()
        finally:
            self._syncing = False

    def clear_image(self, placeholder: str | None = None) -> None:
        if placeholder is not None:
            self._placeholder = placeholder
        self.set_pixmap(QPixmap())

    def fit_image(self) -> None:
        if not self.has_pixmap():
            return
        self._syncing = True
        try:
            self._apply_relative_zoom(1.0)
            self.centerOn(self._image_rect.center())
        finally:
            self._syncing = False

    def sync_from(self, other: "SyncImageView") -> None:
        if self._syncing or not self.has_pixmap() or not other.has_pixmap():
            return
        self._syncing = True
        try:
            nx, ny = other._normalized_center()
            self._apply_relative_zoom(other._relative_zoom)
            self._center_on_normalized(nx, ny)
        finally:
            self._syncing = False

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not self.has_pixmap():
            return

        event.accept()
        delta: int = event.angleDelta().y() or event.pixelDelta().y()
        if delta == 0:
            return

        factor: float = ZOOM_STEP if delta > 0 else 1.0 / ZOOM_STEP
        next_zoom: float = max(
            MIN_RELATIVE_ZOOM, min(MAX_RELATIVE_ZOOM, self._relative_zoom * factor)
        )
        if next_zoom == self._relative_zoom:
            return

        anchor_view: QPoint = event.position().toPoint()
        anchor_scene: QPointF = self.mapToScene(anchor_view)
        vp_center: QPoint = self.viewport().rect().center()

        self._syncing = True
        try:
            scale: float = self._apply_relative_zoom(next_zoom)
            offset_x: float = (anchor_view.x() - vp_center.x()) / scale
            offset_y: float = (anchor_view.y() - vp_center.y()) / scale
            self.centerOn(anchor_scene.x() - offset_x, anchor_scene.y() - offset_y)
        finally:
            self._syncing = False

        self.viewChanged.emit()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if not self.has_pixmap() or self._syncing:
            return
        self._syncing = True
        try:
            nx, ny = self._normalized_center()
            self._apply_relative_zoom(self._relative_zoom)
            self._center_on_normalized(nx, ny)
        finally:
            self._syncing = False

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self.has_pixmap():
            self.fit_image()
            self.viewChanged.emit()
        super().mouseDoubleClickEvent(event)

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        super().drawForeground(painter, rect)
        if not self.has_pixmap():
            painter.save()
            painter.resetTransform()
            painter.setPen(self._text_color)
            painter.drawText(
                self.viewport().rect(),
                Qt.AlignmentFlag.AlignCenter,
                self._placeholder,
            )
            painter.restore()
