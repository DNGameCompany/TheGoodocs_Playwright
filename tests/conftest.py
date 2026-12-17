import os
from dataclasses import dataclass
import pytest
from playwright.sync_api import Page, BrowserContext, Browser
from pages.category_page import CategoryPage
from pages.auth_page import AuthPage
from pages.template_page import TemplatePage
from pages.all_templates_page import AllTemplatesPage
from pages.memberships_page import MembershipsPage
from pages.holiday_category_page import HolidayCategoryPage
from pages.group_page import GroupPage
from utils.block_ads import block_ads
from utils.get_required_env import get_required_env
from utils.api_requests import authorization, create_user, delete_user, delete_user_by_email, register_user
from utils.mail_imap import MailIMAP
from utils.fake_user_data import fake
from utils.environment_manager import DOMAIN
from test_data.template_variants import NEW_DESIGN_COLOR_TEMPLATE_PATH, OLD_DESIGN_COLOR_TEMPLATE_PATH


@dataclass
class UserCredentials:
    email: str
    password: str
    id: int | str | None = None


@pytest.fixture(autouse=True)
def block_google_ads_completely(request, context: BrowserContext):
    if not request.node.get_closest_marker("ads"):
        block_ads(context)
    yield




# --- Сторінки (Page Objects) ---
@pytest.fixture
def category_page(page: Page) -> CategoryPage:
    cp = CategoryPage(page)
    cp.navigate_to(f"{DOMAIN}/freebies/book-templates/")
    return cp

@pytest.fixture
def holiday_page(page: Page) -> HolidayCategoryPage:
    hp = HolidayCategoryPage(page)
    hp.navigate_to(f"{DOMAIN}/holidays/christmas/")
    return hp

@pytest.fixture
def group_page(page: Page) -> GroupPage:
    gp = GroupPage(page)
    gp.navigate_to(f"{DOMAIN}/business-templates/")
    return gp


@pytest.fixture
def log_in_page(page: Page) -> AuthPage:
    ap = AuthPage(page)
    ap.navigate_to(f"{DOMAIN}/personal/login/")
    return ap

@pytest.fixture
def no_js_page(browser: Browser, browser_context_args) -> Page:
    context = browser.new_context(**{**browser_context_args, "java_script_enabled": False})
    page = context.new_page()
    yield page
    context.close()

@pytest.fixture
def second_device_login_page(request, browser: Browser, browser_context_args) -> AuthPage:
    context = browser.new_context(**browser_context_args)
    if not request.node.get_closest_marker("ads"):
        block_ads(context)
    ap = AuthPage(context.new_page())
    ap.navigate_to(f"{DOMAIN}/personal/login/")
    yield ap
    context.close()


@pytest.fixture
def sign_up_page(page: Page) -> AuthPage:
    ap = AuthPage(page)
    ap.navigate_to(f"{DOMAIN}/personal/login/?sign-up=true")
    return ap

@pytest.fixture
def all_templates_page(page: Page) -> AllTemplatesPage:
    atp = AllTemplatesPage(page)
    atp.navigate_to(f"{DOMAIN}/all-templates/")
    return atp


@pytest.fixture
def template_page_new_design(page:Page) -> TemplatePage:
    tp = TemplatePage(page)
    tp.navigate_to(f"{DOMAIN}/book-templates/stylish-novel-book-free-google-docs-template.php")
    return tp

@pytest.fixture
def template_page_new_design_with_color(page:Page) -> TemplatePage:
    tp = TemplatePage(page)
    tp.navigate_to(f"{DOMAIN}/invoice-templates/roofing-invoice-template-example-and-blank.php")
    return tp

@pytest.fixture
def template_page_new_design_no_js(no_js_page: Page) -> TemplatePage:
    tp = TemplatePage(no_js_page)
    tp.navigate_to(f"{DOMAIN}/report-templates/social-media-report-template-example-and-blank.php")
    return tp

@pytest.fixture
def template_page_old_design(page:Page) -> TemplatePage:
    tp = TemplatePage(page)
    tp.navigate_to(f"{DOMAIN}/newspaper-templates/new-york-times-newspaper-template.php")
    return tp

@pytest.fixture(scope="session")
def logged_in_storage_state(browser: Browser, browser_context_args, auth_credential, tmp_path_factory):
    """
    Один тимчасовий користувач на воркер (у xdist session-фікстура своя для кожного воркера):
    логін через форму один раз, сесія зберігається в storage_state і перевикористовується тестами.
    Логін потрібен, щоб сторінки шаблонів віддавались без кешу.
    """
    email = fake.email(safe=True, domain="kdteam.test")
    password = fake.password(length=6)
    user_id = create_user(auth_credential["access_token"], email=email, password=password)["data"]["id"]

    context = browser.new_context(**browser_context_args)
    block_ads(context)
    try:
        ap = AuthPage(context.new_page())
        ap.navigate_to(f"{DOMAIN}/personal/login/")
        ap.login(email, password)
        ap.get_current_page().wait_for_url(lambda url: "/personal/login" not in url)
        state_path = tmp_path_factory.mktemp("auth") / "storage_state.json"
        context.storage_state(path=state_path)
    finally:
        context.close()

    yield state_path

    try:
        delete_user(auth_credential["access_token"], user_id=user_id)
        print(f"\n[Teardown] Користувача {email}({user_id}) успішно видалено.")
    except Exception as e:
        print(f"\n[Teardown Error] Не вдалося видалити користувача {email}({user_id}): {e}")

