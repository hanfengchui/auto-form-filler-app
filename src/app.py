"""
AutoFormFiller 主应用类
"""

from PyQt6.QtWidgets import QMainWindow
from ui.main_window import MainWindow


class AutoFormFillerApp(QMainWindow):
    """主应用窗口"""

    def __init__(self):
        super().__init__()
        self.main_window = MainWindow(self)
        self.setCentralWidget(self.main_window)
        self.setup_window()

    def setup_window(self):
        """设置窗口属性"""
        self.setWindowTitle("AutoFormFiller - 自动填表助手")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        # 居中显示
        screen = self.screen().availableGeometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
