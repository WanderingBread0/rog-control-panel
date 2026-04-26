#!/usr/bin/env python3
import sys
import subprocess
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QButtonGroup, QGroupBox, QMessageBox
)
from PyQt6.QtCore import Qt

STYLESHEET = """
QWidget {
    background-color: #1a1a1a;
    color: #e0e0e0;
    font-family: Arial, sans-serif;
    font-size: 13px;
}
QGroupBox {
    font-weight: bold;
    font-size: 10px;
    letter-spacing: 1.5px;
    color: #666;
    border: 1px solid #2e2e2e;
    border-radius: 8px;
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 4px;
}
QPushButton {
    background-color: #242424;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    padding: 9px 0px;
    color: #aaa;
    font-size: 13px;
    min-width: 90px;
}
QPushButton:checked {
    background-color: #c42b00;
    border-color: #ff3d00;
    color: #fff;
    font-weight: bold;
}
QPushButton:hover:!checked {
    background-color: #2e2e2e;
    border-color: #555;
    color: #fff;
}
QLabel#title {
    font-size: 17px;
    font-weight: bold;
    color: #ff3d00;
    letter-spacing: 3px;
}
QLabel#warning {
    color: #555;
    font-size: 11px;
}
"""

PLATFORM_PROFILES = {"Battery": "Quiet", "Balanced": "Balanced", "Performance": "Performance"}
CHARGE_LIMITS     = {"Battery": 80,      "Balanced": 90,         "Performance": 100}
ALL_ASUSCTL_PROFILES = ["Quiet", "Balanced", "Performance"]

FAN_CURVES = {
    "Silent": {
        "cpu": "30c:5%,40c:5%,50c:10%,60c:20%,65c:30%,70c:45%,75c:65%,80c:85%",
        "gpu": "30c:5%,40c:5%,50c:10%,60c:20%,65c:30%,70c:45%,75c:65%,80c:85%",
        "mid": "30c:5%,40c:5%,50c:10%,60c:20%,65c:30%,70c:45%,75c:65%,80c:85%",
    },
    "Performance": {
        "cpu": "30c:10%,40c:20%,50c:40%,60c:60%,65c:70%,70c:80%,75c:90%,80c:100%",
        "gpu": "30c:10%,40c:20%,50c:40%,60c:60%,65c:70%,70c:80%,75c:90%,80c:100%",
        "mid": "30c:10%,40c:20%,50c:40%,60c:60%,65c:70%,70c:80%,75c:90%,80c:100%",
    },
}


def run(cmd: list):
    subprocess.run(cmd, capture_output=True)


def query_platform_profile() -> str:
    try:
        out = subprocess.run(["asusctl", "profile", "get"], capture_output=True, text=True).stdout
        for p in ["Performance", "Balanced", "Quiet"]:
            if p in out:
                return p
    except Exception:
        pass
    return "Balanced"


def query_gpu_mode() -> str:
    try:
        return subprocess.run(["prime-select", "query"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return "on-demand"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ROG Control Panel")
        self.setFixedSize(460, 370)

        current_platform = query_platform_profile()
        self._gpu_mode = query_gpu_mode()

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 20)
        root.setSpacing(4)

        title = QLabel("ROG CONTROL PANEL")
        title.setObjectName("title")
        root.addWidget(title)

        root.addWidget(self._make_power_group(current_platform))
        root.addWidget(self._make_fan_group())
        root.addWidget(self._make_gpu_group())
        root.addStretch()

    def _make_power_group(self, current_platform: str) -> QGroupBox:
        group = QGroupBox("POWER PROFILE")
        layout = QHBoxLayout(group)
        layout.setSpacing(8)
        self._power_group = QButtonGroup(self)

        platform_to_idx = {"Quiet": 0, "Balanced": 1, "Performance": 2}
        for i, label in enumerate(["Battery", "Balanced", "Performance"]):
            btn = QPushButton(label)
            btn.setCheckable(True)
            layout.addWidget(btn)
            self._power_group.addButton(btn, i)

        self._power_group.button(platform_to_idx.get(current_platform, 1)).setChecked(True)
        self._power_group.idClicked.connect(self._apply_power)
        return group

    def _make_fan_group(self) -> QGroupBox:
        group = QGroupBox("FAN MODE")
        layout = QHBoxLayout(group)
        layout.setSpacing(8)
        self._fan_group = QButtonGroup(self)

        for i, label in enumerate(["Silent", "Auto", "Performance"]):
            btn = QPushButton(label)
            btn.setCheckable(True)
            layout.addWidget(btn)
            self._fan_group.addButton(btn, i)

        self._fan_group.button(1).setChecked(True)
        self._fan_group.idClicked.connect(self._apply_fan)
        return group

    def _make_gpu_group(self) -> QGroupBox:
        group = QGroupBox("GPU MODE")
        layout = QVBoxLayout(group)
        layout.setSpacing(6)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        self._gpu_group = QButtonGroup(self)

        for i, label in enumerate(["On-Demand", "NVIDIA Performance"]):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn_layout.addWidget(btn)
            self._gpu_group.addButton(btn, i)

        self._gpu_group.button(1 if self._gpu_mode == "nvidia" else 0).setChecked(True)
        self._gpu_group.idClicked.connect(self._apply_gpu)

        layout.addLayout(btn_layout)
        warning = QLabel("⚠  GPU switch takes effect after logout.")
        warning.setObjectName("warning")
        layout.addWidget(warning)
        return group

    def _apply_power(self, idx: int):
        modes = ["Battery", "Balanced", "Performance"]
        mode = modes[idx]
        run(["asusctl", "profile", "set", PLATFORM_PROFILES[mode]])
        run(["asusctl", "battery", "limit", str(CHARGE_LIMITS[mode])])

    def _apply_fan(self, idx: int):
        modes = ["Silent", "Auto", "Performance"]
        mode = modes[idx]

        if mode == "Auto":
            for profile in ALL_ASUSCTL_PROFILES:
                run(["asusctl", "fan-curve", "--mod-profile", profile, "--enable-fan-curves", "false"])
            return

        curves = FAN_CURVES[mode]
        for profile in ALL_ASUSCTL_PROFILES:
            run(["asusctl", "fan-curve", "--mod-profile", profile, "--enable-fan-curves", "true"])
            for fan, data in curves.items():
                run(["asusctl", "fan-curve", "--mod-profile", profile, "--fan", fan, "--data", data])

    def _apply_gpu(self, idx: int):
        targets = ["on-demand", "nvidia"]
        labels  = ["On-Demand", "NVIDIA Performance"]
        target  = targets[idx]

        if target == self._gpu_mode:
            return

        reply = QMessageBox.question(
            self,
            "Switch GPU Mode",
            f"Switch to {labels[idx]}?\n\nThis takes effect after logout.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )

        if reply == QMessageBox.StandardButton.Yes:
            result = subprocess.run(["pkexec", "prime-select", target], capture_output=True)
            if result.returncode == 0:
                self._gpu_mode = target
            else:
                QMessageBox.warning(self, "Error", "Failed to switch GPU mode.")
                self._gpu_group.button(0 if idx == 1 else 1).setChecked(True)
        else:
            self._gpu_group.button(0 if idx == 1 else 1).setChecked(True)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
