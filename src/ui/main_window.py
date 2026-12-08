from pathlib import Path
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.image_upscaler import ImageUpscaler, InterpolationAlgorithm, ScaleFactor
from src.ui.image_card import ImageCard
from src.ui.styles import APP_STYLESHEET
from src.ui.translations import text
from src.ui.ui_helpers import (
    ask_open_image_path,
    ask_save_image_path,
    format_resolution_banner,
    show_info,
    show_warning,
)
from src.utils.qt_image_utils import ImageIOError

ICONS_DIR = Path(__file__).resolve().parent.parent / "icons"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self._upscaler = ImageUpscaler()
        self._lang = "pl"
        self._init_ui()
        self._connect_signals()

    def _create_button(
        self, label: str, object_name: str | None = None
    ) -> QPushButton:
        button = QPushButton(label)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if object_name is not None:
            button.setObjectName(object_name)
        return button

    def _init_ui(self) -> None:
        self.setWindowTitle("Image Rescaling Benchmark Tool")
        self.resize(960, 680)

        central_widget = QWidget()
        central_widget.setObjectName("central_widget")
        central_widget.setStyleSheet(APP_STYLESHEET)
        self.setCentralWidget(central_widget)

        self._main_layout = QVBoxLayout(central_widget)
        self._main_layout.setContentsMargins(14, 14, 14, 14)
        self._main_layout.setSpacing(12)

        self._info_label = QLabel("")
        self._info_label.setObjectName("info_banner")
        self._info_label.setFixedHeight(44)
        self._info_label.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        self._info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._main_layout.addWidget(self._info_label)

        self._content_layout = QHBoxLayout()
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(12)
        self._main_layout.addLayout(self._content_layout, 1)

        self._left_card = ImageCard(placeholder="Obraz")
        self._right_card = ImageCard(placeholder="Wynik")

        self._center_panel = self._build_control_panel()

        self._content_layout.addWidget(self._left_card, 1)
        self._content_layout.addWidget(self._center_panel)
        self._content_layout.addWidget(self._right_card, 1)

        self._apply_language()

    def _build_control_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("control_panel")
        panel.setFixedWidth(210)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self._center_button_load = self._create_button("")
        self._center_button_other = self._create_button("", "primary_button")
        self._center_button_fit = self._create_button("")
        self._center_button_export = self._create_button("")
        self._center_button_rest = self._create_button("", "reset_button")

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.Shape.HLine)

        self._center_opis_label = QLabel("Metoda:")
        self._center_opis_label.setObjectName("section_label")
        self._center_opis_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._center_chose_method = QComboBox()
        self._center_chose_method.setCursor(Qt.CursorShape.PointingHandCursor)
        for algo in InterpolationAlgorithm:
            self._center_chose_method.addItem(algo.label, algo)

        self._center_scale_label = QLabel("Skala:")
        self._center_scale_label.setObjectName("section_label")
        self._center_scale_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._center_chose_scale = QComboBox()
        self._center_chose_scale.setCursor(Qt.CursorShape.PointingHandCursor)
        for factor in ScaleFactor:
            self._center_chose_scale.addItem(factor.label, factor)
        self._center_chose_scale.setCurrentIndex(
            list(ScaleFactor).index(self._upscaler.scale)
        )

        self._center_button_change = self._create_button("", "lang_button")
        self._center_button_change.setIcon(QIcon(str(ICONS_DIR / "pl.svg")))
        self._center_button_change.setIconSize(QSize(38, 26))

        layout.addWidget(self._center_button_load)
        layout.addWidget(self._center_button_other)
        layout.addWidget(self._center_button_fit)
        layout.addWidget(self._center_button_export)
        layout.addWidget(self._center_button_rest)
        layout.addWidget(divider)
        layout.addWidget(self._center_opis_label)
        layout.addWidget(self._center_chose_method)
        layout.addWidget(self._center_scale_label)
        layout.addWidget(self._center_chose_scale)
        layout.addStretch(1)
        layout.addWidget(self._center_button_change)

        return panel

    def _connect_signals(self) -> None:
        self._center_button_load.clicked.connect(self._on_load_image)
        self._center_button_other.clicked.connect(self._on_process_image)
        self._center_button_rest.clicked.connect(self._on_reset)
        self._center_button_export.clicked.connect(self._on_export)
        self._center_button_fit.clicked.connect(self._on_fit_view)
        self._center_button_change.clicked.connect(self._on_change_language)
        self._center_chose_method.currentIndexChanged.connect(self._on_method_changed)
        self._center_chose_scale.currentIndexChanged.connect(self._on_scale_changed)

        self._left_card.viewChanged.connect(
            lambda: self._right_card.sync_from(self._left_card)
        )
        self._right_card.viewChanged.connect(
            lambda: self._left_card.sync_from(self._right_card)
        )

    def _on_load_image(self) -> None:
        file_path = ask_open_image_path(self)
        if not file_path:
            return

        try:
            self._upscaler.load_image(file_path)
        except ImageIOError as exc:
            show_warning(self, self.t["msg_load_error"], str(exc))
            return

        orig_pixmap = self._upscaler.get_original_pixmap()
        self._left_card.set_pixmap(orig_pixmap)
        self._left_card.fit_image()

        self._right_card.clear_image(self.t["right_view_scale"])
        self._info_label.setText(
            f"Oryginał: {orig_pixmap.width()}x{orig_pixmap.height()} px"
        )

    def _on_process_image(self) -> None:
        if not self._upscaler.has_image:
            show_info(self, self.t["msg_info_title"], self.t["msg_no_image"])
            return

        try:
            res = self._upscaler.process()
        except ImageIOError as exc:
            show_warning(self, self.t["msg_process_error"], str(exc))
            return

        orig_pixmap = self._upscaler.get_original_pixmap()
        res_pixmap = self._upscaler.get_result_pixmap(auto_process=False)

        self._right_card.set_pixmap(res_pixmap, reference_size=orig_pixmap.size())
        self._right_card.sync_from(self._left_card)

        rh, rw = res.shape[:2]
        method_name = self.t["methods"][self._upscaler.algorithm.value]
        self._info_label.setText(
            format_resolution_banner(
                orig_pixmap.width(),
                orig_pixmap.height(),
                rw,
                rh,
                method_name,
                self._upscaler.scale.label,
            )
        )

    def _on_reset(self) -> None:
        self._upscaler = ImageUpscaler(
            default_scale=ScaleFactor(self._center_chose_scale.currentData()),
            default_algorithm=InterpolationAlgorithm(
                self._center_chose_method.currentData()
            ),
        )
        self._left_card.clear_image("")
        self._right_card.clear_image("")
        self._info_label.setText("")

        self._apply_language()

    def _on_export(self) -> None:
        if not self._upscaler.has_image:
            show_info(self, "Export", "Najpierw wczytaj obraz.")
            return

        save_path = ask_save_image_path(self)
        if not save_path:
            return

        try:
            self._upscaler.save_result(save_path, auto_process=True)
            if not self._right_card.has_pixmap():
                orig_pixmap = self._upscaler.get_original_pixmap()
                res_pixmap = self._upscaler.get_result_pixmap(auto_process=False)
                self._right_card.set_pixmap(
                    res_pixmap, reference_size=orig_pixmap.size()
                )
                self._right_card.sync_from(self._left_card)
        except ImageIOError as exc:
            show_warning(self, self.t["msg_save_error"], str(exc))

    def _on_fit_view(self) -> None:
        self._left_card.fit_image()
        self._right_card.fit_image()

    def _on_method_changed(self) -> None:
        selected_algo = InterpolationAlgorithm(self._center_chose_method.currentData())
        self._upscaler.algorithm = selected_algo
        if self._upscaler.has_image:
            method_name = self.t["methods"][selected_algo.value]
            self._right_card.clear_image(
                self.t["status_method_changed"].format(method=method_name)
            )

    def _on_scale_changed(self) -> None:
        selected_scale = ScaleFactor(self._center_chose_scale.currentData())
        self._upscaler.scale = selected_scale
        if self._upscaler.has_image:
            self._right_card.clear_image(f"Zmieniono skalę na: {selected_scale.label}")

    def _apply_language(self) -> None:
        self.t = text[self._lang]

        self.setWindowTitle(self.t["window_title"])
        self._center_button_load.setText(self.t["button_load"])
        self._center_button_other.setText(self.t["button_other"])
        self._center_button_rest.setText(self.t["button_rest"])
        self._center_button_export.setText(self.t["button_export"])
        self._center_button_fit.setText(self.t["button_fit"])
        self._center_opis_label.setText(self.t["opis_label"])
        self._center_scale_label.setText(self.t["scale_label"])

        self._flag_on_change()

        if not self._upscaler.has_image:
            self._info_label.setText(self.t["info_label"])

        if not self._left_card.has_pixmap():
            self._left_card.clear_image(self.t["left_view"])

        if not self._right_card.has_pixmap():
            if self._upscaler.has_image:
                self._right_card.clear_image(self.t["right_view_scale"])
            else:
                self._right_card.clear_image(self.t["right_view"])

        for idx in range(self._center_chose_method.count()):
            raw_data = self._center_chose_method.itemData(idx)
            if raw_data is not None:
                algo = InterpolationAlgorithm(raw_data)
                self._center_chose_method.setItemText(
                    idx, self.t["methods"][algo.value]
                )

    def _on_change_language(self) -> None:
        self._lang = "en" if self._lang == "pl" else "pl"
        self._apply_language()

    def _flag_on_change(self) -> None:
        icon_name = "pl.svg" if self._lang == "pl" else "gb.svg"
        self._center_button_change.setIcon(QIcon(str(ICONS_DIR / icon_name)))
