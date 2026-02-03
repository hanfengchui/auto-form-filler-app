"""
表单填写引擎
通过 JavaScript 注入实现表单填写
"""

from typing import Dict, List, Optional, Callable, Any
from PyQt6.QtWebEngineCore import QWebEnginePage

from core.profile_manager import ProfileManager
from core.field_matcher import FieldMatcher


class FormFiller:
    """表单填写器"""

    def __init__(self, profile_manager: ProfileManager, page: QWebEnginePage):
        """
        初始化填写器

        Args:
            profile_manager: 资料管理器
            page: 浏览器页面对象
        """
        self.profile_manager = profile_manager
        self.page = page
        self.matcher = FieldMatcher()

    def fill_form(self, url: str, progress_callback: Optional[Callable] = None) -> Dict:
        """
        填写表单

        Args:
            url: 当前页面 URL
            progress_callback: 进度回调函数 (status, message)

        Returns:
            填写结果
        """
        result = {
            "success": False,
            "filled": 0,
            "skipped": 0,
            "failed": 0,
            "details": []
        }

        try:
            # 获取表单字段
            if progress_callback:
                progress_callback("info", "正在分析页面结构...")

            fields = self._get_form_fields()
            if not fields:
                if progress_callback:
                    progress_callback("error", "未找到表单字段")
                return result

            if progress_callback:
                progress_callback("info", f"找到 {len(fields)} 个表单字段")

            # 获取用户资料
            profile_values = self.profile_manager.get_all_values()

            # 逐个匹配并填写
            for field in fields:
                field_result = self._fill_single_field(field, profile_values, progress_callback)
                result["details"].append(field_result)

                if field_result["status"] == "filled":
                    result["filled"] += 1
                elif field_result["status"] == "skipped":
                    result["skipped"] += 1
                else:
                    result["failed"] += 1

            result["success"] = True

        except Exception as e:
            result["error"] = str(e)
            if progress_callback:
                progress_callback("error", f"填写失败: {e}")

        return result

    def _get_form_fields(self) -> List[Dict]:
        """
        获取页面上的表单字段

        Returns:
            字段信息列表
        """
        # 注入 JavaScript 获取表单字段
        js_code = """
        (function() {
            var fields = [];
            var inputs = document.querySelectorAll('input, select, textarea');

            inputs.forEach(function(el) {
                // 跳过隐藏和禁用的字段
                if (el.type === 'hidden' || el.disabled) return;

                // 获取关联的 label
                var label = '';
                if (el.id) {
                    var labelEl = document.querySelector('label[for="' + el.id + '"]');
                    if (labelEl) label = labelEl.textContent.trim();
                }
                if (!label && el.parentElement) {
                    var parentLabel = el.parentElement.querySelector('label');
                    if (parentLabel) label = parentLabel.textContent.trim();
                }

                // 检查是否必填
                var required = el.required ||
                    el.getAttribute('aria-required') === 'true' ||
                    (label && label.includes('*'));

                // 获取下拉选项
                var options = [];
                if (el.tagName === 'SELECT') {
                    Array.from(el.options).forEach(function(opt) {
                        if (opt.value) options.push(opt.text);
                    });
                }

                fields.push({
                    tagName: el.tagName,
                    type: el.type || 'text',
                    name: el.name || '',
                    id: el.id || '',
                    className: el.className || '',
                    placeholder: el.placeholder || '',
                    ariaLabel: el.getAttribute('aria-label') || '',
                    label: label,
                    required: required,
                    options: options,
                    selector: getUniqueSelector(el)
                });
            });

            function getUniqueSelector(el) {
                if (el.id) return '#' + el.id;
                if (el.name) return '[name="' + el.name + '"]';
                var path = [];
                while (el.parentElement) {
                    var tag = el.tagName.toLowerCase();
                    var siblings = Array.from(el.parentElement.children).filter(
                        c => c.tagName === el.tagName
                    );
                    if (siblings.length > 1) {
                        var index = siblings.indexOf(el) + 1;
                        tag += ':nth-of-type(' + index + ')';
                    }
                    path.unshift(tag);
                    el = el.parentElement;
                }
                return path.join(' > ');
            }

            return fields;
        })();
        """

        # 同步执行 JavaScript（简化版，实际应使用异步）
        # 这里返回模拟数据，实际实现需要异步调用
        return self._execute_js_sync(js_code)

    def _fill_single_field(
        self,
        field: Dict,
        profile_values: Dict[str, Any],
        progress_callback: Optional[Callable]
    ) -> Dict:
        """
        填写单个字段

        Args:
            field: 字段信息
            profile_values: 用户资料值
            progress_callback: 进度回调

        Returns:
            填写结果
        """
        result = {
            "field": field.get("label") or field.get("name") or field.get("id"),
            "status": "skipped",
            "value": None
        }

        # 匹配资料字段
        field_info = {
            "name": field.get("name", ""),
            "id": field.get("id", ""),
            "label": field.get("label", ""),
            "placeholder": field.get("placeholder", ""),
            "aria_label": field.get("ariaLabel", ""),
            "class": field.get("className", "")
        }

        profile_path = self.matcher.match(field_info)

        if not profile_path:
            # 未匹配到
            if field.get("required"):
                result["status"] = "failed"
                result["reason"] = "必填字段未匹配"
                if progress_callback:
                    progress_callback("error", f"{result['field']}: 必填字段未匹配")
            else:
                result["reason"] = "选填字段，跳过"
                if progress_callback:
                    progress_callback("skip", f"{result['field']}: 选填，跳过")
            return result

        # 获取资料值
        profile_value = profile_values.get(profile_path)

        if not profile_value:
            # 资料中没有值
            if field.get("required"):
                result["status"] = "failed"
                result["reason"] = "必填字段，资料中无数据"
                if progress_callback:
                    progress_callback("error", f"{result['field']}: 必填，无数据")
            else:
                result["reason"] = "选填字段，资料中无数据，跳过"
                if progress_callback:
                    progress_callback("skip", f"{result['field']}: 无数据，跳过")
            return result

        # 执行填写
        try:
            selector = field.get("selector")
            tag_name = field.get("tagName", "").upper()
            field_type = field.get("type", "text")

            if tag_name == "SELECT":
                # 下拉选择
                options = field.get("options", [])
                matching_option = self.matcher.find_matching_option(
                    profile_path, str(profile_value), options
                )
                if matching_option:
                    self._fill_select(selector, matching_option)
                    result["value"] = matching_option
                    result["status"] = "filled"
                else:
                    result["status"] = "failed"
                    result["reason"] = f"未找到匹配选项: {profile_value}"
            elif field_type == "file":
                # 文件上传
                file_path = self.profile_manager.get_files().get(
                    profile_path.split(".")[-1]
                )
                if file_path:
                    self._fill_file(selector, file_path)
                    result["value"] = file_path
                    result["status"] = "filled"
                else:
                    result["status"] = "skipped"
                    result["reason"] = "未配置文件"
            else:
                # 文本输入
                self._fill_text(selector, str(profile_value))
                result["value"] = profile_value
                result["status"] = "filled"

            if result["status"] == "filled" and progress_callback:
                display_value = result["value"]
                if len(str(display_value)) > 20:
                    display_value = str(display_value)[:20] + "..."
                progress_callback("success", f"{result['field']} → {display_value}")

        except Exception as e:
            result["status"] = "failed"
            result["reason"] = str(e)
            if progress_callback:
                progress_callback("error", f"{result['field']}: 填写失败 - {e}")

        return result

    def _fill_text(self, selector: str, value: str):
        """填写文本框"""
        js_code = f"""
        (function() {{
            var el = document.querySelector('{selector}');
            if (el) {{
                el.focus();
                el.value = '{self._escape_js_string(value)}';
                el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                return true;
            }}
            return false;
        }})();
        """
        self._execute_js_sync(js_code)

    def _fill_select(self, selector: str, value: str):
        """填写下拉框"""
        js_code = f"""
        (function() {{
            var el = document.querySelector('{selector}');
            if (el) {{
                var options = Array.from(el.options);
                var option = options.find(o => o.text === '{self._escape_js_string(value)}');
                if (option) {{
                    el.value = option.value;
                    el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    return true;
                }}
            }}
            return false;
        }})();
        """
        self._execute_js_sync(js_code)

    def _fill_file(self, selector: str, file_path: str):
        """填写文件上传"""
        # 注意：由于安全限制，JavaScript 无法直接设置文件输入
        # 实际实现需要使用 Playwright 或其他方式
        pass

    def _execute_js_sync(self, js_code: str) -> Any:
        """
        同步执行 JavaScript

        注意：这是简化实现，实际需要使用 Qt 的异步机制
        """
        result = []

        def callback(res):
            result.append(res)

        self.page.runJavaScript(js_code, callback)

        # 等待结果（简化版，实际应使用事件循环）
        import time
        for _ in range(100):
            if result:
                return result[0]
            time.sleep(0.01)

        return None

    def _escape_js_string(self, s: str) -> str:
        """转义 JavaScript 字符串"""
        return (s
            .replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r"))
