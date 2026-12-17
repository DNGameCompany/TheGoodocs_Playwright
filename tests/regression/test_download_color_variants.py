"""
Завантаження шаблонів з вибором кольору / контенту (Example, Blank).

Регресія на баг: після зміни кольору завантажувався шаблон дефолтного кольору.

Більшість перевірок перехоплює запит /ajax/download-url/ і звіряє, що фронт просить
саме вибраний варіант (джерело правди — window.aiTemplate сторінки). Так тести не витрачають
ліміт завантажень. Тести real_download качають файл по-справжньому і перевіряють колір у .docx.
"""
from pathlib import Path
from typing import Callable

import pytest
from playwright.sync_api import Page

from pages.template_page import TemplatePage
from test_data.template_variants import (
    ALL_VARIANTS,
    CARD_VARIANTS,
    COLORS,
    NEW_DESIGN_COLOR_TEMPLATE_PATH,
    NEW_DESIGN_PLATFORMS,
    OLD_DESIGN_COLOR_TEMPLATE_PATH,
    OLD_DESIGN_PLATFORMS,
    SWITCH_SEQUENCE,
    URL_VARIANTS,
)
from utils.docx_colors import get_docx_colors, is_neutral
from utils.download_request_catcher import get_requested_resource
from utils.environment_manager import DOMAIN


def _find_variant(sources: dict, resource: str | None) -> str:
    """Підказка для звіту: якому варіанту насправді належить те, що завантажилось."""
    for color, fills in sources.items():
        for fill, keys in fills.items():
            for key, value in keys.items():
                if value and value == resource:
                    return f"{color}/{fill}/{key}"
    return "невідомий ресурс"


def _check_platforms(get_request: Callable[[str], dict], platforms: dict, sources: dict,
                     color: str, fill: str, step: str = "") -> list[str]:
    """Завантажує вибраний варіант на кожній платформі і повертає список розбіжностей."""
    mismatches = []
    for platform, key in platforms.items():
        expected = sources[color][fill][key]
        actual = get_requested_resource(get_request(platform))
        if actual != expected:
            mismatches.append(
                f"{step}{color}/{fill}, {platform}: завантажується {_find_variant(sources, actual)} "
                f"({actual}), очікувалось {expected}"
            )
    return mismatches


def _assert_docx_has_selected_color(docx_path: Path, swatches: dict[str, str], color: str):
    """
    У файлі є колір вибраного свотча і немає акцентних кольорів інших свотчів
    (для mono #1E1E1E це і є головна перевірка: дефолтний teal дав би #0F6B66).
    """
    file_colors = get_docx_colors(docx_path)
    expected_hex = swatches[color]
    assert expected_hex in file_colors, (
        f"У файлі немає кольору {color} #{expected_hex}. Кольори у файлі: {dict(file_colors.most_common(8))}"
    )
    foreign = {key: hex_ for key, hex_ in swatches.items()
               if key != color and not is_neutral(hex_) and hex_ in file_colors}
    assert not foreign, f"Вибрано {color} #{expected_hex}, але у файлі кольори інших варіантів: {foreign}"


