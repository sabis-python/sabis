class IncorrectAuthentication(Exception):
    pass

class NotLoggedIn(Exception):
    pass

class SDPRequestError(Exception):
    pass

class QuizPermissionError(Exception):
    pass

class SDPDataMissing(Exception):
    """Raised when some necessary data is missing."""
