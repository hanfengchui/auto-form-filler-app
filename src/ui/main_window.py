from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QFrame, QSplitter, QTabWidget,
    QLabel, QLineEdit, QComboBox, QPushButton, QTextEdit, QMessageBox,
    QProgressBar, QToolBar
)

from ui.profile_editor import ProfileEditor
from ui.file_manager import FileManagerWidget
from core.profile_manager import ProfileManager
from core.form_filler_engine import FormFillerEngine, FillResult
from core.ai_service import ClaudeAIService
from browser.browser_service import BrowserService, get_browser_service


class FillWorker(QThread):
    """表单填写工作线程"""
    progress = pyqtSignal(str, str)  # (status, message)
    finished = pyqtSignal(dict)  # result

    def __init__(self, filler: FormFillerEngine):
        super().__init__()
        self.filler = filler

    def run(self):
        try:
            result = self.filler.fill_form(
                progress_callback=lambda s, m: self.progress.emit(s, m)
            )
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit({"success": False, "error": str(e)})


class FamilyFillWorker(QThread):
    """家庭成员表格填写工作线程"""
    progress = pyqtSignal(str, str)  # (status, message)
    finished = pyqtSignal(dict)  # result

    def __init__(self, filler: FormFillerEngine):
        super().__init__()
        self.filler = filler

    def run(self):
        try:
            result = self.filler.fill_family_table(
                progress_callback=lambda s, m: self.progress.emit(s, m)
            )
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit({"success": False, "error": str(e)})


class BrowserStartWorker(QThread):
    """浏览器启动工作线程"""
    finished = pyqtSignal(bool, str)  # (success, message)

    def __init__(self, browser_service: BrowserService, headless: bool = False):
        super().__init__()
        self.browser_service = browser_service
        self.headless = headless

    def run(self):
        try:
            print("[BrowserStartWorker] 开始启动浏览器...")
            self.browser_service.start(headless=self.headless)
            print("[BrowserStartWorker] 浏览器启动成功")
            self.finished.emit(True, "浏览器启动成功")
        except Exception as e:
            print(f"[BrowserStartWorker] 浏览器启动失败: {e}")
            import traceback
            traceback.print_exc()
            self.finished.emit(False, str(e))


