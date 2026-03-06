import sys
import os
import signal
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QPainter, QColor
from PyQt6.QtCore import QTimer, QFileSystemWatcher

STATUS_FILE = "/tmp/whisperx_status"

class WhisperXTray(QSystemTrayIcon):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setToolTip("WhisperX Status")
        
        # Create context menu
        self.menu = QMenu()
        
        # Models submenu
        models_menu = self.menu.addMenu("Modelos")
        from PyQt6.QtGui import QActionGroup, QAction
        import json
        
        self.CONFIG_FILE = "/tmp/whisperx_config"
        
        # Load current config
        self.config = {"model": "base", "compute_type": "float16"}
        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, "r") as f:
                    self.config = json.load(f)
            except: pass

        # Models Actions
        self.model_group = QActionGroup(self)
        models = [
            ("Tiny", "tiny"), 
            ("Base", "base"), 
            ("Small", "small"),
            ("Medium", "medium"),
            ("Large-V3", "large-v3")
        ]
        for name, m_id in models:
            action = QAction(name, self, checkable=True)
            action.setData(m_id)
            if m_id == self.config.get("model"):
                action.setChecked(True)
            action.triggered.connect(self.on_model_selected)
            self.model_group.addAction(action)
            models_menu.addAction(action)

        # Modes submenu
        modes_menu = self.menu.addMenu("Modo de Uso")
        self.mode_group = QActionGroup(self)
        modes = [
            ("⚡ Ultrafast (Tiny + int8)", "ultrafast"),
            ("⚖️ Balanced (Base + fp16)", "balanced"),
            ("🎯 Accurate (Small + fp16)", "accurate"),
            ("🎬 High-Res (Medium + fp16)", "highres"),
            ("🏆 Studio (Large-V3 + fp16)", "studio")
        ]
        
        # Determine current mode preset
        current_mode = "manual"
        m = self.config.get("model")
        c = self.config.get("compute_type")
        if m == "tiny" and c == "int8": current_mode = "ultrafast"
        elif m == "base" and c == "float16": current_mode = "balanced"
        elif m == "small" and c == "float16": current_mode = "accurate"
        elif m == "medium" and c == "float16": current_mode = "highres"
        elif m == "large-v3" and c == "float16": current_mode = "studio"

        for name, m_id in modes:
            action = QAction(name, self, checkable=True)
            action.setData(m_id)
            if m_id == current_mode:
                action.setChecked(True)
            action.triggered.connect(self.on_mode_selected)
            self.mode_group.addAction(action)
            modes_menu.addAction(action)

        self.menu.addSeparator()
        exit_action = self.menu.addAction("Salir")
        exit_action.triggered.connect(self.app.quit)
        self.setContextMenu(self.menu)

        # Connect activation signal (clicks)
        self.activated.connect(self.on_activated)
        
        # Initial state
        self.update_icon("idle")
        self.show()
        
        # Watcher for status file
        if not os.path.exists(STATUS_FILE):
            with open(STATUS_FILE, "w") as f:
                f.write("idle")
        
        self.watcher = QFileSystemWatcher([STATUS_FILE])
        self.watcher.fileChanged.connect(self.on_status_changed)
        
        # Reset timer for 'done' state
        self.reset_timer = QTimer()
        self.reset_timer.setSingleShot(True)
        self.reset_timer.timeout.connect(lambda: self.update_icon("idle"))

    def write_config(self):
        import json
        with open(self.CONFIG_FILE, "w") as f:
            json.dump(self.config, f)

    def on_model_selected(self):
        action = self.sender()
        self.config["model"] = action.data()
        self.write_config()
        # Uncheck modes since we are doing manual override
        for a in self.mode_group.actions(): a.setChecked(False)

    def on_mode_selected(self):
        action = self.sender()
        mode = action.data()
        if mode == "ultrafast":
            self.config.update({"model": "tiny", "compute_type": "int8"})
        elif mode == "balanced":
            self.config.update({"model": "base", "compute_type": "float16"})
        elif mode == "accurate":
            self.config.update({"model": "small", "compute_type": "float16"})
        elif mode == "highres":
            self.config.update({"model": "medium", "compute_type": "float16"})
        elif mode == "studio":
            self.config.update({"model": "large-v3", "compute_type": "float16"})
        
        self.write_config()
        
        # Update model checkmarks to match
        for a in self.model_group.actions():
            if a.data() == self.config["model"]:
                a.setChecked(True)

    def on_activated(self, reason):
        # Trigger recording on left click only
        import subprocess
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            script_dir = os.path.dirname(os.path.realpath(__file__))
            script_path = os.path.join(script_dir, "whisperx-unified.sh")
            subprocess.Popen(["bash", script_path, "balanced"])

    def create_circle_icon(self, color_name):
        from PyQt6.QtGui import QPixmap
        # Create a 64x64 pixmap with a colored circle
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(0, 0, 0, 0)) # Transparent
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        color = QColor(color_name)
        painter.setBrush(color)
        painter.setPen(QColor(0, 0, 0)) # Black border
        painter.drawEllipse(2, 2, 60, 60)
        painter.end()
        
        return QIcon(pixmap)

    def update_icon(self, state):
        if state == "recording":
            self.setIcon(self.create_circle_icon("red"))
            self.setToolTip("WhisperX: Grabando...")
        elif state == "processing":
            self.setIcon(self.create_circle_icon("blue"))
            self.setToolTip("WhisperX: Procesando...")
        elif state == "done":
            self.setIcon(self.create_circle_icon("green"))
            self.setToolTip("WhisperX: ¡Listo!")
            self.reset_timer.start(3000) # Reset to idle after 3 seconds
        else: # idle
            self.setIcon(self.create_circle_icon("gray"))
            self.setToolTip("WhisperX: Inactivo")

    def on_status_changed(self, path):
        try:
            with open(STATUS_FILE, "r") as f:
                state = f.read().strip()
                self.update_icon(state)
        except Exception:
            pass

if __name__ == "__main__":
    # Handle Ctrl+C
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    tray = WhisperXTray(app)
    sys.exit(app.exec())
