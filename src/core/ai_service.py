"""
Claude AI 服务
支持自定义 API URL，兼容官方 API 和第三方代理
"""

import os
import json
import requests
from typing import Dict, List, Optional, Any
from pathlib import Path


def get_config_dir() -> Path:
    """获取配置目录"""
    config_dir = Path(os.path.expanduser("~")) / ".autoformfiller"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def load_ai_config() -> Dict[str, str]:
    """加载 AI 配置"""
    config_path = get_config_dir() / "ai_config.json"
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_ai_config(config: Dict[str, str]):
    """保存 AI 配置"""
    config_path = get_config_dir() / "ai_config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


class ClaudeAIService:
    """Claude AI 服务（支持自定义 API URL）"""

    # 默认配置
    DEFAULT_API_URL = "https://api.anthropic.com/v1/messages"
    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        初始化 AI 服务

        Args:
            api_key: API Key
            api_url: API URL（支持自定义代理地址）
            model: 模型名称
        """
        # 优先使用传入参数，其次使用保存的配置，最后使用环境变量
        saved_config = load_ai_config()

        self.api_key = api_key or saved_config.get('api_key') or os.environ.get('ANTHROPIC_API_KEY', '')
        self.api_url = api_url or saved_config.get('api_url') or os.environ.get('ANTHROPIC_API_URL', self.DEFAULT_API_URL)
        self.model = model or saved_config.get('model') or os.environ.get('ANTHROPIC_MODEL', self.DEFAULT_MODEL)

    def configure(self, api_key: str, api_url: str = None, model: str = None, save: bool = True):
        """
        配置 API 参数

        Args:
            api_key: API Key
            api_url: API URL
            model: 模型名称
            save: 是否保存到配置文件
        """
        self.api_key = api_key
        if api_url:
            self.api_url = api_url
        if model:
            self.model = model

        # 保存配置到文件
        if save:
            config = {
                'api_key': self.api_key,
                'api_url': self.api_url,
                'model': self.model
            }
            save_ai_config(config)

    def is_available(self) -> bool:
        """检查 AI 服务是否可用"""
        return bool(self.api_key)

    def _call_api(self, messages: List[Dict], max_tokens: int = 2000) -> Dict:
        """
        调用 API

        Args:
            messages: 消息列表
            max_tokens: 最大 token 数

        Returns:
            API 响应
        """
        # 智能处理 URL：如果 URL 不包含 /v1/messages，则自动补全
        api_url = self.api_url.rstrip('/')
        if '/v1/messages' not in api_url:
            if api_url.endswith('/v1'):
                api_url += '/messages'
            else:
                api_url += '/v1/messages'

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "Authorization": f"Bearer {self.api_key}",  # 兼容两种认证方式
            "anthropic-version": "2023-06-01"
        }

        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages
        }

        try:
            response = requests.post(
                api_url,
                headers=headers,
                json=payload,
                timeout=60
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"API 请求失败: {response.status_code}",
                    "detail": response.text,
                    "url": api_url  # 添加 URL 便于调试
                }

        except requests.exceptions.Timeout:
            return {"error": "API 请求超时", "url": api_url}
        except requests.exceptions.RequestException as e:
            return {"error": f"网络错误: {str(e)}", "url": api_url}
        except Exception as e:
            return {"error": f"未知错误: {str(e)}", "url": api_url}

    def analyze_form_fields(self, page_html: str, fields: List[Dict], profile_data: Optional[Dict] = None) -> Dict:
        """
        使用 AI 分析表单字段

        Args:
            page_html: 页面 HTML（可以是简化版）
            fields: 已提取的表单字段列表
            profile_data: 用户资料数据（可选，用于动态匹配自定义字段）

        Returns:
            分析结果，包含字段识别和建议
        """
        if not self.is_available():
            return {'error': 'AI 服务不可用，请先配置 API Key', 'suggestions': []}

        # 构建表单字段摘要
        fields_summary = json.dumps(fields[:30], ensure_ascii=False, indent=2)

        # 动态构建可用资料字段列表
        available_fields = self._build_available_fields_prompt(profile_data)

        prompt = f"""分析以下网页表单字段，识别每个字段应该填写什么类型的个人信息。

表单字段列表：
{fields_summary}

用户已配置的资料字段（只能从这些字段中选择匹配）：
{available_fields}

请返回 JSON 格式的分析结果，包含：
1. 每个字段的识别结果（字段name或id -> 对应的资料字段路径）
2. 填写建议

匹配规则：
1. 优先精确匹配（如"姓名"匹配 personal.name）
2. 语义相近也可匹配（如"入学时间"匹配 education.enrollmentDate）
3. 无法匹配的字段标记为 "unknown"
4. 只返回用户已配置且有值的字段，不要返回空值字段

