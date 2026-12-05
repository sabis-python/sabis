from sabis.quizzes.student_answer import ComponentResults

from ...oop import SABISBaseModel, wire, QuestionT
from ..markdown_converter import ImageHandler, SABISMarkdownConverter
from pydantic import Field

class PartSettings(SABISBaseModel):
    correction_credit_rule: str = wire('CorrectionCreditRule')
    restricted_answer: bool = wire('RestrictedAnswers')


class Component(SABISBaseModel):
    parent_question: QuestionT = Field(repr = False)

    html_id: str = wire('P_ID')
    type_name: str = wire('P_Type')
    type_id: int = wire('P_TypeId')
    type_code: str = wire('P_TypeCode')
    images_dictionary: dict[str, str] = wire('imagesDictionary', default_factory=dict)

    parent_html_id: str | None = wire('P_ParentID', None)

    def parse(self):
        pass

    def set_result(self, start_result: ComponentResults):
        pass

    @classmethod
    def from_dict(cls, data: dict, parent_question: QuestionT):
        obj = super().from_dict(data, parent_question=parent_question)
        obj.parse()
        return obj

    @property
    def supports_values(self):
        return False

    @property
    def result(self) -> ComponentResults | None:
        return None

    @property
    def max_weight(self) -> float | None:
        return None

    def to_html(self):
        raise NotImplementedError("To be implemented")

    @property
    def markdown_image_handler(self):
        return ImageHandler(
            url_handler = self.parent_question.image_url_handler,
            image_component_dictionary = self.images_dictionary
        )

    def to_markdown(self, show_answer_key: bool = True):
        return SABISMarkdownConverter(
            show_answer_key = show_answer_key,
            image_handler = self.markdown_image_handler
        ).convert(self.to_html()).strip()
