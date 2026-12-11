class RegisterErrors:
    EMAIL_DISPOSABLE_ERROR = "Please use an email address that is not registered on a disposable email service."
    EMAIL_IS_REQUIRED = "The email field is required."

    # формат email: яке правило впало першим
    EMAIL_VALID = "The email must be a valid email address."         # email (RFC-синтаксис)
    EMAIL_VALID_STRICT = "The email must be valid email address."    # ValidEmail; текст без «a» — баг 2
    EMAIL_FORMAT = "The email format is invalid."                    # not_regex:/[А-Яа-яЁё]/u
    EMAIL_MIN = "The email must be at least 5 characters."           # min:5
    EMAIL_MAX = "The email must not be greater than 100 characters." # max:100

    PASSWORD_REQUIRED = "The password field is required."
    PASSWORD_MIN = "The password must be at least 6 characters."
    PASSWORD_MAX = "The password must not be greater than 255 characters."