返回格式：
{{
    "field_mappings": {{
        "字段name或id": "personal.xxx"
    }},
    "suggestions": ["建议1", "建议2"],
    "confidence": 0.85
}}"""

        messages = [{"role": "user", "content": prompt}]
        response = self._call_api(messages, max_tokens=2000)

        if "error" in response:
            return response

        try:
            # 解析响应
            content = response.get("content", [{}])[0].get("text", "")

            # 尝试提取 JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group())
                return result

            return {
                'raw_response': content,
                'field_mappings': {},
                'suggestions': ['AI 返回格式异常，请手动检查']
            }

        except json.JSONDecodeError:
            return {
                'raw_response': content if 'content' in dir() else '',
                'field_mappings': {},
                'suggestions': ['JSON 解析失败']
            }
        except Exception as e:
            return {'error': str(e)}

    def _build_available_fields_prompt(self, profile_data: Optional[Dict]) -> str:
        """
        构建可用资料字段的提示词

        Args:
            profile_data: 用户资料数据

        Returns:
            格式化的字段列表字符串
        """
        if not profile_data:
            # 如果没有传入资料，使用默认字段列表
            return """- personal.name (姓名)
- personal.gender (性别)
- personal.birthday (出生日期)
- personal.idCard (身份证号)
- personal.phone (手机号)
- personal.email (邮箱)
- personal.ethnicity (民族)
- personal.politicalStatus (政治面貌)
- personal.maritalStatus (婚姻状况)
- personal.hometown (籍贯)
- personal.address (地址)
- education.degree (学历)
- education.school (学校)
- education.major (专业)
- education.enrollmentDate (入学时间)
- education.graduationDate (毕业时间)
- work.company (公司)
- work.department (部门)
- work.position (职位)
- work.startDate (入职时间)
- work.endDate (离职时间)
- work.responsibilities (工作职责)
- files.avatar (证件照)
- files.idCardFront (身份证正面)
- files.idCardBack (身份证背面)
- files.resume (简历)"""

        # 动态构建字段列表（只包含有值的字段）
        lines = []
        flat_data = self._flatten_profile(profile_data)

        for path, value in flat_data.items():
            if value and str(value).strip():
                # 生成字段描述
                desc = self._get_field_description(path, value)
                # 对敏感信息脱敏显示
                display_value = self._mask_sensitive_value(path, value)
                lines.append(f"- {path} ({desc}) = {display_value}")

        if not lines:
            return "（用户尚未配置任何资料）"

        return "\n".join(lines)

    def _flatten_profile(self, data: Dict, prefix: str = "") -> Dict[str, Any]:
        """扁平化资料字典"""
        result = {}
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                result.update(self._flatten_profile(value, path))
            elif isinstance(value, list):
                if not value:
                    continue
                has_dict = any(isinstance(item, dict) for item in value)
                for index, item in enumerate(value):
                    item_path = f"{path}.{index}"
                    if isinstance(item, dict):
                        result.update(self._flatten_profile(item, item_path))
                    else:
                        result[item_path] = item
                if not has_dict:
                    result[path] = value
            else:
                if value is not None and str(value).strip():
                    result[path] = value
        return result

    def _get_field_description(self, path: str, value: Any) -> str:
        """根据字段路径生成描述"""
        descriptions = {
            "personal.name": "姓名",
            "personal.gender": "性别",
            "personal.birthday": "出生日期",
            "personal.idCard": "身份证号",
            "personal.phone": "手机号",
            "personal.email": "邮箱",
            "personal.ethnicity": "民族",
            "personal.politicalStatus": "政治面貌",
            "personal.maritalStatus": "婚姻状况",
            "personal.hometown": "籍贯",
            "personal.address": "地址",
            "personal.postalCode": "邮编",
            "education.degree": "学历",
            "education.school": "学校",
            "education.major": "专业",
            "education.enrollmentDate": "入学时间",
            "education.graduationDate": "毕业时间",
            "education.studyMode": "学习形式",
            "education.degreeType": "学位类型",
            "work.company": "公司",
            "work.department": "部门",
            "work.position": "职位",
            "work.startDate": "入职时间",
            "work.endDate": "离职时间",
            "work.responsibilities": "工作职责",
            "emergency.contactName": "紧急联系人",
            "emergency.contactPhone": "紧急联系电话",
            "emergency.relationship": "与联系人关系",
            "files.avatar": "证件照",
            "files.idCardFront": "身份证正面",
            "files.idCardBack": "身份证背面",
            "files.diploma": "毕业证",
            "files.degreeCert": "学位证",
            "files.resume": "简历",
        }

        if path.startswith("workHistory."):
            parts = path.split(".")
            if len(parts) >= 3 and parts[1].isdigit():
                index = int(parts[1]) + 1
                field_key = parts[2]
                field_labels = {
                    "company": "公司",
                    "department": "部门",
                    "position": "职位",
                    "startDate": "入职时间",
                    "endDate": "离职时间",
                    "responsibilities": "工作职责"
                }
                field_label = field_labels.get(field_key, field_key)
                return f"工作经历{index} {field_label}"

        if path in descriptions:
            return descriptions[path]

        # 自定义字段：尝试从路径推断描述
        parts = path.split(".")
        if len(parts) >= 2:
            return parts[-1]  # 返回最后一级作为描述

        return path

    def _mask_sensitive_value(self, path: str, value: Any) -> str:
        """对敏感信息脱敏"""
        sensitive_fields = ["idCard", "phone", "email", "password"]
        value_str = str(value)

        for field in sensitive_fields:
            if field.lower() in path.lower():
                if len(value_str) > 4:
                    return value_str[:2] + "***" + value_str[-2:]
                return "***"

        # 非敏感字段，截断过长的值
        if len(value_str) > 20:
            return value_str[:20] + "..."

        return value_str

    def suggest_field_value(self, field_info: Dict, profile_data: Dict) -> Optional[str]:
        """
        AI 建议字段填写值

        Args:
            field_info: 字段信息
            profile_data: 用户资料

        Returns:
            建议的填写值
        """
        if not self.is_available():
            return None

        prompt = f"""根据以下表单字段信息和用户资料，建议应该填写的值。

