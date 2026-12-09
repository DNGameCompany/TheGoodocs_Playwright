from pickle import FALSE

import pytest
from playwright.sync_api import Browser

from utils.environment_manager import DOMAIN
from utils.fake_user_data import fake, fake_ua
from test_data.emails_negative_cases import EMPTY_EMAIL_CASES, LOGIN_INVALID_EMAIL_CASES
from test_data.errors.auth_errors import AuthErrors


@pytest.mark.auth
@pytest.mark.regression
@pytest.mark.login
class TestAuth:
    @pytest.mark.negative
    @pytest.mark.parametrize("empty_email", EMPTY_EMAIL_CASES)
    def test_login_required_field_email(self, log_in_page, test_user_data, empty_email):
        log_in_page.login(email=empty_email, password=test_user_data.password, negative=True)
        match empty_email:
            case "":
                log_in_page.email_field_is_required()
            case _ if empty_email.isspace():
                log_in_page.login_error_alert_is_visible(AuthErrors.EMAIL_REQUIRED)


    @pytest.mark.negative
    def test_login_required_field_password(self, log_in_page, test_user_data):
        log_in_page.login(email=test_user_data.email, password="")
        log_in_page.password_field_is_required()

    @pytest.mark.negative
    @pytest.mark.parametrize("test_email", LOGIN_INVALID_EMAIL_CASES)
    def test_login_validate_field_email(self, log_in_page, test_email, cleanup_registered_user):
        log_in_page.login(email=test_email, password=fake.password(), negative=True)
        log_in_page.login_error_alert_is_visible(AuthErrors.EMAIL_VALID)


    @pytest.mark.positive
    def test_login_validate_field_email_uppercase(self, log_in_page, test_user):
        log_in_page.login(email=test_user.email, password=test_user.password)
        log_in_page.user_logged_in_success()


    @pytest.mark.negative
    def test_login_email_not_registered(self, log_in_page, test_user_data):
        log_in_page.login(email=test_user_data.email, password=test_user_data.password)
        log_in_page.login_error_alert_is_visible(AuthErrors.EMAIL_PASSWORD_INCORRECT)

    @pytest.mark.negative
    def test_login_invalid_password(self, log_in_page, test_user, test_user_data):
        log_in_page.login(email=test_user.email, password=test_user_data.password)
        log_in_page.login_error_alert_is_visible(AuthErrors.EMAIL_PASSWORD_INCORRECT)

    @pytest.mark.negative
    def test_login_user_not_verified(self, log_in_page, not_verified_user):
        log_in_page.login(
            email=not_verified_user.email,
            password=not_verified_user.password,
            negative=True
        )
        log_in_page.login_error_alert_is_visible(AuthErrors.EMAIL_VERIFY)

    @pytest.mark.negative
    @pytest.mark.serial
    def test_second_login_logs_out_first_device(
            self, log_in_page, second_device_login_page, test_user, page
    ):
        # Пристрій 1
        log_in_page.login(test_user.email, test_user.password)
        log_in_page.user_logged_in_success()

        # Пристрій 2, той самий акаунт
        second_device_login_page.login(test_user.email, test_user.password)
        second_device_login_page.user_logged_in_success()

        # Пристрій 1: сесія має бути завершена
        page.goto(f"{DOMAIN}/personal/")
        log_in_page.session_has_ended_modal_is_visible()

