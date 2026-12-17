from typing import Callable
from urllib.parse import parse_qs

from playwright.sync_api import Page

DOWNLOAD_URL_PATTERN = "**/ajax/download-url/**"

# Поля запиту /ajax/download-url/, у яких фронт передає, що саме завантажувати
REQUEST_RESOURCE_FIELDS = ("source", "file_name", "pdf_file_name")


def catch_download_request(page: Page, trigger_action: Callable[[], None], timeout_ms: int = 10000) -> dict:
    """
    Перехоплює запит на завантаження шаблону і НЕ пропускає його на сервер.

    Сервер рахує кожне завантаження в місячний ліміт користувача, тому для перевірки
    того, ЩО саме фронт просить завантажити, запит підміняємо відповіддю {"success": false}.

    :return: поля форми запиту без fingerprint_* (source / file_name / pdf_file_name, template_id тощо)
    """
    def fake_response(route):
        route.fulfill(status=200, content_type="application/json", body='{"success": false}')

    page.route(DOWNLOAD_URL_PATTERN, fake_response)
    try:
        with page.expect_request(DOWNLOAD_URL_PATTERN, timeout=timeout_ms) as request_info:
            trigger_action()
        form = parse_qs(request_info.value.post_data or "")
    finally:
        page.unroute(DOWNLOAD_URL_PATTERN, fake_response)

    return {key: values[0] for key, values in form.items() if not key.startswith("fingerprint")}


def get_requested_resource(download_request: dict) -> str | None:
    """Google Docs посилання, шлях до .docx або .pdf, який фронт відправив на завантаження."""
    for field in REQUEST_RESOURCE_FIELDS:
        if download_request.get(field):
            return download_request[field]
    return None
