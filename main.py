#!/usr/bin/env python3
"""
AutoFormFiller - 自动填表客户端
主入口文件
"""

import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from app import AutoFormFillerApp


def main():
    # 启用高 DPI 支持
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)

    # 设置应用信息
    app.setApplicationName("AutoFormFiller")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("AutoFormFiller")

    # 设置默认字体（包含 Emoji 回退）
    font = QFont()
    font.setFamilies([
        "Microsoft YaHei",
        "Segoe UI",
        "Segoe UI Emoji",
        "Segoe UI Symbol",
    ])
    font.setPointSize(10)
    app.setFont(font)

    # 加载样式表
    style_path = os.path.join(os.path.dirname(__file__), 'resources', 'style.qss')
    if os.path.exists(style_path):
        with open(style_path, 'r', encoding='utf-8') as f:
            app.setStyleSheet(f.read())

    # 创建并显示主窗口
    window = AutoFormFillerApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
