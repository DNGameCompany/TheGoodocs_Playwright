import pytest

@pytest.mark.template
class TestTemplate:
    @pytest.mark.negative
    @pytest.mark.no_js
    def test_load_images_color_and_content_block(self, template_page_new_design_no_js):
        template_page_new_design_no_js.img_ai_variant_card_is_loaded()