@pytest.fixture
def logged_in_page(request, new_context, logged_in_storage_state) -> Page:
    """
    Сторінка в контексті із сесією залогіненого користувача (trace/video/screenshot пишуться як для page).

    Користувач СПІЛЬНИЙ для всіх тестів воркера (див. logged_in_storage_state), а сайт тримає
    лише одну активну сесію на користувача. Тому з цією фікстурою НЕ можна:
      - логінитись повторно креденшелами цього користувача (форма, «другий пристрій»);
      - робити logout;
      - міняти пароль чи видаляти користувача.
    Інакше сесія злетить, і всі наступні тести воркера отримають гостьову (закешовану) сторінку.

    Використовувати для тестів, яким просто треба «бути залогіненим» (завантаження, колекції тощо).
    Тести логіну, logout, сесій, зміни пароля, лімітів конкретного користувача — через test_user / log_in_page.
    """
    context = new_context(storage_state=logged_in_storage_state)
    if not request.node.get_closest_marker("ads"):
        block_ads(context)
    return context.new_page()

@pytest.fixture
def template_page_new_design_color_variants(logged_in_page: Page) -> TemplatePage:
    tp = TemplatePage(logged_in_page)
    tp.navigate_to(f"{DOMAIN}{NEW_DESIGN_COLOR_TEMPLATE_PATH}")
    tp.header.verify_is_logged_in()
    return tp

@pytest.fixture
def template_page_old_design_color_variants(logged_in_page: Page) -> TemplatePage:
    tp = TemplatePage(logged_in_page)
    tp.navigate_to(f"{DOMAIN}{OLD_DESIGN_COLOR_TEMPLATE_PATH}")
    tp.header.verify_is_logged_in()
    return tp

@pytest.fixture
def memberships_page(page:Page):
    mp = MembershipsPage(page)
    mp.navigate_to(f"{DOMAIN}/membership/")
    return mp


@pytest.fixture
def reset_password(auth_credential):
    user = UserCredentials(email=get_required_env("TEST_USER_EMAIL_REAL"),
                           password=fake.password(length=6))

    create_user(auth_credential["access_token"],
                user.email,
                user.password)
    yield user
    try:
        delete_user_by_email(
            access_token=auth_credential["access_token"],
            email=user.email
        )
        print(f"\n[Teardown] Користувача {user.email} успішно видалено.")
    except Exception as e:
        print(f"\n[Teardown Error] Не вдалося видалити користувача {user.email}: {e}")




# --- Користувачі та допоміжні фікстури ---
@pytest.fixture
def test_user(auth_credential):
    test_email = fake.email(safe=True, domain="kdteam.test")
    print(test_email)
    test_pass = fake.password(length=6)
    test_user = create_user(
        auth_credential["access_token"],
        email=test_email,
        password=test_pass
    )
    test_user_id = test_user["data"]["id"]
    user_data = UserCredentials(
        email=test_email,
        password=test_pass,
        id=test_user_id
    )
    yield user_data
    resp = delete_user(
        auth_credential["access_token"],
        user_id=test_user_id
    )
    print(resp)

@pytest.fixture
def test_user_data() -> UserCredentials:
    user = UserCredentials(email=fake.email(safe=True, domain="kdteam.test"), password=fake.password(length=6))
    return user

@pytest.fixture
def cleanup_registered_user(auth_credential):
    """Після тесту видаляє за email користувачів, яких тест міг випадково створити."""
    emails: list[str] = []

    yield emails.append          # тест викликає cleanup_registered_user(email)
    print(emails)
    for email in emails:
        try:
            delete_user_by_email(
                access_token=auth_credential["access_token"],
                email=email,
            )

        except Exception:
            # користувача не було створено: це нормальний (очікуваний) результат
            pass


@pytest.fixture
def registration_user_real_data(auth_credential) -> UserCredentials:
    user_email = get_required_env("TEST_USER_EMAIL_REAL")
    user_password = fake.password(length=6)

    user = UserCredentials(email=user_email, password=user_password)

    # 1. Передаємо дані у тест
    yield user

    # 2. TEARDOWN: спрацьовує ЗАВЖДИ після тесту (PASS чи FAIL)
    try:
        # Якщо у вас є ID або ви можете отримати його за email/видалити за email:
        delete_user_by_email(
            access_token=auth_credential["access_token"],
            email=user.email
        )
        print(f"\n[Teardown] Користувача {user.email} успішно видалено.")
    except Exception as e:
        print(f"\n[Teardown Error] Не вдалося видалити користувача {user.email}: {e}")

@pytest.fixture
def not_verified_user(auth_credential, test_user_data):
    user = UserCredentials(
        email=test_user_data.email,
        password=test_user_data.password
    )

    response = register_user(
        access_token=auth_credential["access_token"],
        email=user.email,
        password=user.password,
        verification=True
    )
    yield user
    user_id = response["data"]["id"]
    try:
        delete_user(
            auth_credential["access_token"],
            user_id=user_id
        )
        print(f"\n[Teardown] Користувача {user.email}({user_id}) успішно видалено.")
    except Exception as e:
        print(f"\n[Teardown Error] Не вдалося видалити користувача {user.email}({user_id}): {e}")


@pytest.fixture(scope="session")
def admin_credential():
    return {
        "email": get_required_env("ADMIN_EMAIL"),
        "password": get_required_env("ADMIN_PASSWORD"),
    }

@pytest.fixture(scope="session")
def auth_credential(auth_admin):
    return {
        "access_token": auth_admin
    }


@pytest.fixture(scope="session")
def auth_admin(admin_credential):
    token = os.getenv("ADMIN_TOKEN")
    if token:
        return token
    return authorization(**admin_credential)["data"]["access_token"]


@pytest.fixture()
def mail_service() -> MailIMAP:
    return MailIMAP()
