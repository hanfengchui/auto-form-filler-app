"""
增强版表单填写引擎
使用 Playwright 实现可靠的表单填写和文件上传
支持 AI 智能识别和填写
"""

from typing import Dict, List, Optional, Callable, Any
from pathlib import Path

from core.profile_manager import ProfileManager
from core.field_matcher import FieldMatcher
from browser.browser_service import BrowserService


class FormFillerEngine:
    """增强版表单填写引擎"""

    def __init__(self, profile_manager: ProfileManager, browser_service: BrowserService, ai_service=None):
        """
        初始化填写引擎

        Args:
            profile_manager: 资料管理器
            browser_service: 浏览器服务
            ai_service: AI 服务（可选，用于智能填写）
        """
        self.profile_manager = profile_manager
        self.browser_service = browser_service
        self.ai_service = ai_service

        # 获取自定义字段配置并传递给匹配器
        custom_fields = profile_manager.data.get('custom', {})
        self.matcher = FieldMatcher(custom_fields=custom_fields)

        # AI 匹配缓存
        self._ai_match_cache = {}

    def analyze_page(self) -> Dict:
        """
        分析当前页面的表单结构

        Returns:
            页面分析结果
        """
        fields = self.browser_service.get_form_fields()

        analysis = {
            'url': self.browser_service.get_url(),
            'title': self.browser_service.get_title(),
            'total_fields': len(fields),
            'text_fields': [],
            'select_fields': [],
            'file_fields': [],
            'other_fields': [],
            'matched_fields': [],
            'unmatched_fields': []
        }

        profile_values = self.profile_manager.get_all_values()

        for field in fields:
            field_type = field.get('type', 'text').lower()
            tag_name = field.get('tagName', '').upper()

            # 分类字段
            if field_type == 'file':
                analysis['file_fields'].append(field)
            elif tag_name == 'SELECT':
                analysis['select_fields'].append(field)
            elif field_type in ['text', 'email', 'tel', 'number', 'date', 'password']:
                analysis['text_fields'].append(field)
            else:
                analysis['other_fields'].append(field)

            # 匹配资料字段
            field_info = {
                'name': field.get('name', ''),
                'id': field.get('id', ''),
                'label': field.get('label', ''),
                'placeholder': field.get('placeholder', ''),
                'aria_label': field.get('ariaLabel', ''),
                'class': field.get('className', '')
            }

            # 调试：打印每个字段的信息
            field_label = field.get('label', '') or field.get('name', '') or field.get('id', '') or '未知'
            print(f"[DEBUG] 分析字段: {field_label}, tag={tag_name}, type={field_type}")
            print(f"[DEBUG]   field_info: name={field_info['name']}, id={field_info['id']}, label={field_info['label']}, placeholder={field_info['placeholder']}")

            profile_path = self.matcher.match(field_info)
            if profile_path:
                field['matched_profile_path'] = profile_path
                field['profile_value'] = profile_values.get(profile_path, '')
                analysis['matched_fields'].append(field)
                print(f"[DEBUG]   -> 匹配成功: {profile_path} = {field['profile_value']}")
            else:
                # 保存字段信息供后续 AI 匹配使用
                field['field_info'] = field_info
                analysis['unmatched_fields'].append(field)
                print(f"[DEBUG]   -> 未匹配")

        # 如果启用了 AI 服务，尝试对未匹配字段进行 AI 智能匹配
        if self.ai_service and self.ai_service.is_available() and analysis['unmatched_fields']:
            print(f"[AI] 正在对 {len(analysis['unmatched_fields'])} 个未匹配字段进行 AI 智能识别...")
            ai_matched = self._ai_match_fields(analysis['unmatched_fields'], profile_values)

            # 将 AI 匹配成功的字段移到已匹配列表
            still_unmatched = []
            for field in analysis['unmatched_fields']:
                field_key = field.get('name') or field.get('id') or str(field.get('index', ''))
                if field_key in ai_matched:
                    match_info = ai_matched[field_key]
                    field['matched_profile_path'] = match_info['profile_path']
                    field['profile_value'] = match_info['value']
                    field['ai_matched'] = True
                    analysis['matched_fields'].append(field)
                    print(f"[AI]   -> AI 匹配成功: {field_key} -> {match_info['profile_path']}")
                else:
                    still_unmatched.append(field)

            analysis['unmatched_fields'] = still_unmatched

        return analysis

    def _ai_match_fields(self, unmatched_fields: List[Dict], profile_values: Dict) -> Dict[str, Dict]:
        """
        使用 AI 智能匹配未识别的字段

        Args:
            unmatched_fields: 未匹配的字段列表
            profile_values: 用户资料值

        Returns:
            AI 匹配结果 {field_key: {"profile_path": "xxx", "value": "xxx"}}
        """
        result = {}

        if not self.ai_service or not self.ai_service.is_available():
            return result

        try:
            # 调用 AI 服务分析字段
            page_html = ""  # 可以传入简化的 HTML
            ai_result = self.ai_service.analyze_form_fields(
                page_html,
                unmatched_fields,
                self.profile_manager.data
            )

            if 'error' in ai_result:
                print(f"[AI] 分析失败: {ai_result['error']}")
                return result

            field_mappings = ai_result.get('field_mappings', {})

            for field_key, profile_path in field_mappings.items():
                if profile_path and profile_path != 'unknown':
                    value = profile_values.get(profile_path, '')
                    if value:
                        result[field_key] = {
                            'profile_path': profile_path,
                            'value': value
                        }
                        # 缓存 AI 匹配结果
                        self._ai_match_cache[field_key] = profile_path

        except Exception as e:
            print(f"[AI] 匹配出错: {e}")

        return result

    def fill_form(self, progress_callback: Optional[Callable] = None) -> Dict:
        """
        填写表单

        Args:
            progress_callback: 进度回调函数 (status, message)

        Returns:
            填写结果
        """
        result = {
            'success': False,
            'filled': 0,
            'skipped': 0,
            'failed': 0,
            'uploaded': 0,
            'details': []
        }

        try:
            # 分析页面
            if progress_callback:
                progress_callback('info', '正在分析页面结构...')

            analysis = self.analyze_page()

            if progress_callback:
                progress_callback('info', f"找到 {analysis['total_fields']} 个表单字段，匹配 {len(analysis['matched_fields'])} 个")

            # 获取用户资料和文件
            profile_values = self.profile_manager.get_all_values()
            files = self.profile_manager.get_files()

            # 填写已匹配的字段
            for field in analysis['matched_fields']:
                field_result = self._fill_field(field, profile_values, files, progress_callback)
                result['details'].append(field_result)

                if field_result['status'] == 'filled':
                    result['filled'] += 1
                elif field_result['status'] == 'uploaded':
                    result['uploaded'] += 1
                elif field_result['status'] == 'skipped':
                    result['skipped'] += 1
                else:
                    result['failed'] += 1

            # 处理未匹配的必填字段
            for field in analysis['unmatched_fields']:
                if field.get('required'):
                    field_name = field.get('label') or field.get('name') or field.get('id') or '未知字段'
                    result['details'].append({
                        'field': field_name,
                        'status': 'unmatched',
                        'reason': '必填字段未匹配，需手动填写'
                    })
                    if progress_callback:
                        progress_callback('warning', f"⚠️ {field_name}: 必填字段未匹配")

            result['success'] = True

        except Exception as e:
            result['error'] = str(e)
            if progress_callback:
                progress_callback('error', f'填写失败: {e}')

        return result

    def _fill_field(
        self,
        field: Dict,
        profile_values: Dict[str, Any],
        files: Dict[str, str],
        progress_callback: Optional[Callable]
    ) -> Dict:
        """填写单个字段"""
        field_name = field.get('label') or field.get('name') or field.get('id') or '未知字段'
        profile_path = field.get('matched_profile_path', '')
        field_type = field.get('type', 'text').lower()
        tag_name = field.get('tagName', '').upper()

        result = {
            'field': field_name,
            'profile_path': profile_path,
            'status': 'skipped',
            'value': None
        }

        # 构建选择器
        selector = self._build_selector(field)
        if not selector:
            result['status'] = 'failed'
            result['reason'] = '无法定位字段'
            return result

        try:
            # 文件上传
            if field_type == 'file':
                return self._handle_file_upload(field, files, selector, progress_callback)

            # 获取资料值
            profile_value = profile_values.get(profile_path)
            if not profile_value:
                if field.get('required'):
                    result['status'] = 'failed'
                    result['reason'] = '必填字段，资料中无数据'
                    if progress_callback:
                        progress_callback('error', f"❌ {field_name}: 必填字段无数据")
                else:
                    result['reason'] = '选填字段，无数据，跳过'
                    if progress_callback:
                        progress_callback('skip', f"⏭️ {field_name}: 无数据，跳过")
                return result

            # 下拉选择
            if tag_name == 'SELECT':
                options = [opt['text'] for opt in field.get('options', [])]
                print(f"[DEBUG] 下拉框 {field_name}: profile_path={profile_path}, value={profile_value}, options={options[:5]}...")

                # 先尝试传统匹配
                matching_option = self.matcher.find_matching_option(profile_path, str(profile_value), options)

                # 如果传统匹配失败且启用了 AI，尝试 AI 智能选择
                if not matching_option and self.ai_service and self.ai_service.is_available():
                    print(f"[AI] 传统匹配失败，尝试 AI 智能选择...")
                    matching_option = self._ai_select_option(field_name, str(profile_value), options)

                print(f"[DEBUG] 匹配结果: {matching_option}")
                if matching_option:
                    success = self.browser_service.select_option(selector, matching_option)
                    if success:
                        result['status'] = 'filled'
                        result['value'] = matching_option
                        if progress_callback:
                            ai_tag = " (AI)" if field.get('ai_matched') else ""
                            progress_callback('success', f"[OK] {field_name} -> {matching_option}{ai_tag}")
                    else:
                        result['status'] = 'failed'
                        result['reason'] = '选择失败'
                        if progress_callback:
                            progress_callback('error', f"[FAIL] {field_name}: 选择失败")
                else:
                    result['status'] = 'failed'
                    result['reason'] = f"未找到匹配选项: {profile_value} (可选: {options[:3]}...)"
                    if progress_callback:
                        progress_callback('warning', f"[WARN] {field_name}: 未找到匹配选项 '{profile_value}'")

            # 单选框/复选框
            elif field_type in ['radio', 'checkbox']:
                success = self.browser_service.click_radio(selector)
                if success:
                    result['status'] = 'filled'
                    result['value'] = True
                    if progress_callback:
                        progress_callback('success', f"✅ {field_name} → 已选中")
                else:
                    result['status'] = 'failed'
                    result['reason'] = '点击失败'

            # 文本输入
            else:
                value_str = str(profile_value)
                success = self.browser_service.fill_text(selector, value_str)
                if success:
                    result['status'] = 'filled'
                    result['value'] = value_str
                    display_value = value_str[:20] + '...' if len(value_str) > 20 else value_str
                    if progress_callback:
                        progress_callback('success', f"✅ {field_name} → {display_value}")
                else:
                    result['status'] = 'failed'
                    result['reason'] = '填写失败'

        except Exception as e:
            result['status'] = 'failed'
            result['reason'] = str(e)
            if progress_callback:
                progress_callback('error', f"❌ {field_name}: {e}")

        return result

    def _handle_file_upload(
        self,
        field: Dict,
        files: Dict[str, str],
        selector: str,
        progress_callback: Optional[Callable]
    ) -> Dict:
        """处理文件上传"""
        field_name = field.get('label') or field.get('name') or field.get('id') or '文件上传'
        profile_path = field.get('matched_profile_path', '')

        result = {
            'field': field_name,
            'profile_path': profile_path,
            'status': 'skipped',
            'value': None
        }

        # 从 profile_path 提取文件类型
        # 如 files.avatar -> avatar
        file_key = profile_path.split('.')[-1] if profile_path else ''
        file_path = files.get(file_key)

        if not file_path:
            if field.get('required'):
                result['status'] = 'failed'
                result['reason'] = '必填文件未配置'
                if progress_callback:
                    progress_callback('error', f"❌ {field_name}: 必填文件未配置")
            else:
                result['reason'] = '选填文件，未配置，跳过'
                if progress_callback:
                    progress_callback('skip', f"⏭️ {field_name}: 未配置文件，跳过")
            return result

        # 检查文件是否存在
        if not Path(file_path).exists():
            result['status'] = 'failed'
            result['reason'] = f'文件不存在: {file_path}'
            if progress_callback:
                progress_callback('error', f"❌ {field_name}: 文件不存在")
            return result

        # 上传文件
        try:
            success = self.browser_service.upload_file(selector, file_path)
            if success:
                result['status'] = 'uploaded'
                result['value'] = file_path
                file_name = Path(file_path).name
                if progress_callback:
                    progress_callback('success', f"📎 {field_name} → {file_name}")
            else:
                result['status'] = 'failed'
                result['reason'] = '上传失败'
                if progress_callback:
                    progress_callback('error', f"❌ {field_name}: 上传失败")
        except Exception as e:
            result['status'] = 'failed'
            result['reason'] = str(e)
            if progress_callback:
                progress_callback('error', f"❌ {field_name}: {e}")

        return result

    def _build_selector(self, field: Dict) -> Optional[str]:
        """构建 CSS 选择器"""
        if field.get('id'):
            return f"#{field['id']}"
        if field.get('name'):
            return f"[name=\"{field['name']}\"]"
        # 使用索引作为后备
        if 'index' in field:
            tag = field.get('tagName', 'input').lower()
            return f"{tag}:nth-of-type({field['index'] + 1})"
        return None

    def _ai_select_option(self, field_name: str, profile_value: str, options: List[str]) -> Optional[str]:
        """
        使用 AI 智能选择下拉框选项

        Args:
            field_name: 字段名称
            profile_value: 用户资料中的值
            options: 下拉框选项列表

        Returns:
            最佳匹配的选项，未找到返回 None
        """
        if not self.ai_service or not self.ai_service.is_available():
            return None

        if not options or not profile_value:
            return None

        try:
            # 构建简洁的提示词
            prompt = f"""为下拉框选择最合适的选项。

字段: {field_name}
用户值: {profile_value}
选项: {options[:20]}

规则:
1. 选择与用户值最匹配的选项
2. 只返回选项的完整文本，不要其他内容
3. 如果没有合适选项，返回 NONE

示例:
- 用户值"江苏"，选项["请选择","江苏省","浙江省"] -> 江苏省
- 用户值"汉族"，选项["汉","满","回"] -> 汉
- 用户值"群众"，选项["中共党员","团员","群众"] -> 群众"""

            # 调用 AI
            messages = [{"role": "user", "content": prompt}]
            response = self.ai_service._call_api(messages, max_tokens=50)

            if "error" in response:
                print(f"[AI] 选项匹配失败: {response['error']}")
                return None

            # 解析响应
            text = response.get("content", [{}])[0].get("text", "").strip()

            if text == "NONE" or not text:
                return None

            # 验证返回的选项是否在列表中
            if text in options:
                print(f"[AI] 智能选择成功: {text}")
                return text

            # 模糊匹配
            text_lower = text.lower()
            for option in options:
                if option.lower() == text_lower:
                    print(f"[AI] 智能选择成功(模糊): {option}")
                    return option
                if text_lower in option.lower() or option.lower() in text_lower:
                    print(f"[AI] 智能选择成功(包含): {option}")
                    return option

            print(f"[AI] AI 返回的选项 '{text}' 不在选项列表中")
            return None

        except Exception as e:
            print(f"[AI] 选项匹配出错: {e}")
            return None


    # ==================== 社会关系/家庭成员表格填充 ====================

    def fill_family_table(self, progress_callback: Optional[Callable] = None) -> Dict:
        """
        填充社会关系/家庭成员表格

        自动检测页面上的表格，点击添加按钮，逐行填充家庭成员信息

        Args:
            progress_callback: 进度回调函数 (status, message)

        Returns:
            填写结果
        """
        result = {
            'success': False,
            'rows_added': 0,
            'rows_filled': 0,
            'failed': 0,
            'details': []
        }

        try:
            # 获取家庭成员数据
            family_data = self.profile_manager.data.get('family', [])
            if not family_data:
                if progress_callback:
                    progress_callback('warning', '未配置家庭成员数据，请先在资料管理中添加')
                result['error'] = '未配置家庭成员数据'
                return result

            if progress_callback:
                progress_callback('info', f'准备填充 {len(family_data)} 条家庭成员记录...')

            # 字段映射：profile 字段 -> 表格列名关键词
            field_mapping = {
                'relation': ['称谓', '关系', '与本人关系', '称呼'],
                'name': ['姓名', '名字'],
                'politicalStatus': ['政治面貌', '政治'],
                'age': ['年龄'],
                'company': ['工作单位', '单位', '公司'],
                'position': ['身份', '职务', '职位', '岗位']
            }

            # 逐个添加家庭成员
            for idx, member in enumerate(family_data):
                member_name = member.get('name', f'成员{idx+1}')
                if progress_callback:
                    progress_callback('info', f'正在添加第 {idx+1} 条记录: {member_name}')

                # 1. 点击添加按钮
                add_clicked = self._click_add_button()
                if not add_clicked:
                    if progress_callback:
                        progress_callback('error', f'无法找到添加按钮，尝试直接填充现有行')

                result['rows_added'] += 1

                # 2. 等待新行出现并填充
                import time
                time.sleep(0.5)  # 等待 DOM 更新

                # 3. 填充该行数据
                row_result = self._fill_table_row(idx, member, field_mapping, progress_callback)
                result['details'].append(row_result)

                if row_result.get('success'):
                    result['rows_filled'] += 1
                    if progress_callback:
                        progress_callback('success', f'✅ 已填充: {member_name}')
                else:
                    result['failed'] += 1
                    if progress_callback:
                        progress_callback('error', f'❌ 填充失败: {member_name} - {row_result.get("error", "未知错误")}')

                # 短暂延迟，避免操作过快
                time.sleep(0.3)

            result['success'] = result['rows_filled'] > 0

            if progress_callback:
                progress_callback('info', f'完成！成功填充 {result["rows_filled"]}/{len(family_data)} 条记录')

        except Exception as e:
            result['error'] = str(e)
            if progress_callback:
                progress_callback('error', f'填充家庭成员表格失败: {e}')

        return result

    def _click_add_button(self) -> bool:
        """
        点击表格的添加按钮

        Returns:
            是否成功点击
        """
        # 常见的添加按钮选择器
        add_button_selectors = [
            # 文本匹配
            "button:has-text('添加')",
            "a:has-text('添加')",
            "span:has-text('添加')",
            "div:has-text('添加'):not(:has(*))",  # 叶子节点
            # 类名匹配
            ".add-btn",
            ".btn-add",
            "[class*='add']",
            # Element UI / Ant Design 常见按钮
            ".el-button:has-text('添加')",
            ".ant-btn:has-text('添加')",
            # 图标按钮
            "button .el-icon-plus",
            "button .anticon-plus",
            # 通用
            "[onclick*='add']",
            "[onclick*='Add']",
        ]

        try:
            # 使用 JavaScript 查找并点击添加按钮
            clicked = self.browser_service.execute_js("""
                () => {
                    // 查找包含"添加"文本的可点击元素
                    const keywords = ['添加', '新增', '+ 添加', '+添加', '添加成员', '添加家庭成员'];
                    const clickableElements = document.querySelectorAll('button, a, span, div, td');

                    for (const el of clickableElements) {
                        const text = el.textContent.trim();
                        const isClickable = el.tagName === 'BUTTON' || el.tagName === 'A' ||
                                          el.onclick || el.style.cursor === 'pointer' ||
                                          el.classList.contains('btn') ||
                                          el.getAttribute('role') === 'button';

                        for (const keyword of keywords) {
                            if (text === keyword || text.includes(keyword)) {
                                // 检查是否是叶子节点或按钮
                                if (isClickable || el.children.length === 0) {
                                    el.click();
                                    return true;
                                }
                            }
                        }
                    }

                    // 查找带有 + 图标的按钮
                    const iconButtons = document.querySelectorAll('.el-icon-plus, .anticon-plus, [class*="icon-add"], [class*="icon-plus"]');
                    for (const icon of iconButtons) {
                        const btn = icon.closest('button') || icon.closest('a') || icon.parentElement;
                        if (btn) {
                            btn.click();
                            return true;
                        }
                    }

                    return false;
                }
            """)
            return clicked
        except Exception as e:
            print(f"[DEBUG] 点击添加按钮失败: {e}")
            return False

    def _fill_table_row(
        self,
        row_index: int,
        member_data: Dict,
        field_mapping: Dict[str, List[str]],
        progress_callback: Optional[Callable]
    ) -> Dict:
        """
        填充表格的一行数据

        Args:
            row_index: 行索引（0-based）
            member_data: 成员数据
            field_mapping: 字段映射
            progress_callback: 进度回调

        Returns:
            填充结果
        """
        result = {
            'success': False,
            'member': member_data.get('name', ''),
            'fields_filled': 0,
            'fields_failed': 0,
            'details': []
        }

        try:
            # 获取表格中的输入字段
            table_fields = self.browser_service.execute_js(f"""
                () => {{
                    const result = [];

                    // 查找表格
                    const tables = document.querySelectorAll('table, .el-table, .ant-table, [class*="table"]');

                    for (const table of tables) {{
                        // 获取表头
                        const headers = [];
                        const headerCells = table.querySelectorAll('th, .el-table__header th, thead td');
                        headerCells.forEach((th, idx) => {{
                            headers.push({{
                                index: idx,
                                text: th.textContent.trim()
                            }});
                        }});

                        // 获取数据行
                        const rows = table.querySelectorAll('tbody tr, .el-table__body tr');
                        const targetRow = rows[{row_index}] || rows[rows.length - 1];  // 优先使用指定行，否则使用最后一行

                        if (targetRow) {{
                            const cells = targetRow.querySelectorAll('td');
                            cells.forEach((td, colIdx) => {{
                                // 查找单元格中的输入元素
                                const inputs = td.querySelectorAll('input, select, textarea');
                                inputs.forEach((input, inputIdx) => {{
                                    const headerText = headers[colIdx] ? headers[colIdx].text : '';
                                    result.push({{
                                        headerText: headerText,
                                        colIndex: colIdx,
                                        tagName: input.tagName,
                                        type: input.type || 'text',
                                        name: input.name || '',
                                        id: input.id || '',
                                        placeholder: input.placeholder || '',
                                        value: input.value || '',
                                        // 生成唯一选择器
                                        selector: input.id ? '#' + input.id :
                                                  input.name ? '[name="' + input.name + '"]' :
                                                  'table tbody tr:nth-child(' + ({row_index} + 1) + ') td:nth-child(' + (colIdx + 1) + ') ' + input.tagName.toLowerCase()
                                    }});
                                }});
                            }});
                        }}
                    }}

                    return result;
                }}
            """)

            if not table_fields:
                result['error'] = '未找到表格输入字段'
                return result

            print(f"[DEBUG] 找到 {len(table_fields)} 个表格字段")

            # 遍历每个字段，尝试匹配并填充
            for field in table_fields:
                header_text = field.get('headerText', '')
                selector = field.get('selector', '')
                tag_name = field.get('tagName', '').upper()

                if not selector:
                    continue

                # 根据表头文本匹配资料字段
                matched_profile_key = None
                for profile_key, keywords in field_mapping.items():
                    for keyword in keywords:
                        if keyword in header_text:
                            matched_profile_key = profile_key
                            break
                    if matched_profile_key:
                        break

                if not matched_profile_key:
                    print(f"[DEBUG] 表头 '{header_text}' 未匹配到资料字段")
                    continue

                # 获取要填充的值
                value = member_data.get(matched_profile_key, '')
                if not value:
                    print(f"[DEBUG] 字段 {matched_profile_key} 无数据")
                    continue

                # 填充字段
                try:
                    if tag_name == 'SELECT':
                        success = self.browser_service.select_option(selector, str(value))
                    else:
                        success = self.browser_service.fill_text(selector, str(value))

                    if success:
                        result['fields_filled'] += 1
                        result['details'].append({
                            'field': header_text,
                            'value': value,
                            'status': 'filled'
                        })
                        print(f"[DEBUG] 填充成功: {header_text} = {value}")
                    else:
                        result['fields_failed'] += 1
                        result['details'].append({
                            'field': header_text,
                            'value': value,
                            'status': 'failed'
                        })
                        print(f"[DEBUG] 填充失败: {header_text}")

                except Exception as e:
                    result['fields_failed'] += 1
                    print(f"[DEBUG] 填充字段 {header_text} 出错: {e}")

            result['success'] = result['fields_filled'] > 0

        except Exception as e:
            result['error'] = str(e)
            print(f"[DEBUG] 填充表格行失败: {e}")

        return result

    def detect_table_structure(self) -> Dict:
        """
        检测页面上的表格结构

        Returns:
            表格结构信息
        """
        try:
            structure = self.browser_service.execute_js("""
                () => {
                    const tables = [];
                    const tableElements = document.querySelectorAll('table, .el-table, .ant-table');

                    tableElements.forEach((table, tableIdx) => {
                        const tableInfo = {
                            index: tableIdx,
                            headers: [],
                            rowCount: 0,
                            hasAddButton: false
                        };

                        // 获取表头
                        const headerCells = table.querySelectorAll('th, .el-table__header th, thead td');
                        headerCells.forEach(th => {
                            const text = th.textContent.trim();
                            if (text) {
                                tableInfo.headers.push(text);
                            }
                        });

                        // 获取行数
                        const rows = table.querySelectorAll('tbody tr, .el-table__body tr');
                        tableInfo.rowCount = rows.length;

                        // 检查是否有添加按钮
                        const parent = table.parentElement;
                        if (parent) {
                            const addBtn = parent.querySelector('button:has-text("添加"), a:has-text("添加"), [class*="add"]');
                            tableInfo.hasAddButton = !!addBtn;
                        }

                        tables.push(tableInfo);
                    });

                    return tables;
                }
            """)
            return {
                'success': True,
                'tables': structure or []
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'tables': []
            }


