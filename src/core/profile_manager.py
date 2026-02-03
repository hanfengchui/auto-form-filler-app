"""
个人资料管理器
负责资料的加载、保存、验证
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet


class ProfileManager:
    """个人资料管理器"""

    DEFAULT_PROFILE = {
        "personal": {
            "name": "",
            "gender": "",
            "birthday": "",
            "idCard": "",
            "phone": "",
            "email": "",
            "ethnicity": "",
            "politicalStatus": "",
            "maritalStatus": "",
            "hometown": "",
            "address": "",
            "postalCode": ""
        },
        "education": {
            "degree": "",
            "school": "",
            "major": "",
            "enrollmentDate": "",
            "graduationDate": "",
            "studyMode": "",
            "degreeType": ""
        },
        "work": {
            "company": "",
            "department": "",
            "position": "",
            "startDate": "",
            "endDate": "",
            "responsibilities": ""
        },
        "workHistory": [],
        "skills": {
            "languages": [],
            "certificates": [],
            "computerSkills": ""
        },
        "emergency": {
            "contactName": "",
            "contactPhone": "",
            "relationship": ""
        },
        "family": [],
        "files": {
            "avatar": "",
            "idCardFront": "",
            "idCardBack": "",
            "diploma": "",
            "degreeCert": "",
            "resume": "",
            "certificates": []
        }
    }

    def __init__(self, profile_dir: Optional[str] = None):
        """
        初始化资料管理器

        Args:
            profile_dir: 资料存储目录，默认为用户目录下的 .autoformfiller
        """
        if profile_dir is None:
            profile_dir = os.path.join(os.path.expanduser("~"), ".autoformfiller")

        self.profile_dir = Path(profile_dir)
        self.profile_path = self.profile_dir / "profile.json"
        self.key_path = self.profile_dir / ".key"
        self.files_dir = self.profile_dir / "files"

        # 确保目录存在
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self.files_dir.mkdir(parents=True, exist_ok=True)

        # 初始化数据
        self.data: Dict[str, Any] = self._deep_copy(self.DEFAULT_PROFILE)

        # 加密密钥（用于敏感信息）
        self._cipher: Optional[Fernet] = None

    def load(self) -> Dict[str, Any]:
        """
        加载资料

        Returns:
            加载的资料数据

        Raises:
            FileNotFoundError: 资料文件不存在
        """
        if not self.profile_path.exists():
            raise FileNotFoundError(f"资料文件不存在: {self.profile_path}")

        with open(self.profile_path, "r", encoding="utf-8") as f:
            loaded_data = json.load(f)

        # 合并默认值（确保新增字段有默认值）
        self.data = self._merge_with_default(loaded_data)
        return self.data

    def save(self):
        """保存资料"""
        with open(self.profile_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def is_valid(self) -> bool:
        """
        检查资料是否有效（必填字段是否完整）

        Returns:
            True 如果资料有效
        """
        required_fields = [
            ("personal", "name"),
            ("personal", "phone"),
        ]

        for section, field in required_fields:
            value = self.data.get(section, {}).get(field, "")
            if not value or not str(value).strip():
                return False

        return True

    def get_value(self, path: str) -> Any:
        """
        获取指定路径的值

        Args:
            path: 字段路径，如 "personal.name"

        Returns:
            字段值
        """
        keys = path.split(".")
        value = self.data
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None
        return value

    def set_value(self, path: str, value: Any):
        """
        设置指定路径的值

        Args:
            path: 字段路径
            value: 值
        """
        keys = path.split(".")
        data = self.data
        for key in keys[:-1]:
            if key not in data:
                data[key] = {}
            data = data[key]
        data[keys[-1]] = value

    def get_files(self) -> Dict[str, str]:
        """
        获取所有文件配置

        Returns:
            文件配置字典
        """
        files = self.data.get("files", {})
        result = {}
        for key, value in files.items():
            if isinstance(value, str) and value:
                # 转换为绝对路径
                if not os.path.isabs(value):
                    value = str(self.files_dir / value)
                result[key] = value
            elif isinstance(value, list):
                result[key] = [
                    str(self.files_dir / v) if not os.path.isabs(v) else v
                    for v in value if v
                ]
        return result

    def add_file(self, file_type: str, source_path: str) -> str:
        """
        添加文件

        Args:
            file_type: 文件类型（如 avatar, resume）
            source_path: 源文件路径

        Returns:
            保存后的文件路径
        """
        import shutil

        source = Path(source_path)
        if not source.exists():
            raise FileNotFoundError(f"文件不存在: {source_path}")

        # 生成目标文件名
        ext = source.suffix
        dest_name = f"{file_type}{ext}"
        dest_path = self.files_dir / dest_name

        # 复制文件
        shutil.copy2(source, dest_path)

        # 更新配置
        self.data["files"][file_type] = dest_name
        return str(dest_path)

    def get_all_values(self) -> Dict[str, str]:
        """
        获取所有字段的扁平化值（用于表单填写）

        Returns:
            扁平化的字段值字典，如 {"personal.name": "张三", ...}
        """
        result = {}
        self._flatten_dict(self.data, "", result)

        # 处理自定义字段：将 custom.xxx.value 的值提取为 custom.xxx
        custom_data = self.data.get('custom', {})
        for field_key, field_info in custom_data.items():
            if isinstance(field_info, dict):
                value = field_info.get('value', '')
                name = field_info.get('name', field_key)
                if value:
                    # 添加多种访问路径
                    result[f"custom.{field_key}"] = value
                    result[f"custom.{name}"] = value  # 用名称也能访问

        return result

    def _flatten_dict(self, data: dict, prefix: str, result: dict):
        """递归扁平化字典"""
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                self._flatten_dict(value, path, result)
            elif isinstance(value, list):
                result[path] = value
                for index, item in enumerate(value):
                    item_path = f"{path}.{index}"
                    if isinstance(item, dict):
                        self._flatten_dict(item, item_path, result)
                    else:
                        result[item_path] = item
            else:
                result[path] = value

    def _merge_with_default(self, loaded: dict) -> dict:
        """将加载的数据与默认值合并"""
        result = self._deep_copy(self.DEFAULT_PROFILE)
        self._deep_merge(result, loaded)
        return result

    def _deep_merge(self, base: dict, update: dict):
        """深度合并字典"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def _deep_copy(self, data: dict) -> dict:
        """深拷贝字典"""
        return json.loads(json.dumps(data))

    def _get_cipher(self) -> Fernet:
        """获取加密器"""
        if self._cipher is None:
            if self.key_path.exists():
                key = self.key_path.read_bytes()
            else:
                key = Fernet.generate_key()
                self.key_path.write_bytes(key)
            self._cipher = Fernet(key)
        return self._cipher
