"""
个人资料编辑器 UI
提供友好的表单界面编辑个人信息
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDateEdit, QTextEdit,
    QGroupBox, QScrollArea, QLabel, QPushButton,
    QDialog, QDialogButtonBox, QRadioButton, QButtonGroup,
    QFileDialog, QMessageBox, QFrame
)
from PyQt6.QtCore import QDate, pyqtSignal
import os

from core.profile_manager import ProfileManager


class FamilyMemberDialog(QDialog):
    """添加/编辑家庭成员对话框"""

    def __init__(self, parent=None, member_data: dict = None):
        super().__init__(parent)
        self.setWindowTitle("编辑家庭成员" if member_data else "添加家庭成员")
        self.setMinimumWidth(400)
        self.member_data = member_data or {}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # 称谓/关系
        self.relation_combo = QComboBox()
        self.relation_combo.setEditable(True)
        self.relation_combo.addItems([
            "", "父亲", "母亲", "配偶", "儿子", "女儿",
            "兄弟", "姐妹", "祖父", "祖母", "外祖父", "外祖母"
        ])
        self.relation_combo.setCurrentText(self.member_data.get('relation', ''))
        form_layout.addRow("称谓/关系 *", self.relation_combo)

        # 姓名
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("家庭成员姓名")
        self.name_input.setText(self.member_data.get('name', ''))
        form_layout.addRow("姓名 *", self.name_input)

        # 年龄
        self.age_input = QLineEdit()
        self.age_input.setPlaceholderText("如：45")
        self.age_input.setMaxLength(3)
        self.age_input.setText(self.member_data.get('age', ''))
        form_layout.addRow("年龄", self.age_input)

        # 政治面貌
        self.political_combo = QComboBox()
        self.political_combo.addItems([
            "", "群众", "共青团员", "中共党员", "中共预备党员", "民主党派"
        ])
        self.political_combo.setCurrentText(self.member_data.get('politicalStatus', ''))
        form_layout.addRow("政治面貌", self.political_combo)

        # 工作单位
        self.company_input = QLineEdit()
        self.company_input.setPlaceholderText("工作单位名称")
        self.company_input.setText(self.member_data.get('company', ''))
        form_layout.addRow("工作单位", self.company_input)

        # 职务/身份
        self.position_input = QLineEdit()
        self.position_input.setPlaceholderText("如：退休、务农、职员等")
        self.position_input.setText(self.member_data.get('position', ''))
        form_layout.addRow("职务/身份", self.position_input)

        layout.addLayout(form_layout)

        # 按钮
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate_and_accept(self):
        if not self.relation_combo.currentText().strip():
            QMessageBox.warning(self, "提示", "请选择或输入称谓/关系")
            return
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入姓名")
            return
        self.accept()

    def get_data(self) -> dict:
        """获取填写的数据"""
        return {
            'relation': self.relation_combo.currentText().strip(),
            'name': self.name_input.text().strip(),
            'age': self.age_input.text().strip(),
            'politicalStatus': self.political_combo.currentText(),
            'company': self.company_input.text().strip(),
            'position': self.position_input.text().strip()
        }


class FamilyMemberWidget(QFrame):
    """家庭成员显示组件"""

    removed = pyqtSignal(int)  # index
    edited = pyqtSignal(int)   # index
    changed = pyqtSignal()

    def __init__(self, index: int, member_data: dict, parent=None):
        super().__init__(parent)
        self.index = index
        self.member_data = member_data
        self.setup_ui()

    def setup_ui(self):
        self.setProperty("class", "ListItem")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)

        # 序号
        index_label = QLabel(f"{self.index + 1}.")
        index_label.setStyleSheet("font-weight: bold; min-width: 25px;")
        layout.addWidget(index_label)

        # 信息显示
        info_text = f"{self.member_data.get('relation', '')} - {self.member_data.get('name', '')}"
        if self.member_data.get('age'):
            info_text += f" ({self.member_data.get('age')}岁)"
        if self.member_data.get('company'):
            info_text += f" | {self.member_data.get('company')}"

        info_label = QLabel(info_text)
        info_label.setStyleSheet("color: #333;")
        layout.addWidget(info_label, 1)

        # 编辑按钮
        edit_btn = QPushButton("编辑")
        edit_btn.setMaximumWidth(60)
        edit_btn.setProperty("class", "primary")
        edit_btn.clicked.connect(lambda: self.edited.emit(self.index))
        layout.addWidget(edit_btn)

        # 删除按钮
        remove_btn = QPushButton("✕")
        remove_btn.setMaximumWidth(40)
        remove_btn.setProperty("class", "danger")
        remove_btn.clicked.connect(lambda: self.removed.emit(self.index))
        layout.addWidget(remove_btn)


class WorkExperienceDialog(QDialog):
    """添加/编辑工作经历对话框"""

    def __init__(self, parent=None, experience_data: dict = None):
        super().__init__(parent)
        self.setWindowTitle("编辑工作经历" if experience_data else "添加工作经历")
        self.setMinimumWidth(480)
        self.experience_data = experience_data or {}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        self.company_input = QLineEdit()
        self.company_input.setPlaceholderText("公司/单位名称")
        self.company_input.setText(self.experience_data.get('company', ''))
        form_layout.addRow("工作单位 *", self.company_input)

        self.department_input = QLineEdit()
        self.department_input.setPlaceholderText("所在部门")
        self.department_input.setText(self.experience_data.get('department', ''))
        form_layout.addRow("部门", self.department_input)

        self.position_input = QLineEdit()
        self.position_input.setPlaceholderText("职位名称")
        self.position_input.setText(self.experience_data.get('position', ''))
        form_layout.addRow("职位", self.position_input)

        self.start_date_input = QLineEdit()
        self.start_date_input.setPlaceholderText("如：2021-03")
        self.start_date_input.setText(self.experience_data.get('startDate', ''))
        form_layout.addRow("入职时间", self.start_date_input)

        self.end_date_input = QLineEdit()
        self.end_date_input.setPlaceholderText("如：2023-08 / 至今")
        self.end_date_input.setText(self.experience_data.get('endDate', ''))
        form_layout.addRow("离职时间", self.end_date_input)

        self.responsibilities_input = QTextEdit()
        self.responsibilities_input.setPlaceholderText("简要描述主要职责")
        self.responsibilities_input.setFixedHeight(80)
        self.responsibilities_input.setPlainText(self.experience_data.get('responsibilities', ''))
        form_layout.addRow("工作职责", self.responsibilities_input)

        layout.addLayout(form_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate_and_accept(self):
        if not self.company_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入工作单位")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            'company': self.company_input.text().strip(),
            'department': self.department_input.text().strip(),
            'position': self.position_input.text().strip(),
            'startDate': self.start_date_input.text().strip(),
            'endDate': self.end_date_input.text().strip(),
            'responsibilities': self.responsibilities_input.toPlainText().strip()
        }


class WorkExperienceWidget(QFrame):
    """工作经历显示组件"""

    removed = pyqtSignal(int)
    edited = pyqtSignal(int)

    def __init__(self, index: int, experience_data: dict, parent=None):
        super().__init__(parent)
        self.index = index
        self.experience_data = experience_data
        self.setup_ui()

    def setup_ui(self):
        self.setProperty("class", "ListItem")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)

        index_label = QLabel(f"{self.index + 1}.")
        index_label.setStyleSheet("font-weight: bold; min-width: 25px;")
        layout.addWidget(index_label)

        company = self.experience_data.get('company', '')
        position = self.experience_data.get('position', '')
        start_date = self.experience_data.get('startDate', '')
        end_date = self.experience_data.get('endDate', '')

        info_text = f"{company}"
        if position:
            info_text += f" - {position}"
        if start_date or end_date:
            time_range = f"{start_date} ~ {end_date}" if end_date else start_date
            info_text += f" ({time_range})"

        info_label = QLabel(info_text)
        info_label.setStyleSheet("color: #333;")
        layout.addWidget(info_label, 1)

        edit_btn = QPushButton("编辑")
        edit_btn.setMaximumWidth(60)
        edit_btn.setProperty("class", "primary")
        edit_btn.clicked.connect(lambda: self.edited.emit(self.index))
        layout.addWidget(edit_btn)

        remove_btn = QPushButton("❌")
        remove_btn.setMaximumWidth(40)
        remove_btn.setProperty("class", "danger")
        remove_btn.clicked.connect(lambda: self.removed.emit(self.index))
        layout.addWidget(remove_btn)


class AddCustomFieldDialog(QDialog):
    """添加自定义资料对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加自定义资料")
        self.setMinimumWidth(450)
        self.file_path = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # 字段名称
        name_layout = QFormLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("如：驾驶证号、银行卡号、健康证等")
        name_layout.addRow("资料名称:", self.name_input)
        layout.addLayout(name_layout)

        # 匹配关键词（可选）
        keywords_layout = QFormLayout()
        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("可选，多个关键词用逗号分隔，如：wechat,weixin,wx")
        keywords_layout.addRow("匹配关键词:", self.keywords_input)
        layout.addLayout(keywords_layout)

        # 关键词说明
        hint_label = QLabel("💡 关键词用于匹配网页表单字段，默认使用资料名称匹配")
        hint_label.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(hint_label)

        # 资料类型选择
        type_group = QGroupBox("资料类型")
        type_layout = QVBoxLayout(type_group)

        self.type_button_group = QButtonGroup(self)

        self.text_radio = QRadioButton("📝 文字资料")
        self.text_radio.setChecked(True)
        self.type_button_group.addButton(self.text_radio, 0)
        type_layout.addWidget(self.text_radio)

        self.file_radio = QRadioButton("📁 文件资料（图片/文档）")
        self.type_button_group.addButton(self.file_radio, 1)
        type_layout.addWidget(self.file_radio)

        layout.addWidget(type_group)

        # 资料内容区域
        self.content_frame = QFrame()
        content_layout = QVBoxLayout(self.content_frame)

        # 文字输入
        self.text_label = QLabel("资料内容:")
        content_layout.addWidget(self.text_label)
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("输入资料内容")
        content_layout.addWidget(self.text_input)

        # 文件选择
        self.file_frame = QFrame()
        file_layout = QHBoxLayout(self.file_frame)
        file_layout.setContentsMargins(0, 0, 0, 0)
        self.file_path_label = QLabel("未选择文件")
        self.file_path_label.setStyleSheet("color: #666;")
        file_layout.addWidget(self.file_path_label, 1)
        self.select_file_btn = QPushButton("选择文件")
        self.select_file_btn.clicked.connect(self.select_file)
        file_layout.addWidget(self.select_file_btn)
        self.file_frame.hide()
        content_layout.addWidget(self.file_frame)

        layout.addWidget(self.content_frame)

        # 切换显示
        self.text_radio.toggled.connect(self.on_type_changed)

        # 按钮
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def on_type_changed(self, is_text):
        if is_text:
            self.text_label.show()
            self.text_input.show()
            self.file_frame.hide()
        else:
            self.text_label.hide()
            self.text_input.hide()
            self.file_frame.show()

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择文件",
            "",
            "所有文件 (*.*);;图片 (*.jpg *.jpeg *.png);;文档 (*.pdf *.doc *.docx)"
        )
        if file_path:
            self.file_path = file_path
            from pathlib import Path
            self.file_path_label.setText(Path(file_path).name)
            self.file_path_label.setStyleSheet("color: #28a745;")

    def validate_and_accept(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入资料名称")
            return

        is_text = self.text_radio.isChecked()
        if is_text:
            if not self.text_input.text().strip():
                QMessageBox.warning(self, "提示", "请输入资料内容")
                return
        else:
            if not self.file_path:
                QMessageBox.warning(self, "提示", "请选择文件")
                return

        self.accept()

    def get_data(self):
        """获取填写的数据"""
        keywords_text = self.keywords_input.text().strip()
        keywords = [k.strip() for k in keywords_text.split(',') if k.strip()] if keywords_text else []

        return {
            'name': self.name_input.text().strip(),
            'is_text': self.text_radio.isChecked(),
            'value': self.text_input.text().strip() if self.text_radio.isChecked() else self.file_path,
            'keywords': keywords  # 新增：匹配关键词列表
        }


class CustomFieldWidget(QFrame):
    """自定义字段显示组件"""

    removed = pyqtSignal(str)  # field_key
    changed = pyqtSignal()

    def __init__(self, field_key: str, field_name: str, is_text: bool, value: str, parent=None):
        super().__init__(parent)
        self.field_key = field_key
        self.field_name = field_name
        self.is_text = is_text
        self.setup_ui(value)

    def setup_ui(self, value: str):
        self.setProperty("class", "ListItem")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)

        # 标签
        label = QLabel(f"{self.field_name}:")
        label.setStyleSheet("font-weight: bold; min-width: 80px;")
        layout.addWidget(label)

        # 内容
        if self.is_text:
            self.input = QLineEdit()
            self.input.setText(value)
            self.input.textChanged.connect(lambda: self.changed.emit())
            layout.addWidget(self.input, 1)
        else:
            self.file_label = QLabel()
            self.file_path = value
            if value:
                from pathlib import Path
                self.file_label.setText(f"📎 {Path(value).name}")
                self.file_label.setStyleSheet("color: #28a745;")
            else:
                self.file_label.setText("未选择")
                self.file_label.setStyleSheet("color: #666;")
            layout.addWidget(self.file_label, 1)

            change_btn = QPushButton("更换")
            change_btn.setMaximumWidth(60)
            change_btn.clicked.connect(self.change_file)
            layout.addWidget(change_btn)

        # 删除按钮
        remove_btn = QPushButton("✕")
        remove_btn.setMaximumWidth(40)
        remove_btn.setProperty("class", "danger")
        remove_btn.clicked.connect(lambda: self.removed.emit(self.field_key))
        layout.addWidget(remove_btn)

    def change_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "",
            "所有文件 (*.*);;图片 (*.jpg *.jpeg *.png);;文档 (*.pdf *.doc *.docx)"
        )
        if file_path:
            self.file_path = file_path
            from pathlib import Path
            self.file_label.setText(f"📎 {Path(file_path).name}")
            self.file_label.setStyleSheet("color: #28a745;")
            self.changed.emit()

    def get_value(self):
        if self.is_text:
            return self.input.text().strip()
        return self.file_path


