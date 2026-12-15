from pathlib import Path
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QIcon, QIntValidator
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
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
MIN_TARGET_DIMENSION = 1
MAX_TARGET_DIMENSION = 32768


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

    def _create_dimension_input(self, default_value: int) -> QLineEdit:
        field = QLineEdit(str(default_value))
        field.setObjectName("dim_input")
        field.setValidator(
            QIntValidator(MIN_TARGET_DIMENSION, MAX_TARGET_DIMENSION, field)
        )
        field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        field.setMinimumWidth(0)
        field.setTextMargins(0, 0, 0, 0)
        field.setEnabled(False)
        return field

    def _parse_dimension(self, field: QLineEdit) -> int | None:
        raw = field.text().strip()
        if not raw:
            return None
        try:
            value = int(raw)
        except ValueError:
            return None
        if MIN_TARGET_DIMENSION <= value <= MAX_TARGET_DIMENSION:
            return value
        return None

    def _set_dimension_inputs(self, width: int, height: int) -> None:
        self._width_input.blockSignals(True)
        self._height_input.blockSignals(True)
        self._width_input.setText(str(width))
        self._height_input.setText(str(height))
        self._width_input.blockSignals(False)
        self._height_input.blockSignals(False)

    def _normalize_dimension_inputs(self) -> None:
        fallback_w, fallback_h = 64, 64
        if self._upscaler.custom_size is not None:
            fallback_w, fallback_h = self._upscaler.custom_size
        elif self._upscaler.original_image is not None:
            fallback_h, fallback_w = self._upscaler.original_image.shape[:2]

        width = self._parse_dimension(self._width_input) or fallback_w
        height = self._parse_dimension(self._height_input) or fallback_h
        self._set_dimension_inputs(width, height)
        if self._custom_res_checkbox.isChecked():
            self._upscaler.custom_size = (width, height)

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

        self._center_opis_label = QLabel("")
        self._center_opis_label.setObjectName("section_label")
        self._center_opis_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._center_chose_method = QComboBox()
        self._center_chose_method.setCursor(Qt.CursorShape.PointingHandCursor)
        for algo in InterpolationAlgorithm:
            self._center_chose_method.addItem(algo.label, algo)

        self._center_scale_label = QLabel("")
        self._center_scale_label.setObjectName("section_label")
        self._center_scale_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._center_chose_scale = QComboBox()
        self._center_chose_scale.setCursor(Qt.CursorShape.PointingHandCursor)
        for factor in ScaleFactor:
            self._center_chose_scale.addItem(factor.label, factor)
        self._center_chose_scale.setCurrentIndex(
            list(ScaleFactor).index(self._upscaler.scale)
        )

        self._custom_res_checkbox = QCheckBox("")
        self._custom_res_checkbox.setCursor(Qt.CursorShape.PointingHandCursor)

        dims_layout = QHBoxLayout()
        dims_layout.setContentsMargins(0, 0, 0, 0)
        dims_layout.setSpacing(6)

        self._width_input = self._create_dimension_input(64)
        self._height_input = self._create_dimension_input(64)

        dim_separator = QLabel("×")
        dim_separator.setObjectName("dim_separator")
        dim_separator.setAlignment(Qt.AlignmentFlag.AlignCenter)

        dims_layout.addWidget(self._width_input, 1)
        dims_layout.addWidget(dim_separator)
        dims_layout.addWidget(self._height_input, 1)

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
        layout.addWidget(self._custom_res_checkbox)
        layout.addLayout(dims_layout)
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
        self._custom_res_checkbox.toggled.connect(self._on_custom_res_toggled)
        self._width_input.textChanged.connect(self._on_custom_size_changed)
        self._height_input.textChanged.connect(self._on_custom_size_changed)
        self._width_input.editingFinished.connect(self._normalize_dimension_inputs)
        self._height_input.editingFinished.connect(self._normalize_dimension_inputs)

        self._left_card.viewChanged.connect(
            lambda: self._right_card.sync_from(self._left_card)
        )
        self._right_card.viewChanged.connect(
            lambda: self._left_card.sync_from(self._right_card)
        )

    def _update_resolution_banner(self) -> None:
        if self._upscaler.original_image is None:
            return
        oh, ow = self._upscaler.original_image.shape[:2]
        if self._upscaler.processed_image is None:
            self._info_label.setText(
                self.t["status_original"].format(width=ow, height=oh)
            )
            return

        rh, rw = self._upscaler.processed_image.shape[:2]
        method_name = self.t[f"method_{self._upscaler.algorithm.value}"]
        self._info_label.setText(
            format_resolution_banner(
                ow,
                oh,
                rw,
                rh,
                method_name,
                self._upscaler.target_label,
            )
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

        self._set_dimension_inputs(orig_pixmap.width(), orig_pixmap.height())

        if self._custom_res_checkbox.isChecked():
            self._upscaler.custom_size = (
                orig_pixmap.width(),
                orig_pixmap.height(),
            )

        self._right_card.clear_image(self.t["right_view_scale"])
        self._update_resolution_banner()

    def _on_process_image(self) -> None:
        if not self._upscaler.has_image:
            show_info(self, self.t["msg_info_title"], self.t["msg_no_image"])
            return

        try:
            self._upscaler.process()
        except ImageIOError as exc:
            show_warning(self, self.t["msg_process_error"], str(exc))
            return

        orig_pixmap = self._upscaler.get_original_pixmap()
        res_pixmap = self._upscaler.get_result_pixmap(auto_process=False)

        reference_size = (
            None if self._upscaler.custom_size is not None else orig_pixmap.size()
        )
        self._right_card.set_pixmap(res_pixmap, reference_size=reference_size)
        if reference_size is not None:
            self._right_card.sync_from(self._left_card)
        else:
            self._right_card.fit_image()

        self._update_resolution_banner()

    def _on_reset(self) -> None:
        self._custom_res_checkbox.setChecked(False)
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
            show_info(self, self.t["msg_export_title"], self.t["msg_no_image"])
            return

        save_path = ask_save_image_path(self)
        if not save_path:
            return

        try:
            self._upscaler.save_result(save_path, auto_process=True)
            if not self._right_card.has_pixmap():
                orig_pixmap = self._upscaler.get_original_pixmap()
                res_pixmap = self._upscaler.get_result_pixmap(auto_process=False)
                reference_size = (
                    None
                    if self._upscaler.custom_size is not None
                    else orig_pixmap.size()
                )
                self._right_card.set_pixmap(res_pixmap, reference_size=reference_size)
                if reference_size is not None:
                    self._right_card.sync_from(self._left_card)
                else:
                    self._right_card.fit_image()
                self._update_resolution_banner()
        except ImageIOError as exc:
            show_warning(self, self.t["msg_save_error"], str(exc))

    def _on_fit_view(self) -> None:
        self._left_card.fit_image()
        self._right_card.fit_image()

    def _on_method_changed(self) -> None:
        selected_algo = InterpolationAlgorithm(self._center_chose_method.currentData())
        self._upscaler.algorithm = selected_algo
        if self._upscaler.has_image:
            self._right_card.clear_image(
                self.t["status_method_changed"].format(
                    method=self.t[f"method_{selected_algo}"]
                )
            )

    def _on_scale_changed(self) -> None:
        selected_scale = ScaleFactor(self._center_chose_scale.currentData())
        self._upscaler.scale = selected_scale
        if self._upscaler.has_image and not self._custom_res_checkbox.isChecked():
            self._right_card.clear_image(
                self.t["status_scale_changed"].format(scale=selected_scale.label)
            )

    def _on_custom_res_toggled(self, enabled: bool) -> None:
        self._center_chose_scale.setEnabled(not enabled)
        self._width_input.setEnabled(enabled)
        self._height_input.setEnabled(enabled)

        if enabled:
            width = self._parse_dimension(self._width_input)
            height = self._parse_dimension(self._height_input)
            if width is not None and height is not None:
                self._upscaler.custom_size = (width, height)
        else:
            self._upscaler.custom_size = None

        if self._upscaler.has_image:
            self._right_card.clear_image(
                self.t["status_scale_changed"].format(scale=self._upscaler.target_label)
            )

    def _on_custom_size_changed(self) -> None:
        if not self._custom_res_checkbox.isChecked():
            return

        width = self._parse_dimension(self._width_input)
        height = self._parse_dimension(self._height_input)
        if width is None or height is None:
            return

        self._upscaler.custom_size = (width, height)
        if self._upscaler.has_image:
            self._right_card.clear_image(
                self.t["status_scale_changed"].format(scale=self._upscaler.target_label)
            )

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
        self._custom_res_checkbox.setText(self.t["custom_res_toggle"])
        self._width_input.setToolTip(self.t["width_tooltip"])
        self._height_input.setToolTip(self.t["height_tooltip"])

        for i in range(self._center_chose_method.count()):
            algo = self._center_chose_method.itemData(i)
            self._center_chose_method.setItemText(i, self.t[f"method_{algo}"])

        self._flag_on_change()

        if not self._upscaler.has_image:
            self._info_label.setText(self.t["info_label"])
        else:
            self._update_resolution_banner()

        if not self._left_card.has_pixmap():
            self._left_card.clear_image(self.t["left_view"])

        if not self._right_card.has_pixmap():
            if self._upscaler.has_image:
                self._right_card.clear_image(self.t["right_view_scale"])
            else:
                self._right_card.clear_image(self.t["right_view"])

    def _on_change_language(self) -> None:
        self._lang = "en" if self._lang == "pl" else "pl"
        self._apply_language()

    def _flag_on_change(self) -> None:
        icon_name = "pl.svg" if self._lang == "pl" else "gb.svg"
        self._center_button_change.setIcon(QIcon(str(ICONS_DIR / icon_name)))