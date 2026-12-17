import re
import time

from pages.base_page import BasePage
from playwright.sync_api import Page, Download, expect
from pages.locators.template_locators import TemplateLocators
from utils.download_request_catcher import catch_download_request


class TemplatePage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self._edit_container = page.locator(TemplateLocators.EDIT_CONTAINER)
        self._format_modal_files = page.locator(TemplateLocators.FILE_MODAL)
        self._format_modal_sizes = page.locator(TemplateLocators.SIZES_MODAL)
        self._ai_variants_block = page.locator(TemplateLocators.AI_VARIANTS_BLOCK)

    # --- Новий дизайн ---
    def choose_platform_tab_new(self, platform_name: str):
        self._edit_container.locator(TemplateLocators.PLATFORM_TAB).filter(has_text=platform_name).click()

    def get_ai_variant_card(self):
        card = self._ai_variants_block.locator(TemplateLocators.AI_VARIANT_CARD)
        return card

    def img_ai_variant_card_is_loaded(self):
        imgs = self.get_ai_variant_card().locator("img")
        expect(imgs.first).to_be_visible()
        assert imgs.count() > 0, "У картках AI-варіантів немає зображень"
        for img in imgs.all():
            expect(img).to_be_visible()
            expect(img).to_have_attribute("src", re.compile(r"^(?!data:).+"))


    def get_actual_color(self) -> str:
        colors_bar = self._edit_container.locator(TemplateLocators.COLORS_BAR)
        style = colors_bar.locator(TemplateLocators.ACTIVE_COLOR).get_attribute("style")          # "background: #6f8467"
        match = re.search(r"#([0-9a-fA-F]{6})", style)
        assert match, f"Не знайшов hex у style: {style}"
        return match.group(1).upper()

    def click_download_button_new(self):
        self._edit_container.locator(TemplateLocators.DOWNLOAD_BUTTON).click()

    # --- Колір / контент (ai-switcher), спільне для обох дизайнів ---
    def choose_color(self, color_key: str):
        self._edit_container.locator(f'{TemplateLocators.COLOR_SWATCH}[data-key="{color_key}"]').click()

    def choose_fill(self, fill: str):
        self._edit_container.locator(f'{TemplateLocators.FILL_BUTTON}[data-fill="{fill}"]').click()

    def choose_variant(self, color_key: str, fill: str):
        self.choose_color(color_key)
        self.choose_fill(fill)
        self.variant_is_selected(color_key, fill)

    def get_color_swatches(self) -> dict[str, str]:
        """{color_key: HEX} усіх кольорів у перемикачі."""
        swatches = self._edit_container.locator(TemplateLocators.COLOR_SWATCH)
        result = {}
        for swatch in swatches.all():
            match = re.search(r"#([0-9a-fA-F]{6})", swatch.get_attribute("style") or "")
            assert match, f"Не знайшов hex у style свотча {swatch.get_attribute('data-key')}"
            result[swatch.get_attribute("data-key")] = match.group(1).upper()
        return result

    def get_active_color_key(self) -> str:
        return self._edit_container.locator(TemplateLocators.ACTIVE_COLOR).get_attribute("data-key")

    def get_active_fill(self) -> str:
        return self._edit_container.locator(TemplateLocators.ACTIVE_FILL).get_attribute("data-fill")

    def variant_is_selected(self, color_key: str, fill: str):
        expect(self._edit_container.locator(TemplateLocators.ACTIVE_COLOR)).to_have_attribute("data-key", color_key)
        expect(self._edit_container.locator(TemplateLocators.ACTIVE_FILL)).to_have_attribute("data-fill", fill)

    def choose_variant_card(self, color_key: str, fill: str):
        """Клік по картці в блоці «All Color & Content Variants»."""
        card = self.get_ai_variant_card().and_(
            self.get_current_page().locator(f'[data-key="{color_key}"][data-fill="{fill}"]')
        )
        card.scroll_into_view_if_needed()
        card.click()
        self.variant_is_selected(color_key, fill)

    def get_variant_sources(self) -> dict:
        """
        Дані сайту (window.aiTemplate) про те, що має завантажуватись для кожного варіанту:
        {color: {fill: {"source": google_docs_url, "file": docx_path, "pdf": pdf_path}}} (перший розмір паперу).
        """
        return self.get_current_page().evaluate("""() => {
            const result = {};
            for (const theme of window.aiTemplate.themes) {
                result[theme.key] = {};
                for (const [fill, data] of Object.entries(theme.fills)) {
                    const s = data.sources[0];
                    result[theme.key][fill] = {source: s.source, file: s.file_name, pdf: s.pdf_file_name};
                }
            }
            return result;
        }""")

    def close_download_modal_if_visible(self):
        """Закриває модалку «Done. The template has opened…», якщо вона відкрита."""
        close_button = self.get_current_page().locator(TemplateLocators.DOWNLOAD_MODAL_CLOSE)
        if close_button.is_visible():
            close_button.click()
            expect(close_button).to_be_hidden()

    def _hide_download_modal(self):
        """
        Модалка після завантаження з'являється за таймером (~6.5 с після запиту) і перекриває кліки.
        У перевірках з перехопленим запитом вона не є предметом тесту, тому ховаємо її стилем.
        """
        self.get_current_page().evaluate(f"""() => {{
            if (document.getElementById('autotest-hide-download-modal')) return;
            const style = document.createElement('style');
            style.id = 'autotest-hide-download-modal';
            style.textContent = '{TemplateLocators.DOWNLOAD_MODAL} {{ display: none !important; }}';
            document.head.appendChild(style);
        }}""")

    def _catch_download_request(self, trigger_action) -> dict:
        self._hide_download_modal()
        return catch_download_request(self.get_current_page(), trigger_action)

    def get_download_request_new_design(self, platform_name: str | None = None) -> dict:
        """
        Вибирає платформу (якщо передано) і клікає «Download», перехоплюючи запит до сервера:
        повертає, що саме фронт попросив завантажити (без витрати ліміту завантажень).
        """
        self._hide_download_modal()
        if platform_name:
            self.choose_platform_tab_new(platform_name)
        return self._catch_download_request(self.click_download_button_new)

    def get_active_platform_new(self) -> str:
        return self._edit_container.locator(TemplateLocators.ACTIVE_PLATFORM_TAB).get_attribute("data-name")

    def download_template_new_design(self, platform_name: str = "Microsoft Word", color=None, timeout_ms: int = 30000) -> Download:
        self.choose_platform_tab_new(platform_name)
        if color:
            active_color = self.get_actual_color

        with self.get_current_page().expect_download(timeout=timeout_ms) as download_info:
            self.click_download_button_new()

        return download_info.value

    def open_in_browser_new_design(self, platform_name: str="Google Docs", timeout_ms: int = 30000) -> Page:
        self.choose_platform_tab_new(platform_name)

        with self.get_current_page().context.expect_page(timeout=timeout_ms) as new_page_info:
            self.click_download_button_new()

        new_page = new_page_info.value
        # Дочікуємося, поки відкрита сторінка почне завантажуватися
        new_page.wait_for_load_state("domcontentloaded")
        return new_page

    # --- Старий дизайн ---
    def choose_platform_tab_old(self):
        """Розкриває випадаючий список."""
        self._edit_container.locator(TemplateLocators.DROPDOWN_TOGGLE_ICON).click()

    def click_download_button_old(self):
        """Натискає на пункт у випадайці."""
        self._edit_container.locator(TemplateLocators.WORD_DROPDOWN_ITEM).click()

    def click_copy_template_button_old(self):
        self._edit_container.locator(TemplateLocators.COPY_IN_BROWSER_BUTTON_OLD).click()

    def open_dropdown_old(self):
        """Розкриває випадайку, тільки якщо вона ще закрита (повторний клік її закриває)."""
        if not self._edit_container.locator(TemplateLocators.WORD_DROPDOWN_ITEM).is_visible():
            self.choose_platform_tab_old()

    def get_download_request_old_design(self, platform_name: str) -> dict:
        """
        «Google Docs» — кнопка «Edit in Google Docs», «Microsoft Word» — пункт у випадайці.
        Повертає перехоплений запит на завантаження (без витрати ліміту).
        """
        self._hide_download_modal()
        if platform_name == "Google Docs":
            trigger = self.click_copy_template_button_old
        elif platform_name == "Microsoft Word":
            self.open_dropdown_old()
            trigger = self.click_download_button_old
        else:
            raise ValueError(f"Старий дизайн не підтримує платформу: {platform_name}")
        return self._catch_download_request(trigger)

    def download_template_old_design_variant(self, timeout_ms: int = 30000) -> Download:
        """Реальне завантаження Word у старому дизайні для вибраного варіанту."""
        self.close_download_modal_if_visible()
        self.open_dropdown_old()
        with self.get_current_page().expect_download(timeout=timeout_ms) as download_info:
            self.click_download_button_old()
        return download_info.value

    def click_modal_format_files_button(self, format_name: str = "A4"):
        """Шукає кнопку формату безпосередньо за класом та текстом всередині модалки."""
        # Для надійності використовуємо css-клас кнопки .js-download-button + filter за точним текстом
        button = self._format_modal_files.locator(TemplateLocators.MODAL_DOWNLOAD_BUTTON).filter(has_text=format_name).first
        button.click()

    def click_modal_format_sizes_button(self, format_name: str = "A4"):
        """Шукає кнопку формату безпосередньо за класом та текстом всередині модалки."""
        # Для надійності використовуємо css-клас кнопки .js-download-button + filter за точним текстом
        button = self._format_modal_sizes.locator(TemplateLocators.MODAL_DOWNLOAD_BUTTON).filter(has_text=format_name).first
        button.click()

    def download_template_old_design(
            self,
            # paper_format: str = "A4",
            timeout_ms: int = 30000
    ) -> Download:
        # 1. Відкриваємо дропдаун
        self.choose_platform_tab_old()

        # # 2. Клікаємо на пункт у дропдауні
        # self.click_download_button_old()
        #
        # # 3. КРИТИЧНО: Явно чекаємо, поки модалка з'явиться в DOM та стане видимою!
        # self._format_modal_files.wait_for(state="visible", timeout=10000)

        # 4. Тепер огортаємо клік у expect_download
        with self.get_current_page().expect_download(timeout=timeout_ms) as download_info:
            self.click_download_button_old()

        return download_info.value


    def open_in_browser_old_design(
            self,
            # paper_format: str = "A4",
            timeout_ms: int = 30000
    ) -> Page:
        # self.click_copy_template_button_old()
        #
        # self._format_modal_sizes.wait_for(state="visible", timeout=10000)

        with self.get_current_page().context.expect_page(timeout=timeout_ms) as new_page_info:
            self.click_copy_template_button_old()

        new_page = new_page_info.value
        # Дочікуємося, поки відкрита сторінка почне завантажуватися
        new_page.wait_for_load_state("domcontentloaded")
        return new_page