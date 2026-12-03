"""**النوعُ يتبع الشيءَ المسؤولَ عنه لا ما في الجواب من أرقام** (2026-12-03 · قرارُ المالك «عالجه ثم أعد الخمسين»).

قِيس في r137 على `de67356`: سؤالُ امتناعٍ عن حقلٍ لا يطبعه الكشف أخطأ ثلاثًا من ستّ — مرّتين كتب النصُّ «غيرُ موجود»
وأُعلن `figure` (لأنّ الجوابَ ذكر صفحةً وصفوفًا)، ومرّةً نُسبت سلسلةُ أرقامٍ من وصف الحركات إلى معنىً لم يُسمِّه الكشف.
وهذه الضوابطُ مجّانيّة: تحرس أنّ القاعدةَ تبلغ النموذجَ من موضعَيه (التلقين ووصف الحقل)، وأنّها **عامّة** لا تُسمّي
سؤالَ القياس. **والحكمُ على أثرها هو الخمسون المدفوعة** (`docs/product-journey.md` §٦)، لا هذا الملف.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def test_the_agent_prompt_says_the_kind_follows_what_was_asked():
    from statement_qa.qa import AGENT_SYSTEM_PROMPT as P

    assert "وتتبع الشيءَ المسؤولَ عنه لا ما في جوابك" in P
    assert "وكلّما قال\n   نصُّ جوابك إنّ المطلوبَ غيرُ موجود" in P, "نصٌّ يقول «غيرُ موجود» ونوعٌ `figure` — يجب أن يُمنع صراحةً"
    assert "سلسلةَ أرقامٍ من وصف حركةٍ" in P, "نسبةُ أرقام الوصف إلى معنىً لم يُسمَّ — يجب أن تُمنع صراحةً"


def test_the_kind_field_tells_the_model_the_same_rule():
    pytest.importorskip("pydantic")
    from statement_qa.qa import Answer

    desc = Answer.model_fields["kind"].description or ""
    assert "يتبع الشيءَ المسؤولَ عنه" in desc
    assert "ولو ذُكرت صفحةٌ أو صفٌّ" in desc
    schema = json.dumps(Answer.model_json_schema(), ensure_ascii=False)
    assert "يتبع الشيءَ المسؤولَ عنه" in schema, "القاعدةُ لم تبلغ المخطّطَ المُرسَل"


def test_the_rule_is_general_not_the_measured_question():
    """القاعدةُ لا تُسمّي سؤالَ القياس ولا حقلَه — وإلّا صار القياسُ يقيس نفسَه."""
    from statement_qa.qa import AGENT_SYSTEM_PROMPT as P

    try:
        from statement_qa.qa import Answer
        desc = Answer.model_fields["kind"].description or ""
    except ImportError:
        desc = ""
    for leak in ("abs-05", "هويّة", "هوية", "المستفيد"):
        assert leak not in P and leak not in desc, f"القاعدةُ تُسمّي سؤالَ القياس: {leak!r}"


def test_rule_six_does_not_keep_the_old_definition_beside_the_new_one():
    """**لا ترقيع (مراجعةُ PR #134):** السطرُ القديم «`figure` إن حمل الجوابُ رقمًا» بقي فوق التصحيح فقالت القاعدةُ
    الشيءَ وضدَّه — والتعريفُ واحدٌ الآن، فلا يعود القديمُ بجانبه."""
    from statement_qa.qa import AGENT_SYSTEM_PROMPT as P

    assert "إن حمل الجوابُ رقمًا" not in P, "التعريفُ القديم لـ`figure` عاد بجانب الجديد"
    rule6 = P[P.index("6. "):P.index("7. ")]
    assert rule6.count("`figure`") == 1, "القاعدةُ ٦ تعرّف `figure` أكثرَ من مرّة"
