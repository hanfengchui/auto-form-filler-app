"""
文件管理界面
支持分类上传和管理各种文件（证件照、身份证、学历证书、简历等）
"""

import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QScrollArea,
    QFileDialog, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon

from core.profile_manager import ProfileManager


class FileCard(QFrame):
    """文件卡片组件"""

    file_changed = pyqtSignal(str, str)  # (file_type, file_path)
    file_removed = pyqtSignal(str)  # file_type

    # 文件类型配置
    FILE_CONFIGS = {
        'avatar': {
            'title': '📷 证件照',
            'description': '白底或蓝底免冠照片',
            'accept': '图片文件 (*.jpg *.jpeg *.png)',
            'extensions': ['.jpg', '.jpeg', '.png']
        },
        'idCardFront': {
            'title': '🪪 身份证正面',
            'description': '人像面，清晰完整',
            'accept': '图片文件 (*.jpg *.jpeg *.png)',
            'extensions': ['.jpg', '.jpeg', '.png']
        },
        'idCardBack': {
            'title': '🪪 身份证背面',
            'description': '国徽面，清晰完整',
            'accept': '图片文件 (*.jpg *.jpeg *.png)',
            'extensions': ['.jpg', '.jpeg', '.png']
        },
        'diploma': {
            'title': '🎓 毕业证书',
            'description': '学历毕业证书照片',
            'accept': '图片或PDF (*.jpg *.jpeg *.png *.pdf)',
            'extensions': ['.jpg', '.jpeg', '.png', '.pdf']
        },
        'degreeCert': {
            'title': '📜 学位证书',
            'description': '学位证书照片',
            'accept': '图片或PDF (*.jpg *.jpeg *.png *.pdf)',
            'extensions': ['.jpg', '.jpeg', '.png', '.pdf']
        },
        'resume': {
            'title': '📄 个人简历',
            'description': 'PDF或Word格式简历',
            'accept': '文档文件 (*.pdf *.doc *.docx)',
            'extensions': ['.pdf', '.doc', '.docx']
        },
        'certificates': {
            'title': '📋 资格证书',
            'description': '专业资格证书',
            'accept': '图片或PDF (*.jpg *.jpeg *.png *.pdf)',
            'extensions': ['.jpg', '.jpeg', '.png', '.pdf']
        }
    }

    def __init__(self, file_type: str, parent=None):
        super().__init__(parent)
        self.file_type = file_type
        self.file_path = None
        self.config = self.FILE_CONFIGS.get(file_type, {
            'title': file_type,
            'description': '',
            'accept': '所有文件 (*.*)',
            'extensions': []
        })
        self.setup_ui()

    def setup_ui(self):
        """设置UI"""
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setProperty("class", "FileCard")
        self.setMinimumHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(8)

        # 标题
        title = QLabel(self.config['title'])
        title.setStyleSheet("font-size: 14px; font-weight: bold; color: #333;")
        layout.addWidget(title)

        # 描述
        desc = QLabel(self.config['description'])
        desc.setStyleSheet("font-size: 11px; color: #666;")
        layout.addWidget(desc)

        # 文件预览/状态区域
        self.preview_label = QLabel("点击上传")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                color: #888;
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 4px;
                background-color: white;
            }
        """)
        self.preview_label.setMinimumHeight(60)
        layout.addWidget(self.preview_label)

        # 按钮区域
        btn_layout = QHBoxLayout()

        self.upload_btn = QPushButton("📤 上传")
        self.upload_btn.setProperty("class", "primary")
        self.upload_btn.clicked.connect(self.upload_file)
        btn_layout.addWidget(self.upload_btn)

        self.remove_btn = QPushButton("🗑️ 删除")
        self.remove_btn.setProperty("class", "danger")
        self.remove_btn.clicked.connect(self.remove_file)
        self.remove_btn.setEnabled(False)
        btn_layout.addWidget(self.remove_btn)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def upload_file(self):
        """上传文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            f"选择{self.config['title']}",
            "",
            self.config['accept']
        )
        if file_path:
            self.set_file(file_path)
            self.file_changed.emit(self.file_type, file_path)

    def remove_file(self):
        """删除文件"""
        self.file_path = None
        self.preview_label.setText("点击上传")
        self.preview_label.setPixmap(QPixmap())
        self.remove_btn.setEnabled(False)
        self.setProperty("hasFile", False)
        self.style().unpolish(self)
        self.style().polish(self)
        self.file_removed.emit(self.file_type)

    def set_file(self, file_path: str):
        """设置文件"""
        self.file_path = file_path
        file_name = Path(file_path).name
        ext = Path(file_path).suffix.lower()

        # 如果是图片，显示缩略图
        if ext in ['.jpg', '.jpeg', '.png']:
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    100, 60,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled)
            else:
                self.preview_label.setText(f"✅ {file_name}")
        else:
            self.preview_label.setText(f"✅ {file_name}")

        self.remove_btn.setEnabled(True)
        self.setProperty("hasFile", True)
        self.style().unpolish(self)
        self.style().polish(self)


