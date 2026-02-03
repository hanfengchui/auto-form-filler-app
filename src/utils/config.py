"""
配置管理
"""

import os
import json
from pathlib import Path
from typing import Any, Dict


class Config:
    """应用配置"""

    DEFAULT_CONFIG = {
        "app": {
            "theme": "light",
            "language": "zh_CN",
            "auto_save": True
        },
        "browser": {
            "default_url": "https://www.baidu.com",
            "user_agent": None
        },
        "fill": {
            "auto_submit": False,
            "confirm_before_fill": True,
            "skip_optional_empty": True
        }
    }

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_dir = os.path.join(os.path.expanduser("~"), ".autoformfiller")
            config_path = os.path.join(config_dir, "config.json")

        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load()

    def _load(self) -> Dict:
        """加载配置"""
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                return self._merge(self.DEFAULT_CONFIG.copy(), loaded)
        return self.DEFAULT_CONFIG.copy()

    def _merge(self, base: Dict, update: Dict) -> Dict:
        """合并配置"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                base[key] = self._merge(base[key], value)
            else:
                base[key] = value
        return base

    def save(self):
        """保存配置"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔，如 "app.theme"
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split(".")
        value = self.data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any):
        """
        设置配置值

        Args:
            key: 配置键
            value: 配置值
        """
        keys = key.split(".")
        data = self.data
        for k in keys[:-1]:
            if k not in data:
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value