class MainWindow(QWidget):
    """主窗口"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.profile_manager = ProfileManager()
        self.browser_service = get_browser_service()
        self.ai_service = ClaudeAIService()
        self.form_filler = None
        self.fill_worker = None
        self.family_fill_worker = None
        self.browser_worker = None
        self.browser_ready = False

        self.setup_ui()
        self.load_profile()

        # 使用 QTimer 延迟启动浏览器，确保 UI 先显示
        QTimer.singleShot(100, self.start_browser)
        self.browser_health_timer = QTimer(self)
        self.browser_health_timer.timeout.connect(self.check_browser_health)
        self.browser_health_timer.start(3000)

    def setup_ui(self):
        """设置 UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧面板：资料管理
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)

        # 右侧面板：浏览器视图
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)

        # 设置初始比例 3:7
        splitter.setSizes([380, 820])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

    def create_left_panel(self) -> QFrame:
        """创建左侧面板"""
        panel = QFrame()
        panel.setObjectName("LeftPanel")
        panel.setMinimumWidth(350)
        panel.setMaximumWidth(480)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # 标题
        title = QLabel("📋 个人资料管理")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)

        # Tab 切换
        self.profile_tabs = QTabWidget()

        # 基本信息 Tab
        self.profile_editor = ProfileEditor(self.profile_manager)
        self.profile_editor.custom_changed.connect(self.on_custom_changed)
        self.profile_tabs.addTab(self.profile_editor, "👤 基本信息")

        # 文件管理 Tab
        self.file_manager = FileManagerWidget(self.profile_manager)
        self.file_manager.files_changed.connect(self.on_files_changed)
        self.profile_tabs.addTab(self.file_manager, "📁 文件管理")

        # AI 设置 Tab
        ai_tab = self.create_ai_settings_tab()
        self.profile_tabs.addTab(ai_tab, "🤖 AI 设置")

        layout.addWidget(self.profile_tabs, 1)

        # 保存按钮
        save_btn = QPushButton("💾 保存资料")
        save_btn.setProperty("class", "success")
        save_btn.clicked.connect(self.save_profile)
        layout.addWidget(save_btn)

        return panel

    def create_ai_settings_tab(self) -> QWidget:
        """创建 AI 设置 Tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 15, 10, 10)

        # AI 状态
        status_frame = QFrame()
        status_frame.setObjectName("StatusFrame")
        status_layout = QVBoxLayout(status_frame)

        self.ai_status_label = QLabel("🔴 AI 服务未配置")
        self.ai_status_label.setStyleSheet("font-size: 14px; font-weight: bold;") # Keep font size/weight overrides
        status_layout.addWidget(self.ai_status_label)

        ai_desc = QLabel("配置 API URL 和 Key 后可启用智能字段识别\n支持官方 API 和第三方代理服务")
        ai_desc.setObjectName("SubtitleLabel")
        status_layout.addWidget(ai_desc)

        layout.addWidget(status_frame)

        # Settings Form
        form_layout = QVBoxLayout()
        form_layout.setSpacing(5)

        # API URL 输入
        url_label = QLabel("API URL (可选，默认使用官方地址):")
        form_layout.addWidget(url_label)

        self.api_url_input = QLineEdit()
        self.api_url_input.setPlaceholderText("https://api.anthropic.com/v1/messages")
        self.api_url_input.setText(self.ai_service.api_url)
        form_layout.addWidget(self.api_url_input)

        # API Key 输入
        key_label = QLabel("API Key:")
        form_layout.addWidget(key_label)

        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("sk-ant-api... 或第三方代理的 Key")
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addWidget(self.api_key_input)

        # 模型选择
        model_label = QLabel("模型 (可选):")
        form_layout.addWidget(model_label)

        self.model_input = QComboBox()
        self.model_input.setEditable(True)
        self.model_input.addItems([
            "claude-sonnet-4-5-20251101",   # Sonnet 4.5 (最新)
            "claude-opus-4-5-20251101",     # Opus 4.5 (最新)
            "claude-haiku-4-5-20251101",    # Haiku 4.5 (最新)
            "claude-sonnet-4-20250514",     # Sonnet 4
            "claude-opus-4-20250514",       # Opus 4
            "claude-3-7-sonnet-20250219",
            "claude-3-5-sonnet-20241022",
            "claude-3-5-haiku-20241022",
        ])
        self.model_input.setCurrentText(self.ai_service.model)
        form_layout.addWidget(self.model_input)

        layout.addLayout(form_layout)

        # 加载已保存的 API Key（如果有）
        if self.ai_service.api_key:
            self.api_key_input.setText(self.ai_service.api_key)

        # 按钮区域
        btn_layout = QHBoxLayout()

        # 测试连接按钮
        self.test_conn_btn = QPushButton("🔌 测试连接")
        self.test_conn_btn.clicked.connect(self.test_ai_connection)
        btn_layout.addWidget(self.test_conn_btn)

        # 保存配置按钮
        save_config_btn = QPushButton("💾 保存配置")
        save_config_btn.setProperty("class", "success")
        save_config_btn.clicked.connect(self.save_api_config)
        btn_layout.addWidget(save_config_btn)

        layout.addLayout(btn_layout)

        # AI 功能区
        func_frame = QFrame()
        func_frame.setObjectName("FuncFrame")
        func_layout = QVBoxLayout(func_frame)

        func_label = QLabel("AI 功能:")
        func_label.setStyleSheet("font-weight: bold;")
        func_layout.addWidget(func_label)

        self.ai_auto_match = QPushButton("🔍 AI 智能识别字段")
        self.ai_auto_match.setEnabled(False)
        self.ai_auto_match.setProperty("class", "primary")
        self.ai_auto_match.clicked.connect(self.run_ai_analysis)
        func_layout.addWidget(self.ai_auto_match)

        layout.addWidget(func_frame)

        layout.addStretch()

        # 检查现有 API Key
        self.check_ai_status()

        return widget

    def create_right_panel(self) -> QFrame:
        """创建右侧面板"""
        panel = QFrame()
        panel.setObjectName("RightPanel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 工具栏
        toolbar = self.create_toolbar()
        layout.addWidget(toolbar)

        # 浏览器状态提示
        self.browser_status = QLabel("🔄 正在启动浏览器...")
        self.browser_status.setStyleSheet("background-color: #fff3cd; color: #856404; padding: 10px;")
        layout.addWidget(self.browser_status)

        # 浏览器占位区域（Playwright 使用独立窗口）
        browser_placeholder = QFrame()
        browser_placeholder.setObjectName("BrowserPlaceholder")

        placeholder_layout = QVBoxLayout(browser_placeholder)
        placeholder_label = QLabel("🌐 浏览器窗口已在独立窗口打开\n\n请在浏览器中打开目标网站并登录")
        placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder_label.setStyleSheet("color: #666; font-size: 14px;")
        placeholder_layout.addWidget(placeholder_label)
        layout.addWidget(browser_placeholder, 1)

        # 底部控制栏
        bottom_bar = self.create_bottom_bar()
        layout.addWidget(bottom_bar)

        # 日志面板
        self.log_panel = self.create_log_panel()
        layout.addWidget(self.log_panel)

        return panel

    def create_toolbar(self) -> QToolBar:
        """创建工具栏"""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        # Style is handled by QSS

        # 后退按钮
        back_action = QAction("◀", self)
        back_action.setToolTip("后退")
        back_action.triggered.connect(self.browser_back)
        toolbar.addAction(back_action)

        # 前进按钮
        forward_action = QAction("▶", self)
        forward_action.setToolTip("前进")
        forward_action.triggered.connect(self.browser_forward)
        toolbar.addAction(forward_action)

        # 刷新按钮
        refresh_action = QAction("🔄", self)
        refresh_action.setToolTip("刷新")
        refresh_action.triggered.connect(self.browser_reload)
        toolbar.addAction(refresh_action)

        restart_action = QAction("♻", self)
        restart_action.setToolTip("重启浏览器")
        restart_action.triggered.connect(self.restart_browser)
        toolbar.addAction(restart_action)

        toolbar.addSeparator()

        # 地址栏
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("输入网址，如 zhaopin.com, boss.com...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        toolbar.addWidget(self.url_bar)

        # 前往按钮
        go_action = QAction("前往", self)
        go_action.triggered.connect(self.navigate_to_url)
        toolbar.addAction(go_action)

        toolbar.addSeparator()

        # 常用网站下拉
        self.site_combo = QComboBox()
        self.site_combo.addItems([
            "-- 常用招聘网站 --",
            "智联招聘 (zhaopin.com)",
            "前程无忧 (51job.com)",
            "BOSS直聘 (zhipin.com)",
            "拉勾网 (lagou.com)",
            "猎聘网 (liepin.com)"
        ])
        self.site_combo.currentIndexChanged.connect(self.on_site_selected)
        toolbar.addWidget(self.site_combo)

        toolbar.addSeparator()

        # 标签页选择器
        tab_label = QLabel(" 标签页: ")
        tab_label.setStyleSheet("color: #666;")
        toolbar.addWidget(tab_label)

        self.tab_combo = QComboBox()
        self.tab_combo.setMinimumWidth(200)
        self.tab_combo.currentIndexChanged.connect(self.on_tab_selected)
        toolbar.addWidget(self.tab_combo)

        # 刷新标签页列表按钮
        refresh_tabs_action = QAction("🔃", self)
        refresh_tabs_action.setToolTip("刷新标签页列表")
        refresh_tabs_action.triggered.connect(self.refresh_tab_list)
        toolbar.addAction(refresh_tabs_action)

        return toolbar

    def create_bottom_bar(self) -> QFrame:
        """创建底部控制栏"""
        bar = QFrame()
        bar.setStyleSheet("background-color: #fff; border-top: 1px solid #ddd; padding: 10px;")

        layout = QHBoxLayout(bar)
        layout.setSpacing(10)

        # 状态标签
        self.status_label = QLabel("就绪")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(200)
        layout.addWidget(self.progress_bar)

        # 分析按钮
        self.analyze_btn = QPushButton("🔍 分析页面")
        self.analyze_btn.clicked.connect(self.analyze_page)
        self.analyze_btn.setEnabled(False)
        layout.addWidget(self.analyze_btn)

        # 填充家庭成员按钮
        self.fill_family_btn = QPushButton("👨‍👩‍👧 填充家庭成员")
        self.fill_family_btn.clicked.connect(self.fill_family_table)
        self.fill_family_btn.setEnabled(False)
        layout.addWidget(self.fill_family_btn)

        # 一键填写按钮
        self.fill_btn = QPushButton("一键填写")
        icon_path = Path(__file__).resolve().parents[2] / "resources" / "icons" / "rocket.svg"
        if icon_path.exists():
            self.fill_btn.setIcon(QIcon(str(icon_path)))
            self.fill_btn.setIconSize(QSize(16, 16))
        self.fill_btn.setProperty("class", "primary")
        self.fill_btn.clicked.connect(self.start_fill)
        self.fill_btn.setEnabled(False)
        layout.addWidget(self.fill_btn)

        return bar

    def create_log_panel(self) -> QFrame:
        """创建日志面板"""
        panel = QFrame()
        panel.setObjectName("LogPanel")
        panel.setMaximumHeight(180)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 5, 10, 5)

        # 标题栏
        header = QHBoxLayout()
        title = QLabel("📋 操作日志")
        title.setStyleSheet("color: #fff; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()

        clear_btn = QPushButton("清空")
        clear_btn.setStyleSheet("color: #aaa; border: none; background: transparent; padding: 2px 8px;")
        clear_btn.clicked.connect(lambda: self.log_text.clear())
        header.addWidget(clear_btn)

        layout.addLayout(header)

        # 日志文本
        self.log_text = QTextEdit()
        self.log_text.setObjectName("LogText")
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

        return panel

    # ==================== 浏览器操作 ====================

    def set_browser_ready_state(self, ready: bool, message: str, style: str):
        """更新浏览器就绪状态和 UI"""
        self.browser_ready = ready
        self.browser_status.setText(message)
        self.browser_status.setStyleSheet(style)
        self.fill_btn.setEnabled(ready)
        self.analyze_btn.setEnabled(ready)
        self.fill_family_btn.setEnabled(ready)

    def on_browser_lost(self):
        """处理浏览器被关闭的情况"""
        self.set_browser_ready_state(
            False,
            "⚠️ 浏览器已关闭，请点击“重启浏览器”重新打开",
            "background-color: #fff3cd; color: #856404; padding: 10px;"
        )
        self.log("⚠️ 浏览器窗口已关闭")

    def check_browser_health(self):
        """定时检测浏览器是否仍可用"""
        if self.browser_ready and not self.browser_service.is_alive():
            self.on_browser_lost()

    def ensure_browser_ready(self, notify: bool = True) -> bool:
        """确保浏览器处于可用状态"""
        if self.browser_ready and self.browser_service.is_alive():
            return True
        if self.browser_ready:
            self.on_browser_lost()
        if notify:
            QMessageBox.warning(self, "提示", "浏览器未就绪，请点击“重启浏览器”重新打开")
        return False

    def start_browser(self):
        """启动浏览器"""
        self.log("🔄 正在启动 Playwright 浏览器...")
        self.set_browser_ready_state(
            False,
            "🔄 正在启动浏览器...",
            "background-color: #fff3cd; color: #856404; padding: 10px;"
        )
        self.browser_worker = BrowserStartWorker(self.browser_service, headless=False)
        self.browser_worker.finished.connect(self.on_browser_started)
        self.browser_worker.start()

    def restart_browser(self):
        """重启浏览器"""
        if self.browser_worker and self.browser_worker.isRunning():
            return
        self.log("🔄 正在重启浏览器...")
        self.set_browser_ready_state(
            False,
            "🔄 正在重启浏览器...",
            "background-color: #fff3cd; color: #856404; padding: 10px;"
        )
        try:
            self.browser_service.stop()
        except Exception as e:
            self.log(f"⚠️ 停止浏览器时发生错误: {e}")
        self.start_browser()

    def on_browser_started(self, success: bool, message: str):
        """浏览器启动完成"""
        if success:
            self.set_browser_ready_state(
                True,
                "✅ 浏览器已就绪 - 请在浏览器窗口中打开目标网站",
                "background-color: #d4edda; color: #155724; padding: 10px;"
            )
            self.log("✅ 浏览器启动成功")

            # 使用 QTimer 延迟导航，避免阻塞 UI
            QTimer.singleShot(500, self._navigate_to_default_page)
        else:
            self.set_browser_ready_state(
                False,
                f"❌ 浏览器启动失败: {message}",
                "background-color: #f8d7da; color: #721c24; padding: 10px;"
            )
            self.log(f"❌ 浏览器启动失败: {message}")

    def _navigate_to_default_page(self):
        """导航到默认页面"""
        try:
            self.browser_service.navigate("https://www.baidu.com")
            self.url_bar.setText("https://www.baidu.com")
            # 刷新标签页列表
            QTimer.singleShot(500, self.refresh_tab_list)
        except Exception as e:
            self.log(f"❌ 导航失败: {e}")

    def navigate_to_url(self):
        """导航到输入的 URL"""
        if not self.ensure_browser_ready():
            return

        url = self.url_bar.text().strip()
        if not url:
            return

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        self.log(f"🌐 导航到: {url}")
        try:
            actual_url = self.browser_service.navigate(url)
            self.url_bar.setText(actual_url)
        except Exception as e:
            self.log(f"❌ 导航失败: {e}")

    def browser_back(self):
        """后退"""
        if self.ensure_browser_ready(False):
            self.browser_service.go_back()

    def browser_forward(self):
        """前进"""
        if self.ensure_browser_ready(False):
            self.browser_service.go_forward()

    def browser_reload(self):
        """刷新"""
        if self.ensure_browser_ready(False):
            self.browser_service.reload()

    def on_site_selected(self, index: int):
        """选择常用网站"""
        sites = {
            1: "https://www.zhaopin.com",
            2: "https://www.51job.com",
            3: "https://www.zhipin.com",
            4: "https://www.lagou.com",
            5: "https://www.liepin.com"
        }
        if index in sites:
            self.url_bar.setText(sites[index])
            self.navigate_to_url()

    def refresh_tab_list(self):
        """刷新标签页列表"""
        if not self.ensure_browser_ready(False):
            return

        try:
            pages = self.browser_service.get_all_pages()
            self.tab_combo.blockSignals(True)  # 暂时阻止信号
            self.tab_combo.clear()

            if not pages:
                self.tab_combo.addItem("无标签页")
            else:
                for page in pages:
                    # 截断过长的标题
                    title = page.get('title', '') or '(无标题)'
                    if len(title) > 30:
                        title = title[:27] + '...'
                    url = page.get('url', '')
                    if len(url) > 40:
                        url = url[:37] + '...'

                    display_text = f"{title} - {url}"
                    if page.get('is_current'):
                        display_text = f"● {display_text}"

                    self.tab_combo.addItem(display_text, page.get('index'))

                # 选中当前活动的标签页
                for i, page in enumerate(pages):
                    if page.get('is_current'):
                        self.tab_combo.setCurrentIndex(i)
                        break

            self.tab_combo.blockSignals(False)
            self.log(f"📑 检测到 {len(pages)} 个标签页")

        except Exception as e:
            self.log(f"❌ 刷新标签页列表失败: {e}")
            self.tab_combo.blockSignals(False)

    def on_tab_selected(self, index: int):
        """选择标签页"""
        if index < 0 or not self.ensure_browser_ready(False):
            return

        try:
            page_index = self.tab_combo.itemData(index)
            if page_index is not None:
                success = self.browser_service.switch_to_page(page_index)
                if success:
                    # 更新地址栏
                    current_url = self.browser_service.get_url()
                    self.url_bar.setText(current_url)
                    self.log(f"📑 已切换到标签页 {index + 1}")
                else:
                    self.log(f"❌ 切换标签页失败")
        except Exception as e:
            self.log(f"❌ 切换标签页失败: {e}")

    # ==================== 资料操作 ====================

    def load_profile(self):
        """加载用户资料"""
        try:
            self.profile_manager.load()
            self.profile_editor.refresh()
            self.file_manager.refresh()
            self.log("✅ 资料加载成功")
        except FileNotFoundError:
            self.log("ℹ️ 未找到资料文件，请填写个人信息")
        except Exception as e:
            self.log(f"❌ 加载资料失败: {e}")

    def save_profile(self):
        """保存用户资料"""
        try:
            self.profile_editor.save_to_manager()
            self.profile_manager.save()
            self.log("✅ 资料保存成功")
            QMessageBox.information(self, "成功", "资料已保存")
        except Exception as e:
            self.log(f"❌ 保存失败: {e}")
            QMessageBox.warning(self, "错误", f"保存失败: {e}")

    def on_files_changed(self):
        """文件变化处理"""
        self.profile_manager.save()
        self.log("📎 文件配置已更新")

    def on_custom_changed(self):
        """自定义资料变化处理"""
        self.profile_editor.save_custom_fields()
        self.profile_manager.save()
        self.log("✨ 自定义资料已更新")

    # ==================== AI 功能 ====================

    def check_ai_status(self):
        """检查 AI 服务状态"""
        if self.ai_service.is_available():
            self.ai_status_label.setText("🟢 AI 服务已启用")
            self.ai_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #28a745;")
            self.ai_auto_match.setEnabled(True)
        else:
            self.ai_status_label.setText("🔴 AI 服务未配置")
            self.ai_status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #dc3545;")
            self.ai_auto_match.setEnabled(False)

    def save_api_config(self):
        """保存 API 配置"""
        api_url = self.api_url_input.text().strip()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.currentText().strip()

        if not api_key:
            QMessageBox.warning(self, "提示", "请输入 API Key")
            return

        # 使用 configure 方法保存配置（会自动持久化到文件）
        self.ai_service.configure(
            api_key=api_key,
            api_url=api_url if api_url else None,
            model=model if model else None,
            save=True
        )

        self.check_ai_status()
        self.log(f"✅ AI 配置已保存")
        self.log(f"   URL: {self.ai_service.api_url}")
        self.log(f"   Model: {self.ai_service.model}")
        QMessageBox.information(self, "成功", "AI 配置已保存")

    def test_ai_connection(self):
        """测试 AI 连接"""
        api_url = self.api_url_input.text().strip()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.currentText().strip()

        if not api_key:
            QMessageBox.warning(self, "提示", "请输入 API Key")
            return

        self.log("🔌 正在测试 AI 连接...")
        self.log(f"   URL: {api_url or '默认官方地址'}")
        self.log(f"   Model: {model or '默认模型'}")
        self.test_conn_btn.setEnabled(False)
        self.test_conn_btn.setText("测试中...")

        # 创建临时服务进行测试
        test_service = ClaudeAIService(
            api_key=api_key,
            api_url=api_url if api_url else None,
            model=model if model else None
        )

        result = test_service.test_connection()

        self.test_conn_btn.setEnabled(True)
        self.test_conn_btn.setText("🔌 测试连接")

        if result.get("success"):
            self.log(f"✅ 连接成功: {result.get('message', '')}")
            QMessageBox.information(self, "测试成功", f"连接成功！\n{result.get('message', '')}")
        else:
            error_msg = result.get('message', '未知错误')
            detail = result.get('detail', '')
            url_used = result.get('url', test_service.api_url)

            self.log(f"❌ 连接失败: {error_msg}")
            self.log(f"   请求URL: {url_used}")
            if detail:
                self.log(f"   详情: {detail[:200]}...")

            msg = f"连接失败！\n\n错误: {error_msg}\n请求URL: {url_used}"
            if detail:
                msg += f"\n\n详情: {detail[:300]}"
            QMessageBox.warning(self, "测试失败", msg)

    def run_ai_analysis(self):
        """运行 AI 分析"""
        if not self.ensure_browser_ready():
            return

        self.log("🤖 正在进行 AI 智能分析...")
        try:
            fields = self.browser_service.get_form_fields()
            page_html = self.browser_service.get_page_html()

            # 传入用户资料数据，支持自定义字段匹配
            profile_data = self.profile_manager.data
            result = self.ai_service.analyze_form_fields(page_html, fields, profile_data)

            if 'error' in result:
                self.log(f"❌ AI 分析失败: {result['error']}")
            else:
                mappings = result.get('field_mappings', {})
                suggestions = result.get('suggestions', [])

                self.log(f"✅ AI 分析完成，识别 {len(mappings)} 个字段")
                for suggestion in suggestions:
                    self.log(f"💡 {suggestion}")

        except Exception as e:
            self.log(f"❌ AI 分析出错: {e}")

    # ==================== 表单填写 ====================

    def analyze_page(self):
        """分析当前页面"""
        if not self.ensure_browser_ready():
            return

        self.log("🔍 正在分析页面...")
        try:
            # 传入 AI 服务以支持智能匹配
            ai_svc = self.ai_service if self.ai_service.is_available() else None
            self.form_filler = FormFillerEngine(self.profile_manager, self.browser_service, ai_service=ai_svc)
            analysis = self.form_filler.analyze_page()

            self.log(f"📊 页面分析结果:")
            self.log(f"   - 总字段数: {analysis['total_fields']}")
            self.log(f"   - 文本框: {len(analysis['text_fields'])}")
            self.log(f"   - 下拉框: {len(analysis['select_fields'])}")
            self.log(f"   - 文件上传: {len(analysis['file_fields'])}")
            self.log(f"   - 已匹配: {len(analysis['matched_fields'])}")
            self.log(f"   - 未匹配: {len(analysis['unmatched_fields'])}")

            # 显示 AI 匹配的字段
            ai_matched = [f for f in analysis['matched_fields'] if f.get('ai_matched')]
            if ai_matched:
                self.log(f"   - AI智能匹配: {len(ai_matched)} 个")

        except Exception as e:
            self.log(f"❌ 分析失败: {e}")

    def start_fill(self):
        """开始填写表单"""
        if not self.ensure_browser_ready():
            return

        # 检查资料是否完整
        if not self.profile_manager.is_valid():
            QMessageBox.warning(self, "提示", "请先填写必要的个人信息（姓名、手机号）")
            return

        current_url = self.browser_service.get_url()
        if not current_url or current_url == 'about:blank':
            QMessageBox.warning(self, "提示", "请先在浏览器中打开要填写的网页")
            return

        self.log(f"🚀 开始填写: {current_url}")
        self.fill_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.status_label.setText("正在填写...")

        # 创建填写器并启动工作线程（传入 AI 服务）
        ai_svc = self.ai_service if self.ai_service.is_available() else None
        self.form_filler = FormFillerEngine(self.profile_manager, self.browser_service, ai_service=ai_svc)
        self.fill_worker = FillWorker(self.form_filler)
        self.fill_worker.progress.connect(self.on_fill_progress)
        self.fill_worker.finished.connect(self.on_fill_finished)
        self.fill_worker.start()

    def on_fill_progress(self, status: str, message: str):
        """填写进度回调"""
        self.log(message)

    def on_fill_finished(self, result: dict):
        """填写完成回调"""
        self.fill_btn.setEnabled(True)
        self.analyze_btn.setEnabled(True)
        self.fill_family_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        fill_result = FillResult(result)

        if fill_result.success:
            self.status_label.setText(
                f"完成: 填写 {fill_result.filled} 项, 上传 {fill_result.uploaded} 个文件"
            )
            self.log("=" * 50)
            self.log(fill_result.get_summary())
            self.log("=" * 50)
        else:
            self.status_label.setText("填写失败")
            self.log(f"❌ 填写失败: {fill_result.error}")

    def fill_family_table(self):
        """填充家庭成员/社会关系表格"""
        if not self.ensure_browser_ready():
            return

        # 检查是否有家庭成员数据
        family_data = self.profile_manager.data.get('family', [])
        if not family_data:
            QMessageBox.warning(self, "提示", "未配置家庭成员数据，请先在资料管理中添加家庭成员信息")
            return

        current_url = self.browser_service.get_url()
        if not current_url or current_url == 'about:blank':
            QMessageBox.warning(self, "提示", "请先在浏览器中打开要填写的网页")
            return

        self.log(f"👨‍👩‍👧 开始填充家庭成员表格...")
        self.log(f"   共 {len(family_data)} 条家庭成员记录")

        self.fill_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)
        self.fill_family_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.status_label.setText("正在填充家庭成员...")

        # 创建填写器
        ai_svc = self.ai_service if self.ai_service.is_available() else None
        self.form_filler = FormFillerEngine(self.profile_manager, self.browser_service, ai_service=ai_svc)

        # 在后台线程执行填充
        self.family_fill_worker = FamilyFillWorker(self.form_filler)
        self.family_fill_worker.progress.connect(self.on_fill_progress)
        self.family_fill_worker.finished.connect(self.on_family_fill_finished)
        self.family_fill_worker.start()

    def on_family_fill_finished(self, result: dict):
        """家庭成员填充完成回调"""
        self.fill_btn.setEnabled(True)
        self.analyze_btn.setEnabled(True)
        self.fill_family_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        if result.get('success'):
            rows_filled = result.get('rows_filled', 0)
            total = len(self.profile_manager.data.get('family', []))
            self.status_label.setText(f"完成: 填充 {rows_filled}/{total} 条家庭成员记录")
            self.log("=" * 50)
            self.log(f"✅ 家庭成员表格填充完成")
            self.log(f"   成功填充: {rows_filled} 条")
            self.log(f"   添加行数: {result.get('rows_added', 0)}")
            self.log(f"   失败: {result.get('failed', 0)} 条")
            self.log("=" * 50)
        else:
            self.status_label.setText("填充失败")
            self.log(f"❌ 家庭成员填充失败: {result.get('error', '未知错误')}")

    # ==================== 日志 ====================

    def log(self, message: str):
        """添加日志"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")

    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止浏览器服务
        if self.browser_service:
            self.browser_service.stop()
        event.accept()