class FillResult:
    """填写结果汇总"""

    def __init__(self, result: Dict):
        self.success = result.get('success', False)
        self.filled = result.get('filled', 0)
        self.skipped = result.get('skipped', 0)
        self.failed = result.get('failed', 0)
        self.uploaded = result.get('uploaded', 0)
        self.details = result.get('details', [])
        self.error = result.get('error')

    def get_summary(self) -> str:
        """获取汇总信息"""
        lines = []

        if self.success:
            lines.append("🎉 填写完成！")
        else:
            lines.append(f"❌ 填写失败: {self.error}")

        lines.append(f"\n✅ 已填写：{self.filled} 项")
        lines.append(f"📎 已上传：{self.uploaded} 个文件")
        lines.append(f"⏭️ 已跳过：{self.skipped} 项")
        lines.append(f"❌ 失败：{self.failed} 项")

        # 详细信息
        filled_items = [d for d in self.details if d['status'] == 'filled']
        if filled_items:
            lines.append("\n📝 填写详情：")
            for item in filled_items[:10]:  # 最多显示10项
                value = str(item.get('value', ''))
                if len(value) > 30:
                    value = value[:30] + '...'
                lines.append(f"  • {item['field']}: {value}")

        failed_items = [d for d in self.details if d['status'] == 'failed']
        if failed_items:
            lines.append("\n⚠️ 需要手动处理：")
            for item in failed_items:
                lines.append(f"  • {item['field']}: {item.get('reason', '未知原因')}")

        return '\n'.join(lines)