class FileManagerWidget(QWidget):
    """文件管理界面"""

    files_changed = pyqtSignal()  # 文件变化信号

    def __init__(self, profile_manager: ProfileManager, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager
        self.file_cards = {}
        self.setup_ui()
        # 不在这里调用 load_files()，等待 profile_manager.load() 完成后调用 refresh()

    def setup_ui(self):
        """设置UI"""
        # 创建滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        # Style is handled by QSS

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 10, 10, 10)

        # 标题
        title = QLabel("📁 文件管理")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)

        # 说明
        desc = QLabel("上传招聘所需的各类文件，支持图片和PDF格式")
        desc.setObjectName("SubtitleLabel")
        layout.addWidget(desc)

        # 文件卡片网格
        grid = QGridLayout()
        grid.setSpacing(15)

        file_types = ['avatar', 'idCardFront', 'idCardBack', 'diploma', 'degreeCert', 'resume', 'certificates']

        for i, file_type in enumerate(file_types):
            card = FileCard(file_type)
            card.file_changed.connect(self.on_file_changed)
            card.file_removed.connect(self.on_file_removed)
            self.file_cards[file_type] = card

            row = i // 2
            col = i % 2
            grid.addWidget(card, row, col)

        layout.addLayout(grid)
        layout.addStretch()

        scroll.setWidget(content)

        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def refresh(self):
        """刷新文件显示（在 profile_manager.load() 之后调用）"""
        self.load_files()

    def load_files(self):
        """从 ProfileManager 加载已有文件"""
        files = self.profile_manager.data.get('files', {})
        files_dir = self.profile_manager.files_dir

        for file_type, card in self.file_cards.items():
            file_value = files.get(file_type, '')
            # 跳过列表类型（如 certificates）
            if isinstance(file_value, list):
                continue
            if file_value:
                # 转换为绝对路径
                if not os.path.isabs(file_value):
                    file_path = os.path.join(str(files_dir), file_value)
                else:
                    file_path = file_value

                if os.path.exists(file_path):
                    card.set_file(file_path)
                else:
                    print(f"文件不存在: {file_path}")

    def on_file_changed(self, file_type: str, file_path: str):
        """文件变化处理"""
        # 复制文件到资料目录并更新配置
        try:
            saved_path = self.profile_manager.add_file(file_type, file_path)
            self.files_changed.emit()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存文件失败: {e}")

    def on_file_removed(self, file_type: str):
        """文件删除处理"""
        self.profile_manager.data['files'][file_type] = ''
        self.files_changed.emit()

    def get_files_summary(self) -> str:
        """获取文件汇总信息"""
        lines = []
        for file_type, card in self.file_cards.items():
            if card.file_path:
                lines.append(f"✅ {card.config['title']}: {Path(card.file_path).name}")
            else:
                lines.append(f"⬜ {card.config['title']}: 未上传")
        return '\n'.join(lines)