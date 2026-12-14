CANVAS_BG_COLOR = "#121418"
CANVAS_TEXT_COLOR = "#7D8590"

APP_STYLESHEET = """
QWidget#central_widget {
    background-color: #121417;
    color: #E6EDF3;
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
}

QLabel#info_banner {
    background-color: #1A1D24;
    border: 1px solid #2B303B;
    border-radius: 8px;
    color: #E6EDF3;
    padding: 8px 16px;
}

QWidget#image_card,
QWidget#control_panel {
    background-color: #1A1D24;
    border: 1px solid #2B303B;
    border-radius: 10px;
}

QPushButton {
    background-color: #252A34;
    border: 1px solid #343B48;
    border-radius: 7px;
    color: #E6EDF3;
    font-size: 13px;
    font-weight: 500;
    min-height: 38px;
    padding: 0 12px;
}

QPushButton:hover {
    background-color: #2F3643;
    border-color: #465062;
}

QPushButton:pressed {
    background-color: #1F242D;
}

QPushButton#primary_button {
    background-color: #2563EB;
    border: 1px solid #3B82F6;
    color: #FFFFFF;
    font-weight: 600;
}

QPushButton#primary_button:hover {
    background-color: #1D4ED8;
    border-color: #60A5FA;
}

QPushButton#primary_button:pressed {
    background-color: #1E40AF;
}

QPushButton#reset_button:hover {
    background-color: #3A2024;
    border-color: #7F1D1D;
    color: #FCA5A5;
}

QPushButton#lang_button {
    background-color: #22262F;
    border: 1px solid #2E3440;
    border-radius: 8px;
    min-height: 42px;
    padding: 4px;
}

QPushButton#lang_button:hover {
    background-color: #2C323E;
    border-color: #465062;
}

QLabel#section_label {
    color: #8B949E;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    margin-top: 4px;
}

QLabel#dim_separator {
    color: #8B949E;
    font-size: 13px;
    font-weight: 600;
}

QComboBox {
    background-color: #252A34;
    border: 1px solid #343B48;
    border-radius: 7px;
    color: #E6EDF3;
    font-size: 13px;
    min-height: 36px;
    padding: 0 10px;
}

QComboBox:hover {
    border-color: #465062;
    background-color: #2B313D;
}

QComboBox:disabled {
    background-color: #1C2028;
    border-color: #282D37;
    color: #5C6470;
}

QComboBox QAbstractItemView {
    background-color: #1E222B;
    border: 1px solid #343B48;
    color: #E6EDF3;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: 0;
}

QCheckBox {
    color: #C9D1D9;
    font-size: 12px;
    spacing: 8px;
    margin-top: 2px;
}

QLineEdit#dim_input {
    background-color: #252A34;
    border: 1px solid #343B48;
    border-radius: 7px;
    color: #E6EDF3;
    font-size: 13px;
    min-height: 34px;
    padding: 0 6px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}

QLineEdit#dim_input:hover {
    border-color: #465062;
    background-color: #2B313D;
}

QLineEdit#dim_input:focus {
    border-color: #3B82F6;
}

QLineEdit#dim_input:disabled {
    background-color: #1C2028;
    border-color: #282D37;
    color: #9BA3AF;
}
"""
