class AuthLocators:
    # Локатори форми Авторизації (Login)
    LOGIN_FORM = "#form-login"
    LOGIN_EMAIL_FIELD = "input[name='email']"
    LOGIN_PASS_FIELD = "input[name='password']"
    SESSION_HAS_ENDED_MODAL = ".auth__modal-container"
    # Локатори форми Реєстрації (Registration)
    REGISTRATION_FORM = "#form-registration"
    REG_EMAIL_FIELD = "input[name='re-name']"
    REG_PASS_FIELD = "input[name='re-password']"
    VALIDATE_MESSAGE = "el => el.validity.valueMissing"