class PaymentError(Exception):
    pass


class PaymentConfigurationError(PaymentError):
    pass


class PaymentCreationError(PaymentError):
    pass


class OrderValidationError(PaymentError):
    pass