@pytest.mark.regression
@pytest.mark.download
@pytest.mark.positive
class TestDownloadColorVariantsNewDesign:
    @pytest.mark.parametrize("color, fill", ALL_VARIANTS)
    def test_download_selected_variant(self, template_page_new_design_color_variants: TemplatePage, color, fill):
        tp = template_page_new_design_color_variants
        sources = tp.get_variant_sources()

        tp.choose_variant(color, fill)
        mismatches = _check_platforms(tp.get_download_request_new_design, NEW_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не вибраний варіант:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("platform", NEW_DESIGN_PLATFORMS)
    def test_platform_first_then_switch_variants(self, template_page_new_design_color_variants: TemplatePage, platform):
        """Спершу вибрана платформа, потім кілька змін кольору/контенту і повернення до дефолту."""
        tp = template_page_new_design_color_variants
        sources = tp.get_variant_sources()
        default_variant = (tp.get_active_color_key(), tp.get_active_fill())
        key = NEW_DESIGN_PLATFORMS[platform]

        tp.choose_platform_tab_new(platform)
        mismatches = []
        for step, (color, fill) in enumerate([*SWITCH_SEQUENCE, default_variant], start=1):
            tp.choose_variant(color, fill)
            assert tp.get_active_platform_new() == platform, "Після зміни варіанту злетіла вибрана платформа"

            actual = get_requested_resource(tp.get_download_request_new_design())
            expected = sources[color][fill][key]
            if actual != expected:
                mismatches.append(f"крок {step} {color}/{fill}: завантажується {_find_variant(sources, actual)}")

        assert not mismatches, f"{platform}: завантажується не вибраний варіант:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color, fill", URL_VARIANTS)
    def test_variant_from_url(self, logged_in_page: Page, color, fill):
        """Сторінка відкрита одразу з ?color=...&fill=..., без кліків по кольорах."""
        tp = TemplatePage(logged_in_page)
        tp.navigate_to(f"{DOMAIN}{NEW_DESIGN_COLOR_TEMPLATE_PATH}?color={color}&fill={fill}")
        tp.header.verify_is_logged_in()
        tp.variant_is_selected(color, fill)
        sources = tp.get_variant_sources()

        # платформа за замовчуванням, без жодного кліку
        default_platform = tp.get_active_platform_new()
        actual = get_requested_resource(tp.get_download_request_new_design())
        mismatches = []
        if actual != sources[color][fill][NEW_DESIGN_PLATFORMS[default_platform]]:
            mismatches.append(f"без кліків ({default_platform}): завантажується {_find_variant(sources, actual)}")

        mismatches += _check_platforms(tp.get_download_request_new_design, NEW_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не варіант з URL:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color, fill", CARD_VARIANTS)
    def test_variant_from_card(self, template_page_new_design_color_variants: TemplatePage, color, fill):
        """Варіант вибрано карткою в блоці «All Color & Content Variants»."""
        tp = template_page_new_design_color_variants
        sources = tp.get_variant_sources()

        tp.choose_variant_card(color, fill)
        mismatches = _check_platforms(tp.get_download_request_new_design, NEW_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не варіант з картки:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color", COLORS)
    def test_real_download_word_has_selected_color(self, template_page_new_design_color_variants: TemplatePage,
                                                   tmp_path, color):
        tp = template_page_new_design_color_variants
        expected_file = tp.get_variant_sources()[color]["example"]["file"]

        tp.choose_variant(color, "example")
        swatches = tp.get_color_swatches()
        download = tp.download_template_new_design(platform_name="Microsoft Word")

        assert Path(expected_file).stem in download.url, (
            f"Завантажено не той файл: {download.url}, очікувався {expected_file}"
        )
        save_path = tmp_path / download.suggested_filename
        download.save_as(save_path)
        _assert_docx_has_selected_color(save_path, swatches, color)


@pytest.mark.regression
@pytest.mark.download
@pytest.mark.positive
class TestDownloadColorVariantsOldDesign:
    @pytest.mark.parametrize("color, fill", ALL_VARIANTS)
    def test_download_selected_variant(self, template_page_old_design_color_variants: TemplatePage, color, fill):
        tp = template_page_old_design_color_variants
        sources = tp.get_variant_sources()

        tp.choose_variant(color, fill)
        mismatches = _check_platforms(tp.get_download_request_old_design, OLD_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не вибраний варіант:\n" + "\n".join(mismatches)

    def test_switch_variants_sequence(self, template_page_old_design_color_variants: TemplatePage):
        """Кілька змін кольору/контенту поспіль і повернення до дефолту."""
        tp = template_page_old_design_color_variants
        sources = tp.get_variant_sources()
        default_variant = (tp.get_active_color_key(), tp.get_active_fill())

        mismatches = []
        for step, (color, fill) in enumerate([*SWITCH_SEQUENCE, default_variant], start=1):
            tp.choose_variant(color, fill)
            mismatches += _check_platforms(tp.get_download_request_old_design, OLD_DESIGN_PLATFORMS, sources,
                                           color, fill, step=f"крок {step}: ")

        assert not mismatches, "Завантажується не вибраний варіант:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color, fill", URL_VARIANTS)
    def test_variant_from_url(self, logged_in_page: Page, color, fill):
        tp = TemplatePage(logged_in_page)
        tp.navigate_to(f"{DOMAIN}{OLD_DESIGN_COLOR_TEMPLATE_PATH}?color={color}&fill={fill}")
        tp.header.verify_is_logged_in()
        tp.variant_is_selected(color, fill)
        sources = tp.get_variant_sources()

        mismatches = _check_platforms(tp.get_download_request_old_design, OLD_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не варіант з URL:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color, fill", CARD_VARIANTS)
    def test_variant_from_card(self, template_page_old_design_color_variants: TemplatePage, color, fill):
        tp = template_page_old_design_color_variants
        sources = tp.get_variant_sources()

        tp.choose_variant_card(color, fill)
        mismatches = _check_platforms(tp.get_download_request_old_design, OLD_DESIGN_PLATFORMS, sources, color, fill)

        assert not mismatches, "Завантажується не варіант з картки:\n" + "\n".join(mismatches)

    @pytest.mark.parametrize("color", ["navy", "forest"])
    def test_real_download_word_has_selected_color(self, template_page_old_design_color_variants: TemplatePage,
                                                   tmp_path, color):
        tp = template_page_old_design_color_variants
        expected_file = tp.get_variant_sources()[color]["blank"]["file"]

        tp.choose_variant(color, "blank")
        swatches = tp.get_color_swatches()
        download = tp.download_template_old_design_variant()

        assert Path(expected_file).stem in download.url, (
            f"Завантажено не той файл: {download.url}, очікувався {expected_file}"
        )
        save_path = tmp_path / download.suggested_filename
        download.save_as(save_path)
        _assert_docx_has_selected_color(save_path, swatches, color)
