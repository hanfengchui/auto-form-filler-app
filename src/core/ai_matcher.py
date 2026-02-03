"""
AI 智能字段匹配器
使用大语言模型智能识别表单字段并匹配用户资料
"""

import json
import re
from typing import Dict, List, Optional, Any
import requests


class AIFieldMatcher:
    """AI 智能字段匹配器"""

    def __init__(self, api_key: str = "", api_base: str = "", model: str = ""):
        """
        初始化 AI 匹配器

        Args:
            api_key: API 密钥
            api_base: API 基础地址
            model: 模型名称
        """
        self.api_key = api_key
        self.api_base = api_base or "https://api.openai.com/v1"
        self.model = model or "gpt-3.5-turbo"
        self._enabled = bool(api_key)

    def is_enabled(self) -> bool:
        """检查 AI 功能是否启用"""
        return self._enabled

    def set_config(self, api_key: str, api_base: str = "", model: str = ""):
        """设置 API 配置"""
        self.api_key = api_key
        if api_base:
            self.api_base = api_base
        if model:
            self.model = model
        self._enabled = bool(api_key)

    def match_fields(self, fields: List[Dict], profile: Dict) -> Dict[str, Any]:
        """
        使用 AI 智能匹配表单字段到用户资料

        Args:
            fields: 表单字段列表，每个字段包含 name, id, label, placeholder, options 等
            profile: 用户资料字典

        Returns:
            匹配结果，格式: {field_index: {"profile_path": "xxx", "value": "xxx", "confidence": 0.9}}
        """
        if not self._enabled:
            return {}

        # 构建提示词
        prompt = self._build_matching_prompt(fields, profile)

        try:
            response = self._call_api(prompt)
            return self._parse_matching_response(response, fields, profile)
        except Exception as e:
            print(f"[AI] 匹配失败: {e}")
            return {}

    def select_best_option(self, field_name: str, profile_value: str, options: List[str]) -> Optional[str]:
        """
        使用 AI 智能选择下拉框最佳选项

        Args:
            field_name: 字段名称
            profile_value: 用户资料中的值
            options: 下拉框选项列表

        Returns:
            最佳匹配的选项，未找到返回 None
        """
        if not self._enabled or not options:
            return None

        prompt = self._build_option_prompt(field_name, profile_value, options)

        try:
            response = self._call_api(prompt)
            return self._parse_option_response(response, options)
        except Exception as e:
            print(f"[AI] 选项匹配失败: {e}")
            return None

    def _build_matching_prompt(self, fields: List[Dict], profile: Dict) -> str:
        """构建字段匹配提示词"""
        # 简化字段信息
        fields_info = []
        for i, field in enumerate(fields):
            field_desc = {
                "index": i,
                "label": field.get('label', ''),
                "name": field.get('name', ''),
                "id": field.get('id', ''),
                "placeholder": field.get('placeholder', ''),
                "type": field.get('type', 'text'),
                "tagName": field.get('tagName', 'INPUT')
            }
            # 如果是下拉框，添加选项
            if field.get('tagName', '').upper() == 'SELECT':
                options = [opt.get('text', '') for opt in field.get('options', [])][:10]
                field_desc["options"] = options
            fields_info.append(field_desc)

        # 扁平化用户资料
        flat_profile = self._flatten_profile(profile)

        prompt = f"""你是一个智能表单填写助手。请分析以下表单字段，并将它们与用户资料进行匹配。

## 表单字段
```json
{json.dumps(fields_info, ensure_ascii=False, indent=2)}
```

## 用户资料
```json
{json.dumps(flat_profile, ensure_ascii=False, indent=2)}
```

## 任务
请为每个表单字段找到最匹配的用户资料字段。返回 JSON 格式：

```json
{{
  "matches": [
    {{"field_index": 0, "profile_path": "personal.name", "value": "张三", "confidence": 0.95}},
    {{"field_index": 1, "profile_path": "personal.phone", "value": "13800138000", "confidence": 0.9}}
  ]
}}
```

注意：
1. 只返回有把握匹配的字段（confidence >= 0.7）
2. 对于下拉框，value 应该是选项列表中最匹配的选项文本
3. 如果字段无法匹配，不要包含在结果中
4. 只返回 JSON，不要其他文字"""

        return prompt

    def _build_option_prompt(self, field_name: str, profile_value: str, options: List[str]) -> str:
        """构建选项匹配提示词"""
        prompt = f"""你是一个智能表单填写助手。请为下拉框选择最合适的选项。

## 字段名称
{field_name}

## 用户资料值
{profile_value}

## 可选选项
{json.dumps(options, ensure_ascii=False)}

## 任务
请选择最匹配用户资料值的选项。只返回选项的完整文本，不要其他内容。
如果没有合适的选项，返回 "NONE"。

例如：
- 用户值 "江苏"，选项 ["请选择", "江苏省", "浙江省"]，应返回：江苏省
- 用户值 "汉族"，选项 ["请选择", "汉", "满", "回"]，应返回：汉
- 用户值 "群众"，选项 ["中共党员", "共青团员", "群众"]，应返回：群众"""

        return prompt

    def _call_api(self, prompt: str) -> str:
        """调用 AI API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是一个精确的表单填写助手，只返回要求的格式，不添加额外解释。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        url = f"{self.api_base.rstrip('/')}/chat/completions"
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        return result['choices'][0]['message']['content']

    def _parse_matching_response(self, response: str, fields: List[Dict], profile: Dict) -> Dict[str, Any]:
        """解析匹配响应"""
        result = {}

        try:
            # 提取 JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if not json_match:
                return result

            data = json.loads(json_match.group())
            matches = data.get('matches', [])

            flat_profile = self._flatten_profile(profile)

            for match in matches:
                field_index = match.get('field_index')
                profile_path = match.get('profile_path', '')
                value = match.get('value', '')
                confidence = match.get('confidence', 0)

                if field_index is not None and confidence >= 0.7:
                    # 验证 profile_path 存在
                    if profile_path in flat_profile or value:
                        result[str(field_index)] = {
                            'profile_path': profile_path,
                            'value': value or flat_profile.get(profile_path, ''),
                            'confidence': confidence
                        }

        except json.JSONDecodeError as e:
            print(f"[AI] JSON 解析失败: {e}")

        return result

    def _parse_option_response(self, response: str, options: List[str]) -> Optional[str]:
        """解析选项响应"""
        response = response.strip()

        if response == "NONE" or not response:
            return None

        # 精确匹配
        if response in options:
            return response

        # 模糊匹配
        response_lower = response.lower()
        for option in options:
            if option.lower() == response_lower:
                return option
            if response_lower in option.lower() or option.lower() in response_lower:
                return option

        return None

    def _flatten_profile(self, profile: Dict, prefix: str = "") -> Dict[str, str]:
        """扁平化用户资料"""
        result = {}

        for key, value in profile.items():
            path = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                # 特殊处理自定义字段
                if key == 'custom':
                    for custom_key, custom_data in value.items():
                        if isinstance(custom_data, dict):
                            custom_name = custom_data.get('name', custom_key)
                            custom_value = custom_data.get('value', '')
                            if custom_value:
                                result[f"custom.{custom_name}"] = str(custom_value)
                else:
                    result.update(self._flatten_profile(value, path))
            elif isinstance(value, list):
                if value:
                    result[path] = ', '.join(str(v) for v in value)
            elif value:
                result[path] = str(value)

        return result


class AIFormFiller:
    """AI 智能表单填写器"""

    def __init__(self, ai_matcher: AIFieldMatcher):
        self.ai_matcher = ai_matcher

    def analyze_and_fill(
        self,
        fields: List[Dict],
        profile: Dict,
        traditional_matches: Dict[int, Dict]
    ) -> Dict[int, Dict]:
        """
        结合传统匹配和 AI 匹配，返回最终的填写方案

        Args:
            fields: 表单字段列表
            profile: 用户资料
            traditional_matches: 传统匹配结果 {field_index: {"profile_path": "xxx", "value": "xxx"}}

        Returns:
            最终匹配结果
        """
        result = dict(traditional_matches)

        if not self.ai_matcher.is_enabled():
            return result

        # 找出未匹配的字段
        unmatched_indices = []
        for i, field in enumerate(fields):
            if i not in result:
                unmatched_indices.append(i)

        if not unmatched_indices:
            return result

        # 只对未匹配的字段使用 AI
        unmatched_fields = [fields[i] for i in unmatched_indices]
        ai_matches = self.ai_matcher.match_fields(unmatched_fields, profile)

        # 合并 AI 匹配结果
        for local_idx, match_info in ai_matches.items():
            original_idx = unmatched_indices[int(local_idx)]
            result[original_idx] = {
                'profile_path': match_info['profile_path'],
                'value': match_info['value'],
                'ai_matched': True,
                'confidence': match_info.get('confidence', 0.8)
            }

        return result

    def smart_select_option(
        self,
        field_name: str,
        profile_value: str,
        options: List[str],
        traditional_match: Optional[str]
    ) -> Optional[str]:
        """
        智能选择下拉框选项

        Args:
            field_name: 字段名称
            profile_value: 用户资料值
            options: 选项列表
            traditional_match: 传统匹配结果

        Returns:
            最佳选项
        """
        # 如果传统匹配成功，直接使用
        if traditional_match:
            return traditional_match

        # 使用 AI 匹配
        if self.ai_matcher.is_enabled():
            return self.ai_matcher.select_best_option(field_name, profile_value, options)

        return None
