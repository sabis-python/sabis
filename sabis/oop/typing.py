from __future__ import annotations
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..menu import Menu, Category, Document
    from ..sdp import SDPSession
    from ..quizzes import Quiz, Question

    SDPSessionT = SDPSession
    MenuT = Menu
    CategoryT = Category
    DocumentT = Document
    QuizT = Quiz
    QuestionT = Question

else:
    SDPSessionT = Any
    MenuT = Any
    CategoryT = Any
    DocumentT = Any
    QuizT = Any
    QuestionT = Any
