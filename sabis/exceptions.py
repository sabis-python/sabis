class IncorrectAuthentication(Exception):
    pass

class NotLoggedIn(Exception):
    pass

class SDPRequestError(Exception):
    pass

class QuizPermissionError(Exception):
    pass

class SDPDataMissing(KeyError):
    """Raised when some necessary data is missing."""

class JWTFormatError(TypeError):
    """Raised when something is wrong with the JWT format string"""