字段信息：
- 名称: {field_info.get('name', '')}
- ID: {field_info.get('id', '')}
- 标签: {field_info.get('label', '')}
- 占位符: {field_info.get('placeholder', '')}
- 类型: {field_info.get('type', 'text')}
- 选项: {field_info.get('options', [])}

用户资料：
{json.dumps(profile_data, ensure_ascii=False, indent=2)}

请直接返回应该填写的值，不要解释。如果无法确定，返回 "UNKNOWN"。"""

        messages = [{"role": "user", "content": prompt}]
        response = self._call_api(messages, max_tokens=200)

        if "error" in response:
            return None

        try:
            value = response.get("content", [{}])[0].get("text", "").strip()
            if value == "UNKNOWN":
                return None
            return value
        except Exception:
            return None

    def test_connection(self) -> Dict:
        """
        测试 API 连接

        Returns:
            测试结果
        """
        if not self.api_key:
            return {"success": False, "message": "未配置 API Key", "url": self.api_url}

        messages = [{"role": "user", "content": "请回复 OK"}]
        response = self._call_api(messages, max_tokens=10)

        if "error" in response:
            return {
                "success": False,
                "message": response["error"],
                "detail": response.get("detail", ""),
                "url": response.get("url", self.api_url)
            }

        try:
            text = response.get("content", [{}])[0].get("text", "")
            return {"success": True, "message": f"连接成功: {text}", "url": self.api_url}
        except Exception as e:
            return {"success": False, "message": str(e), "url": self.api_url}


class AIEnhancedMatcher:
    """AI 增强的字段匹配器"""

    def __init__(self, ai_service: ClaudeAIService, base_matcher):
        self.ai_service = ai_service
        self.base_matcher = base_matcher
        self._ai_cache = {}

    def match(self, field_info: Dict, use_ai: bool = True) -> Optional[str]:
        """匹配字段"""
        result = self.base_matcher.match(field_info)
        if result:
            return result

        if use_ai and self.ai_service.is_available():
            cache_key = f"{field_info.get('name', '')}_{field_info.get('id', '')}_{field_info.get('label', '')}"
            if cache_key in self._ai_cache:
                return self._ai_cache[cache_key]

        return None

    def batch_match(self, fields: List[Dict], page_html: str = "", profile_data: Optional[Dict] = None) -> Dict[str, str]:
        """批量匹配字段（使用 AI）

        Args:
            fields: 表单字段列表
            page_html: 页面 HTML
            profile_data: 用户资料数据（用于 AI 动态匹配自定义字段）

        Returns:
            字段匹配结果字典
        """
        result = {}

        unmatched = []
        for field in fields:
            field_key = field.get('name') or field.get('id') or str(field.get('index', ''))
            match = self.base_matcher.match({
                'name': field.get('name', ''),
                'id': field.get('id', ''),
                'label': field.get('label', ''),
                'placeholder': field.get('placeholder', ''),
                'aria_label': field.get('ariaLabel', ''),
                'class': field.get('className', '')
            })
            if match:
                result[field_key] = match
            else:
                unmatched.append(field)

        if unmatched and self.ai_service.is_available():
            ai_result = self.ai_service.analyze_form_fields(page_html, unmatched, profile_data)
            ai_mappings = ai_result.get('field_mappings', {})
            for field_key, profile_path in ai_mappings.items():
                if profile_path and profile_path != 'unknown':
                    result[field_key] = profile_path
                    self._ai_cache[field_key] = profile_path

        return result
