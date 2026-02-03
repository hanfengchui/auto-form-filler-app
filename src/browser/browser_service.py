"""
Playwright 浏览器服务
提供可靠的浏览器自动化，特别是文件上传功能
"""

import asyncio
import os
import sys
import threading
from typing import Optional, Dict, List, Callable, Any
from pathlib import Path
from playwright.async_api import async_playwright, Browser, Page, BrowserContext


def get_playwright_browsers_path() -> Optional[str]:
    """获取 Playwright 浏览器路径（支持打包后的环境）"""
    # 如果是打包后的环境
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的目录
        bundle_dir = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(sys.executable).parent
        browsers_path = bundle_dir / 'ms-playwright'
        if browsers_path.exists():
            return str(browsers_path)
        # 也检查 exe 所在目录
        exe_dir = Path(sys.executable).parent
        browsers_path = exe_dir / 'ms-playwright'
        if browsers_path.exists():
            return str(browsers_path)
    return None


class BrowserService:
    """Playwright 浏览器服务"""

    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._ready = threading.Event()
        self._start_error: Optional[str] = None
        self._auto_switch_to_active = True  # 自动切换到活动标签页

    def start(self, headless: bool = False):
        """启动浏览器服务（在后台线程运行）"""
        print("[BrowserService] 开始启动浏览器...")
        self._start_error = None
        self._thread = threading.Thread(target=self._run_event_loop, args=(headless,), daemon=True)
        self._thread.start()
        # 等待浏览器启动，最多 30 秒
        if not self._ready.wait(timeout=30):
            self._start_error = "浏览器启动超时"
            raise RuntimeError("浏览器启动超时")
        if self._start_error:
            raise RuntimeError(self._start_error)
        print("[BrowserService] 浏览器启动完成")

    def is_ready(self) -> bool:
        """检查浏览器是否就绪"""
        if not self._ready.is_set() or self._page is None or self._start_error is not None:
            return False
        try:
            if self._browser and not self._browser.is_connected():
                return False
            return not self._page.is_closed()
        except Exception:
            return False

    def is_alive(self) -> bool:
        """检测浏览器是否仍可用（用于处理用户手动关闭窗口）"""
        if not self.is_ready():
            return False
        try:
            async def _ping():
                if not self._page or self._page.is_closed():
                    return False
                try:
                    await self._page.title()
                except Exception:
                    return False
                return True
            return bool(self.run_async(_ping()))
        except Exception:
            return False

    def _run_event_loop(self, headless: bool):
        """运行事件循环"""
        try:
            print("[BrowserService] 创建事件循环...")
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            print("[BrowserService] 启动浏览器...")
            self._loop.run_until_complete(self._start_browser(headless))
            print("[BrowserService] 浏览器启动成功，设置就绪标志")
            self._ready.set()
            self._loop.run_forever()
        except Exception as e:
            print(f"[BrowserService] 事件循环错误: {e}")
            import traceback
            traceback.print_exc()
            self._start_error = str(e)
            self._ready.set()  # 确保主线程不会永远等待

    async def _start_browser(self, headless: bool):
        """启动浏览器"""
        try:
            # 设置打包环境的浏览器路径
            browsers_path = get_playwright_browsers_path()
            if browsers_path:
                os.environ['PLAYWRIGHT_BROWSERS_PATH'] = browsers_path
                print(f"[BrowserService] 使用打包的浏览器路径: {browsers_path}")
            else:
                print("[BrowserService] 使用系统默认浏览器路径")

            self._playwright = await async_playwright().start()
            print("[BrowserService] Playwright 已启动")

            self._browser = await self._playwright.chromium.launch(
                headless=headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                ]
            )
            print("[BrowserService] Chromium 浏览器已启动")

            self._context = await self._browser.new_context(
                viewport={'width': 1280, 'height': 800},
                locale='zh-CN'
            )
            self._page = await self._context.new_page()
            print("[BrowserService] 浏览器页面已创建")
        except Exception as e:
            print(f"[BrowserService] 启动浏览器失败: {e}")
            import traceback
            traceback.print_exc()
            raise

    def stop(self):
        """停止浏览器服务"""
        if self._loop:
            async def _close():
                try:
                    if self._context:
                        await self._context.close()
                except Exception:
                    pass
                try:
                    if self._browser:
                        await self._browser.close()
                except Exception:
                    pass
                try:
                    if self._playwright:
                        await self._playwright.stop()
                except Exception:
                    pass
            try:
                self.run_async(_close())
            except Exception:
                pass
            try:
                self._loop.call_soon_threadsafe(self._loop.stop)
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=5)
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._loop = None
        self._thread = None
        self._start_error = None
        self._ready.clear()

    def restart(self, headless: bool = False):
        """重启浏览器服务"""
        self.stop()
        self.start(headless=headless)

    def run_async(self, coro):
        """在事件循环中运行异步协程"""
        if not self._loop:
            raise RuntimeError("浏览器服务未启动")
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout=60)

    # ==================== 标签页管理 ====================

    def _sync_to_active_page(self):
        """同步到当前活动的标签页"""
        async def _sync():
            if not self._context:
                return

            pages = self._context.pages
            if not pages:
                return

            # 如果只有一个页面，直接使用
            if len(pages) == 1:
                self._page = pages[0]
                return

            # 尝试找到当前可见/活动的页面
            # Playwright 没有直接的 "active tab" API，但我们可以：
            # 1. 使用最后一个页面（通常是最新打开的）
            # 2. 或者检查页面的可见性状态

            # 方法：获取最后交互的页面（通过检查 URL 变化或使用最后一个非空白页面）
            active_page = None

            # 优先选择非 about:blank 的页面
            for page in reversed(pages):
                try:
                    url = page.url
                    if url and url != 'about:blank':
                        # 检查页面是否仍然有效
                        try:
                            await page.title()
                            active_page = page
                            break
                        except:
                            continue
                except:
                    continue

            if active_page:
                if self._page != active_page:
                    print(f"[BrowserService] 切换到活动标签页: {active_page.url}")
                self._page = active_page
            else:
                # 如果没找到合适的，使用最后一个页面
                self._page = pages[-1]

        self.run_async(_sync())

    def get_all_pages(self) -> List[Dict]:
        """获取所有打开的标签页信息"""
        async def _get_pages():
            if not self._context:
                return []

            pages_info = []
            for idx, page in enumerate(self._context.pages):
                try:
                    url = page.url
                    title = await page.title() if url != 'about:blank' else ''
                    is_current = (page == self._page)
                    pages_info.append({
                        'index': idx,
                        'url': url,
                        'title': title,
                        'is_current': is_current
                    })
                except:
                    pages_info.append({
                        'index': idx,
                        'url': '(无法获取)',
                        'title': '',
                        'is_current': False
                    })
            return pages_info

        return self.run_async(_get_pages())

    def switch_to_page(self, index: int) -> bool:
        """切换到指定索引的标签页"""
        async def _switch():
            if not self._context:
                return False

            pages = self._context.pages
            if 0 <= index < len(pages):
                self._page = pages[index]
                # 将页面带到前台
                await self._page.bring_to_front()
                print(f"[BrowserService] 已切换到标签页 {index}: {self._page.url}")
                return True
            return False

        return self.run_async(_switch())

    def switch_to_page_by_url(self, url_pattern: str) -> bool:
        """切换到 URL 包含指定模式的标签页"""
        async def _switch():
            if not self._context:
                return False

            for page in self._context.pages:
                try:
                    if url_pattern.lower() in page.url.lower():
                        self._page = page
                        await self._page.bring_to_front()
                        print(f"[BrowserService] 已切换到匹配的标签页: {self._page.url}")
                        return True
                except:
                    continue
            return False

        return self.run_async(_switch())

    def get_page_count(self) -> int:
        """获取打开的标签页数量"""
        if not self._context:
            return 0
        return len(self._context.pages)

    def refresh_active_page(self):
        """刷新当前活动页面引用（在操作前调用）"""
        if self._auto_switch_to_active:
            self._sync_to_active_page()

    # ==================== 导航操作 ====================

    def navigate(self, url: str) -> str:
        """导航到 URL"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _nav():
            await self._page.goto(url, wait_until='domcontentloaded')
            return self._page.url
        return self.run_async(_nav())

    def get_url(self) -> str:
        """获取当前 URL"""
        self.refresh_active_page()  # 同步到活动标签页
        return self._page.url if self._page else ""

    def get_title(self) -> str:
        """获取页面标题"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _title():
            return await self._page.title()
        return self.run_async(_title())

    def reload(self):
        """刷新页面"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _reload():
            await self._page.reload()
        self.run_async(_reload())

    def go_back(self):
        """后退"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _back():
            await self._page.go_back()
        self.run_async(_back())

    def go_forward(self):
        """前进"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _forward():
            await self._page.go_forward()
        self.run_async(_forward())

    # ==================== 表单操作 ====================

    def get_form_fields(self) -> List[Dict]:
        """获取页面上的所有表单字段"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _get_fields():
            return await self._page.evaluate("""
                () => {
                    const fields = [];
                    const inputs = document.querySelectorAll('input, select, textarea');

                    inputs.forEach((el, index) => {
                        // 跳过隐藏和禁用的字段
                        if (el.type === 'hidden' || el.disabled) return;
                        const style = window.getComputedStyle(el);
                        if (style.display === 'none' || style.visibility === 'hidden') return;

                        // 获取关联的 label
                        let label = '';
                        if (el.id) {
                            const labelEl = document.querySelector(`label[for="${el.id}"]`);
                            if (labelEl) label = labelEl.textContent.trim();
                        }
                        if (!label && el.closest('label')) {
                            label = el.closest('label').textContent.trim();
                        }
                        if (!label && el.parentElement) {
                            const prevLabel = el.parentElement.querySelector('label');
                            if (prevLabel) label = prevLabel.textContent.trim();
                        }

                        // 检查是否必填
                        const required = el.required ||
                            el.getAttribute('aria-required') === 'true' ||
                            (label && label.includes('*'));

                        // 获取下拉选项
                        const options = [];
                        if (el.tagName === 'SELECT') {
                            Array.from(el.options).forEach(opt => {
                                // 保留所有有文本的选项，不仅仅是有value的
                                if (opt.text && opt.text.trim()) {
                                    options.push({value: opt.value || opt.text, text: opt.text.trim()});
                                }
                            });
                        }

                        fields.push({
                            index: index,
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
                            value: el.value || ''
                        });
                    });

                    return fields;
                }
            """)
        return self.run_async(_get_fields())

    def fill_text(self, selector: str, value: str, blur_after: bool = True) -> bool:
        """填写文本框

        Args:
            selector: CSS 选择器
            value: 要填写的值
            blur_after: 填写后是否失焦（关闭日期选择器等弹窗）
        """
        self.refresh_active_page()  # 同步到活动标签页
        async def _fill():
            try:
                el = self._page.locator(selector).first
                await el.click()
                await el.fill(value)

                # 填写后失焦，关闭可能出现的日期选择器弹窗
                if blur_after:
                    try:
                        # 方法1：触发 blur 事件
                        await el.blur()
                        # 方法2：点击页面空白处（body）确保弹窗关闭
                        await self._page.evaluate("() => { document.body.click(); }")
                        # 短暂等待弹窗关闭动画
                        import asyncio
                        await asyncio.sleep(0.1)
                    except Exception as blur_err:
                        print(f"[DEBUG] 失焦操作失败（可忽略）: {blur_err}")

                return True
            except Exception as e:
                print(f"填写文本失败: {e}")
                return False
        return self.run_async(_fill())

    def fill_by_label(self, label: str, value: str, blur_after: bool = True) -> bool:
        """通过 label 文本填写

        Args:
            label: 标签文本
            value: 要填写的值
            blur_after: 填写后是否失焦（关闭日期选择器等弹窗）
        """
        self.refresh_active_page()  # 同步到活动标签页
        async def _fill():
            try:
                # 尝试多种方式定位
                locators = [
                    self._page.get_by_label(label),
                    self._page.locator(f"input[placeholder*='{label}']"),
                    self._page.locator(f"input[name*='{label.lower()}']"),
                ]
                for loc in locators:
                    if await loc.count() > 0:
                        await loc.first.fill(value)

                        # 填写后失焦，关闭可能出现的日期选择器弹窗
                        if blur_after:
                            try:
                                await loc.first.blur()
                                await self._page.evaluate("() => { document.body.click(); }")
                                import asyncio
                                await asyncio.sleep(0.1)
                            except Exception:
                                pass

                        return True
                return False
            except Exception as e:
                print(f"通过label填写失败: {e}")
                return False
        return self.run_async(_fill())

    def select_option(self, selector: str, value: str) -> bool:
        """选择下拉框选项"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _select():
            try:
                el = self._page.locator(selector).first
                # 确保元素可见
                await el.scroll_into_view_if_needed()

                # 方法1：尝试按文本选择（最常用）
                try:
                    await el.select_option(label=value)
                    print(f"下拉框选择成功(label): {value}")
                    return True
                except:
                    pass

                # 方法2：尝试按值选择
                try:
                    await el.select_option(value=value)
                    print(f"下拉框选择成功(value): {value}")
                    return True
                except:
                    pass

                # 方法3：尝试包含匹配的文本选择
                try:
                    # 获取所有选项，找到包含目标文本的选项
                    options = await el.locator('option').all()
                    for opt in options:
                        opt_text = await opt.text_content()
                        if opt_text and value in opt_text:
                            opt_value = await opt.get_attribute('value')
                            if opt_value:
                                await el.select_option(value=opt_value)
                            else:
                                await el.select_option(label=opt_text)
                            print(f"下拉框选择成功(包含匹配): {opt_text}")
                            return True
                except:
                    pass

                # 方法4：尝试通过 JavaScript 直接设置
                try:
                    await self._page.evaluate(f"""
                        (selector) => {{
                            const el = document.querySelector(selector);
                            if (el && el.tagName === 'SELECT') {{
                                for (let opt of el.options) {{
                                    if (opt.text.includes('{value}') || opt.value.includes('{value}')) {{
                                        el.value = opt.value;
                                        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                                        return true;
                                    }}
                                }}
                            }}
                            return false;
                        }}
                    """, selector)
                    print(f"下拉框选择成功(JS): {value}")
                    return True
                except Exception as e:
                    print(f"JS选择也失败: {e}")

                print(f"所有选择方法都失败: {value}")
                return False
            except Exception as e:
                print(f"选择选项失败: {e}")
                return False
        return self.run_async(_select())

    def click_radio(self, selector: str) -> bool:
        """点击单选框"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _click():
            try:
                await self._page.locator(selector).first.click()
                return True
            except Exception as e:
                print(f"点击单选框失败: {e}")
                return False
        return self.run_async(_click())

    def upload_file(self, selector: str, file_path: str) -> bool:
        """上传文件（核心功能）"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _upload():
            try:
                path = Path(file_path)
                if not path.exists():
                    print(f"文件不存在: {file_path}")
                    return False

                # 找到文件输入框
                file_input = self._page.locator(selector).first
                await file_input.set_input_files(str(path))
                return True
            except Exception as e:
                print(f"上传文件失败: {e}")
                return False
        return self.run_async(_upload())

    def upload_file_by_click(self, button_selector: str, file_path: str) -> bool:
        """通过点击按钮上传文件（处理隐藏的 input[type=file]）"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _upload():
            try:
                path = Path(file_path)
                if not path.exists():
                    print(f"文件不存在: {file_path}")
                    return False

                # 监听文件选择器并设置文件
                async with self._page.expect_file_chooser() as fc_info:
                    await self._page.locator(button_selector).first.click()
                file_chooser = await fc_info.value
                await file_chooser.set_files(str(path))
                return True
            except Exception as e:
                print(f"通过按钮上传文件失败: {e}")
                return False
        return self.run_async(_upload())

    # ==================== 页面信息 ====================

    def screenshot(self, path: str = None) -> bytes:
        """截图"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _screenshot():
            if path:
                await self._page.screenshot(path=path)
                return b''
            else:
                return await self._page.screenshot()
        return self.run_async(_screenshot())

    def get_page_html(self) -> str:
        """获取页面 HTML"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _html():
            return await self._page.content()
        return self.run_async(_html())

    def execute_js(self, script: str) -> Any:
        """执行 JavaScript"""
        self.refresh_active_page()  # 同步到活动标签页
        async def _eval():
            return await self._page.evaluate(script)
        return self.run_async(_eval())


# 全局单例
_browser_service: Optional[BrowserService] = None


def get_browser_service() -> BrowserService:
    """获取浏览器服务单例"""
    global _browser_service
    if _browser_service is None:
        _browser_service = BrowserService()
    return _browser_service
