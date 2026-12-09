import pytest

from test_data.disposable_domains import DISPOSABLE_DOMAINS
from test_data.emails_negative_cases import EMPTY_EMAIL_CASES
from utils.fake_user_data import fake
from test_data.errors.register_errors import RegisterErrors


@pytest.mark.regression
@pytest.mark.register
class TestRegister:
    @pytest.mark.negative
    @pytest.mark.parametrize("domain", DISPOSABLE_DOMAINS, ids=lambda d: d)
    def test_register_disposable_domains(self, domain, sign_up_page, ):
        sign_up_page.registration(email=fake.email(domain=domain), password=fake.password())
        sign_up_page.register_error_alert_is_visible(RegisterErrors.EMAIL_DISPOSABLE_ERROR)

    @pytest.mark.negative
    def test_email_already_registered(self, sign_up_page, test_user):
        sign_up_page.registration(email=fake.email(), password=fake.password())

    @pytest.mark.negative
    @pytest.mark.parametrize("empty_email", EMPTY_EMAIL_CASES)
    def test_registration_required_field_email(self, sign_up_page, empty_email, cleanup_registered_user):
        sign_up_page.registration(email=empty_email, password=fake.password())
        match empty_email:
            case "":
                sign_up_page.email_field_is_required()
            case _ if empty_email.isspace():
                sign_up_page.register_error_alert_is_visible(RegisterErrors.EMAIL_IS_REQUIRED)