class ProfileEditor(QWidget):
    """个人资料编辑器"""

    custom_changed = pyqtSignal()  # 自定义资料变化信号

    def __init__(self, profile_manager: ProfileManager, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager
        self.fields = {}  # 存储所有输入控件
        self.custom_widgets = {}  # 存储自定义字段组件
        self.work_experiences = []  # 存储工作经历数据
        self.work_widgets = []  # 存储工作经历显示组件
        self.family_members = []  # 存储家庭成员数据
        self.family_widgets = []  # 存储家庭成员显示组件
        self.setup_ui()

    def setup_ui(self):
        """设置 UI"""
        # 创建滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        # Style is handled by QSS

        # 内容容器
        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setSpacing(15)

        # 个人信息组
        personal_group = self.create_personal_group()
        self.content_layout.addWidget(personal_group)

        # 教育信息组
        education_group = self.create_education_group()
        self.content_layout.addWidget(education_group)

        # 工作信息组
        work_group = self.create_work_group()
        self.content_layout.addWidget(work_group)

        # 工作经历（多条）
        work_history_group = self.create_work_history_group()
        self.content_layout.addWidget(work_history_group)

        # 紧急联系人组
        emergency_group = self.create_emergency_group()
        self.content_layout.addWidget(emergency_group)

        # 家庭成员组
        family_group = self.create_family_group()
        self.content_layout.addWidget(family_group)

        # 自定义资料组
        custom_group = self.create_custom_group()
        self.content_layout.addWidget(custom_group)

        self.content_layout.addStretch()
        scroll.setWidget(content)

        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def create_personal_group(self) -> QGroupBox:
        """创建个人信息组"""
        group = QGroupBox("👤 个人信息")
        layout = QFormLayout(group)
        layout.setSpacing(10)

        # 姓名
        self.fields['personal.name'] = QLineEdit()
        self.fields['personal.name'].setPlaceholderText("请输入真实姓名")
        layout.addRow("姓名 *", self.fields['personal.name'])

        # 性别
        self.fields['personal.gender'] = QComboBox()
        self.fields['personal.gender'].addItems(["", "男", "女"])
        layout.addRow("性别", self.fields['personal.gender'])

        # 出生日期
        self.fields['personal.birthday'] = QDateEdit()
        self.fields['personal.birthday'].setCalendarPopup(True)
        self.fields['personal.birthday'].setDate(QDate(1990, 1, 1))
        self.fields['personal.birthday'].setDisplayFormat("yyyy-MM-dd")
        layout.addRow("出生日期", self.fields['personal.birthday'])

        # 身份证号
        self.fields['personal.idCard'] = QLineEdit()
        self.fields['personal.idCard'].setPlaceholderText("18位身份证号码")
        self.fields['personal.idCard'].setMaxLength(18)
        layout.addRow("身份证号 *", self.fields['personal.idCard'])

        # 手机号
        self.fields['personal.phone'] = QLineEdit()
        self.fields['personal.phone'].setPlaceholderText("11位手机号码")
        self.fields['personal.phone'].setMaxLength(11)
        layout.addRow("手机号 *", self.fields['personal.phone'])

        # 邮箱
        self.fields['personal.email'] = QLineEdit()
        self.fields['personal.email'].setPlaceholderText("example@email.com")
        layout.addRow("邮箱", self.fields['personal.email'])

        # 民族
        self.fields['personal.ethnicity'] = QComboBox()
        self.fields['personal.ethnicity'].addItems([
            "", "汉族", "蒙古族", "回族", "藏族", "维吾尔族", "苗族", "彝族",
            "壮族", "布依族", "朝鲜族", "满族", "侗族", "瑶族", "白族", "土家族",
            "哈尼族", "哈萨克族", "傣族", "黎族", "其他"
        ])
        layout.addRow("民族", self.fields['personal.ethnicity'])

        # 政治面貌
        self.fields['personal.politicalStatus'] = QComboBox()
        self.fields['personal.politicalStatus'].addItems([
            "", "群众", "共青团员", "中共党员", "中共预备党员", "民主党派"
        ])
        layout.addRow("政治面貌", self.fields['personal.politicalStatus'])

        # 婚姻状况
        self.fields['personal.maritalStatus'] = QComboBox()
        self.fields['personal.maritalStatus'].addItems([
            "", "未婚", "已婚", "离异", "丧偶"
        ])
        layout.addRow("婚姻状况", self.fields['personal.maritalStatus'])

        # 籍贯
        self.fields['personal.hometown'] = QLineEdit()
        self.fields['personal.hometown'].setPlaceholderText("如：江苏南京")
        layout.addRow("籍贯", self.fields['personal.hometown'])

        # 现住址
        self.fields['personal.address'] = QLineEdit()
        self.fields['personal.address'].setPlaceholderText("详细地址")
        layout.addRow("现住址", self.fields['personal.address'])

        return group

    def create_education_group(self) -> QGroupBox:
        """创建教育信息组"""
        group = QGroupBox("🎓 教育背景")
        layout = QFormLayout(group)
        layout.setSpacing(10)

        # 学历
        self.fields['education.degree'] = QComboBox()
        self.fields['education.degree'].addItems([
            "", "初中", "高中", "中专", "大专", "本科", "硕士", "博士"
        ])
        layout.addRow("最高学历", self.fields['education.degree'])

        # 学校
        self.fields['education.school'] = QLineEdit()
        self.fields['education.school'].setPlaceholderText("毕业院校名称")
        layout.addRow("毕业院校", self.fields['education.school'])

        # 专业
        self.fields['education.major'] = QLineEdit()
        self.fields['education.major'].setPlaceholderText("所学专业")
        layout.addRow("专业", self.fields['education.major'])

        # 毕业时间
        self.fields['education.graduationDate'] = QLineEdit()
        self.fields['education.graduationDate'].setPlaceholderText("如：2012-07")
        layout.addRow("毕业时间", self.fields['education.graduationDate'])

        # 学习形式
        self.fields['education.studyMode'] = QComboBox()
        self.fields['education.studyMode'].addItems([
            "", "全日制", "非全日制", "自学考试", "成人教育", "网络教育"
        ])
        layout.addRow("学习形式", self.fields['education.studyMode'])

        return group

    def create_work_group(self) -> QGroupBox:
        """创建工作信息组"""
        group = QGroupBox("💼 工作经历")
        layout = QFormLayout(group)
        layout.setSpacing(10)

        # 公司
        self.fields['work.company'] = QLineEdit()
        self.fields['work.company'].setPlaceholderText("公司名称")
        layout.addRow("工作单位", self.fields['work.company'])

        # 部门
        self.fields['work.department'] = QLineEdit()
        self.fields['work.department'].setPlaceholderText("所在部门")
        layout.addRow("部门", self.fields['work.department'])

        # 职位
        self.fields['work.position'] = QLineEdit()
        self.fields['work.position'].setPlaceholderText("职位名称")
        layout.addRow("职位", self.fields['work.position'])

        # 入职时间
        self.fields['work.startDate'] = QLineEdit()
        self.fields['work.startDate'].setPlaceholderText("如：2012-08")
        layout.addRow("入职时间", self.fields['work.startDate'])

        # 离职时间
        self.fields['work.endDate'] = QLineEdit()
        self.fields['work.endDate'].setPlaceholderText("如：2023-08 / 至今")
        layout.addRow("离职时间", self.fields['work.endDate'])

        # 工作职责
        self.fields['work.responsibilities'] = QTextEdit()
        self.fields['work.responsibilities'].setPlaceholderText("简要描述主要职责")
        self.fields['work.responsibilities'].setFixedHeight(80)
        layout.addRow("工作职责", self.fields['work.responsibilities'])

        return group

    def create_work_history_group(self) -> QGroupBox:
        """创建工作经历（多条）组"""
        group = QGroupBox("🧳 工作经历（多条）")
        self.work_history_layout = QVBoxLayout(group)
        self.work_history_layout.setSpacing(10)

        desc = QLabel("可添加多段工作经历，AI 会按字段智能匹配（建议按最近到最早顺序，上方为空时默认取第一条）")
        desc.setStyleSheet("color: #666; font-size: 11px; margin-bottom: 5px;")
        self.work_history_layout.addWidget(desc)

        self.work_history_container = QVBoxLayout()
        self.work_history_container.setSpacing(8)
        self.work_history_layout.addLayout(self.work_history_container)

        add_btn = QPushButton("➕ 添加工作经历")
        add_btn.setProperty("class", "primary")
        add_btn.clicked.connect(self.add_work_experience)
        self.work_history_layout.addWidget(add_btn)

        return group

    def add_work_experience(self):
        """添加工作经历"""
        dialog = WorkExperienceDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            experience_data = dialog.get_data()
            self.work_experiences.append(experience_data)
            self._refresh_work_experience_widgets()
            self.custom_changed.emit()

    def edit_work_experience(self, index: int):
        """编辑工作经历"""
        if 0 <= index < len(self.work_experiences):
            dialog = WorkExperienceDialog(self, self.work_experiences[index])
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.work_experiences[index] = dialog.get_data()
                self._refresh_work_experience_widgets()
                self.custom_changed.emit()

    def remove_work_experience(self, index: int):
        """删除工作经历"""
        if 0 <= index < len(self.work_experiences):
            company_name = self.work_experiences[index].get('company', '')
            reply = QMessageBox.question(
                self, "确认删除",
                f"确定要删除工作经历 \"{company_name}\" 吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                del self.work_experiences[index]
                self._refresh_work_experience_widgets()
                self.custom_changed.emit()

    def _refresh_work_experience_widgets(self):
        """刷新工作经历显示组件"""
        for widget in self.work_widgets:
            self.work_history_container.removeWidget(widget)
            widget.deleteLater()
        self.work_widgets.clear()

        for idx, experience_data in enumerate(self.work_experiences):
            widget = WorkExperienceWidget(idx, experience_data, self)
            widget.removed.connect(self.remove_work_experience)
            widget.edited.connect(self.edit_work_experience)
            self.work_widgets.append(widget)
            self.work_history_container.addWidget(widget)

    def load_work_experiences(self):
        """从 ProfileManager 加载工作经历"""
        self.work_experiences = self.profile_manager.data.get('workHistory', []).copy()
        self._refresh_work_experience_widgets()

    def save_work_experiences(self):
        """保存工作经历到 ProfileManager"""
        self.profile_manager.data['workHistory'] = self.work_experiences.copy()

        work_data = self.profile_manager.data.get('work', {})
        work_has_value = any(str(value).strip() for value in work_data.values())
        if self.work_experiences and not work_has_value:
            latest = self.work_experiences[0]
            for key in ['company', 'department', 'position', 'startDate', 'endDate', 'responsibilities']:
                work_data[key] = latest.get(key, '')
            self.profile_manager.data['work'] = work_data

    def create_emergency_group(self) -> QGroupBox:
        """创建紧急联系人组"""
        group = QGroupBox("🆘 紧急联系人")
        layout = QFormLayout(group)
        layout.setSpacing(10)

        # 联系人姓名
        self.fields['emergency.contactName'] = QLineEdit()
        self.fields['emergency.contactName'].setPlaceholderText("紧急联系人姓名")
        layout.addRow("联系人", self.fields['emergency.contactName'])

        # 联系人电话
        self.fields['emergency.contactPhone'] = QLineEdit()
        self.fields['emergency.contactPhone'].setPlaceholderText("联系人电话")
        layout.addRow("电话", self.fields['emergency.contactPhone'])

        # 关系
        self.fields['emergency.relationship'] = QComboBox()
        self.fields['emergency.relationship'].addItems([
            "", "配偶", "父母", "子女", "兄弟姐妹", "朋友", "同事", "其他"
        ])
        layout.addRow("关系", self.fields['emergency.relationship'])

        return group

    def create_family_group(self) -> QGroupBox:
        """创建家庭成员组"""
        group = QGroupBox("👨‍👩‍👧‍👦 家庭成员")
        self.family_group_layout = QVBoxLayout(group)
        self.family_group_layout.setSpacing(10)

        # 说明
        desc = QLabel("添加家庭成员信息，用于自动填充社会关系/家庭成员表格")
        desc.setStyleSheet("color: #666; font-size: 11px; margin-bottom: 5px;")
        self.family_group_layout.addWidget(desc)

        # 家庭成员容器
        self.family_members_container = QVBoxLayout()
        self.family_members_container.setSpacing(8)
        self.family_group_layout.addLayout(self.family_members_container)

        # 添加按钮
        add_btn = QPushButton("➕ 添加家庭成员")
        add_btn.setProperty("class", "success")
        add_btn.clicked.connect(self.add_family_member)
        self.family_group_layout.addWidget(add_btn)

        return group

    def add_family_member(self):
        """添加家庭成员"""
        dialog = FamilyMemberDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            member_data = dialog.get_data()
            self.family_members.append(member_data)
            self._refresh_family_widgets()
            self.custom_changed.emit()

    def edit_family_member(self, index: int):
        """编辑家庭成员"""
        if 0 <= index < len(self.family_members):
            dialog = FamilyMemberDialog(self, self.family_members[index])
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.family_members[index] = dialog.get_data()
                self._refresh_family_widgets()
                self.custom_changed.emit()

    def remove_family_member(self, index: int):
        """删除家庭成员"""
        if 0 <= index < len(self.family_members):
            member_name = self.family_members[index].get('name', '')
            reply = QMessageBox.question(
                self, "确认删除",
                f"确定要删除家庭成员 \"{member_name}\" 吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                del self.family_members[index]
                self._refresh_family_widgets()
                self.custom_changed.emit()

    def _refresh_family_widgets(self):
        """刷新家庭成员显示组件"""
        # 清除现有组件
        for widget in self.family_widgets:
            self.family_members_container.removeWidget(widget)
            widget.deleteLater()
        self.family_widgets.clear()

        # 重新创建组件
        for idx, member_data in enumerate(self.family_members):
            widget = FamilyMemberWidget(idx, member_data, self)
            widget.removed.connect(self.remove_family_member)
            widget.edited.connect(self.edit_family_member)
            self.family_widgets.append(widget)
            self.family_members_container.addWidget(widget)

    def load_family_members(self):
        """从 ProfileManager 加载家庭成员"""
        self.family_members = self.profile_manager.data.get('family', []).copy()
        self._refresh_family_widgets()

    def save_family_members(self):
        """保存家庭成员到 ProfileManager"""
        self.profile_manager.data['family'] = self.family_members.copy()

    def create_custom_group(self) -> QGroupBox:
        """创建自定义资料组"""
        group = QGroupBox("✨ 自定义资料")
        self.custom_group_layout = QVBoxLayout(group)
        self.custom_group_layout.setSpacing(10)

        # 说明
        desc = QLabel("添加招聘网站需要但上面没有的资料项")
        desc.setStyleSheet("color: #666; font-size: 11px; margin-bottom: 5px;")
        self.custom_group_layout.addWidget(desc)

        # 自定义字段容器
        self.custom_fields_container = QVBoxLayout()
        self.custom_fields_container.setSpacing(8)
        self.custom_group_layout.addLayout(self.custom_fields_container)

        # 添加按钮
        add_btn = QPushButton("➕ 添加自定义资料")
        add_btn.setProperty("class", "primary")
        add_btn.clicked.connect(self.add_custom_field)
        self.custom_group_layout.addWidget(add_btn)

        return group

    def add_custom_field(self):
        """添加自定义字段"""
        dialog = AddCustomFieldDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            field_key = f"custom_{len(self.custom_widgets)}_{data['name'].replace(' ', '_')}"

            # 如果是文件类型，复制文件到资料目录
            if not data['is_text']:
                try:
                    saved_path = self.profile_manager.add_file(field_key, data['value'])
                    data['value'] = saved_path
                except Exception as e:
                    QMessageBox.warning(self, "错误", f"保存文件失败: {e}")
                    return

            # 创建显示组件
            widget = CustomFieldWidget(
                field_key, data['name'], data['is_text'], data['value'], self
            )
            widget.removed.connect(self.remove_custom_field)
            widget.changed.connect(lambda: self.custom_changed.emit())

            self.custom_widgets[field_key] = {
                'widget': widget,
                'name': data['name'],
                'is_text': data['is_text'],
                'keywords': data.get('keywords', [])  # 保存匹配关键词
            }

            self.custom_fields_container.addWidget(widget)
            self.custom_changed.emit()

    def remove_custom_field(self, field_key: str):
        """删除自定义字段"""
        if field_key in self.custom_widgets:
            widget = self.custom_widgets[field_key]['widget']
            self.custom_fields_container.removeWidget(widget)
            widget.deleteLater()
            del self.custom_widgets[field_key]

            # 从 profile 数据中删除
            if 'custom' in self.profile_manager.data:
                if field_key in self.profile_manager.data['custom']:
                    del self.profile_manager.data['custom'][field_key]

            self.custom_changed.emit()

    def load_custom_fields(self):
        """从 ProfileManager 加载自定义字段"""
        custom_data = self.profile_manager.data.get('custom', {})

        for field_key, field_info in custom_data.items():
            # 跳过已经加载过的字段
            if field_key in self.custom_widgets:
                continue

            if isinstance(field_info, dict):
                name = field_info.get('name', field_key)
                is_text = field_info.get('is_text', True)
                value = field_info.get('value', '')
                keywords = field_info.get('keywords', [])  # 加载匹配关键词

                # 转换文件路径
                if not is_text and value and not os.path.isabs(value):
                    value = os.path.join(str(self.profile_manager.files_dir), value)

                widget = CustomFieldWidget(field_key, name, is_text, value, self)
                widget.removed.connect(self.remove_custom_field)
                widget.changed.connect(lambda: self.custom_changed.emit())

                self.custom_widgets[field_key] = {
                    'widget': widget,
                    'name': name,
                    'is_text': is_text,
                    'keywords': keywords  # 保存匹配关键词
                }

                self.custom_fields_container.addWidget(widget)

    def save_custom_fields(self):
        """保存自定义字段到 ProfileManager"""
        if 'custom' not in self.profile_manager.data:
            self.profile_manager.data['custom'] = {}

        for field_key, info in self.custom_widgets.items():
            widget = info['widget']
            value = widget.get_value()

            # 如果是文件类型，只保存文件名
            if not info['is_text'] and value:
                from pathlib import Path
                if os.path.isabs(value):
                    # 检查是否在 files 目录下
                    files_dir = str(self.profile_manager.files_dir)
                    if value.startswith(files_dir):
                        value = Path(value).name

            self.profile_manager.data['custom'][field_key] = {
                'name': info['name'],
                'is_text': info['is_text'],
                'value': value,
                'keywords': info.get('keywords', [])  # 保存匹配关键词
            }

    def refresh(self):
        """从 ProfileManager 刷新数据到 UI"""
        data = self.profile_manager.data

        for field_path, widget in self.fields.items():
            value = self._get_nested_value(data, field_path)
            if value is None:
                value = ""

            if isinstance(widget, QLineEdit):
                widget.setText(str(value))
            elif isinstance(widget, QComboBox):
                index = widget.findText(str(value))
                if index >= 0:
                    widget.setCurrentIndex(index)
                else:
                    widget.setCurrentText(str(value))
            elif isinstance(widget, QDateEdit):
                if value:
                    try:
                        parts = str(value).split('-')
                        if len(parts) >= 3:
                            widget.setDate(QDate(int(parts[0]), int(parts[1]), int(parts[2])))
                    except (ValueError, IndexError):
                        pass
            elif isinstance(widget, QTextEdit):
                widget.setPlainText(str(value))

        # 加载自定义字段
        self.load_custom_fields()

        # 加载工作经历
        self.load_work_experiences()

        # 加载家庭成员
        self.load_family_members()

    def save_to_manager(self):
        """保存 UI 数据到 ProfileManager"""
        for field_path, widget in self.fields.items():
            if isinstance(widget, QLineEdit):
                value = widget.text().strip()
            elif isinstance(widget, QComboBox):
                value = widget.currentText()
            elif isinstance(widget, QDateEdit):
                value = widget.date().toString("yyyy-MM-dd")
            elif isinstance(widget, QTextEdit):
                value = widget.toPlainText().strip()
            else:
                continue

            self._set_nested_value(self.profile_manager.data, field_path, value)

        # 保存自定义字段
        self.save_custom_fields()

        # 保存工作经历
        self.save_work_experiences()

        # 保存家庭成员
        self.save_family_members()

    def _get_nested_value(self, data: dict, path: str):
        """获取嵌套字典的值"""
        keys = path.split('.')
        value = data
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None
        return value

    def _set_nested_value(self, data: dict, path: str, value):
        """设置嵌套字典的值"""
        keys = path.split('.')
        for key in keys[:-1]:
            if key not in data:
                data[key] = {}
            data = data[key]
        data[keys[-1]] = value
