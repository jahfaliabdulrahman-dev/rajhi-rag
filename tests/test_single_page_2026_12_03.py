"""المرحلةُ ٢ من مراجعة الواجهة (النموذجُ الذي أقرّه المالك 2026-12-03) — كلُّ سلوكٍ جديدٍ يحرسه ضابط.

١. صفحةٌ واحدة: الكشفُ والمحادثةُ جنبًا إلى جنب، بلا تبويبات.
٢. «يحتاج نظرتك»: الصفوفُ المخالفةُ بسببها، وزرٌّ يعرضها في الجدول.
٣. لوحةُ الأدلّة (قرارُ المالك 2026-12-02): ما استشهد به الجوابُ ∪ ما دخل في الحساب افتراضًا،
   والأثرُ كلُّه خلف «اعرض كل ما فحصه».
"""
from __future__ import annotations

import pathlib

from test_try_now import public  # noqa: F401 — السطحُ العامّ بفخّ الشبكة

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_the_page_has_no_tabs_and_puts_the_table_beside_the_chat():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "gr.Tabs()" not in app and "gr.Tab(" not in app
    assert 'elem_classes=["pane", "pane-table"]' in app and 'elem_classes=["pane", "pane-chat"]' in app
    assert app.index('"pane-table"') < app.index('"pane-chat"') < app.index("xlsx_btn = gr.Button")


def test_needs_your_look_names_the_row_and_its_reason(public):  # noqa: F811
    app, visitor = public
    sess = visitor()
    app.try_now(sess)
    assert app._suspect_nos(sess) == [22]
    body = app.needs_look_html(sess)
    assert "صفّ 22" in body and "12,327.49" in body and "فرقَ الرصيد" in body
    table = app.show_suspects_in_table(sess)
    assert list(table["#"]) == [22]
    assert app.needs_look_html(visitor()) == ""          # بلا كشف ⇒ لا بطاقة


def _answer(app, sess, monkeypatch, **res_kw):
    from statement_qa import qa

    res = qa.QAResult(answer="جوابٌ مصطنع", sources=[], citation_mode="typed", answer_kind="figure",
                      **res_kw)
    monkeypatch.setattr(qa, "answer_question", lambda *a, **k: res)
    monkeypatch.setattr(qa, "build_llm", lambda **k: object())
    monkeypatch.setattr(app, "build_index", lambda _chunks: object())   # لا نموذجَ تضمينٍ في الضابط
    history, _q, sess = app.prepare_ask("سؤال", [], sess)
    return app.ask_followup(history, "sk-or-test", sess)


def test_the_evidence_shows_what_built_the_answer_and_folds_the_search(public, monkeypatch):  # noqa: F811
    app, visitor = public
    sess = visitor()
    app.try_now(sess)
    # جمعَ الحسابُ ٤ صفوف واستشهد النموذجُ بثلاث، ومرّ البحثُ بستّةٍ أخرى
    _chat, _src, raw, note = _answer(app, sess, monkeypatch, cited_row_ids=[7, 20, 30],
                                     computed_row_nos=[7, 20, 30, 35],
                                     used_row_nos=[2, 3, 4, 5, 6, 7, 8, 20, 30, 35])
    df = raw["value"]
    assert list(df["#"]) == [7, 20, 30, 35], "ما دخل في الحساب يُعرض كلُّه (بروفةُ CP1)"
    assert "اعرض كل ما فحصه" in note["value"]
    toggle = app._evidence_toggle(sess)
    assert toggle["visible"] and "10 صفوف" in toggle["label"]
    all_df, _ = app.evidence_view(True, sess)
    assert len(all_df["value"]) == 10
    assert list(app.show_evidence_in_table(False, sess)["#"]) == [7, 20, 30, 35]
    assert len(app.show_evidence_in_table(True, sess)) == 10


def test_when_nothing_is_hidden_there_is_no_toggle(public, monkeypatch):  # noqa: F811
    app, visitor = public
    sess = visitor()
    app.try_now(sess)
    _chat, _src, raw, _note = _answer(app, sess, monkeypatch, cited_row_ids=[7],
                                      computed_row_nos=[7, 20], used_row_nos=[7, 20])
    assert list(raw["value"]["#"]) == [7, 20]
    assert not app._evidence_toggle(sess)["visible"]


def test_computed_rows_come_from_the_computing_tools_only():
    from statement_qa.qa_tools import computed_rows_from_trace

    trace = [{"tool": "search_rows", "row_nos": [1, 2, 3]},
             {"tool": "sum_movements", "row_nos": [3, 9]},
             {"tool": "count_movements", "row_nos": [9, 11]}]
    assert computed_rows_from_trace(trace) == [3, 9, 11]


def test_the_evidence_list_is_readable_beside_the_chat():
    """الجدولُ الكامل بعشرة أعمدةٍ لا يُقرأ في عمودٍ ضيّق ⇒ قائمةٌ مضغوطةٌ برقم الصفّ وتاريخه وبيانه ومبلغه."""
    import pandas as pd
    import app

    df = pd.DataFrame([{"#": 4, "استشهد به الجواب": "✓", "التاريخ": "2026/01/03", "الوصف": "سداد فاتورة",
                        "مدين": "733.43", "دائن": "", "الحالة": "✓"},
                       {"#": 9, "استشهد به الجواب": "", "التاريخ": "2026/01/08", "الوصف": "<b>x</b>",
                        "مدين": "", "دائن": "190.03", "الحالة": "⚠ مشبوه"}])
    out = app.evidence_list_html(df)
    assert "صفّ 4" in out and "733.43 مدين" in out and "190.03 دائن" in out
    assert out.count('class="cited"') == 1 and 'class="flag"' in out
    assert "<b>x</b>" not in out, "نصُّ البيان يُهرَّب"
    assert app.evidence_list_html(pd.DataFrame()) == "" and app.evidence_list_html(None) == ""


def test_an_answer_with_citations_but_no_trace_still_shows_them(public, monkeypatch):  # noqa: F811
    """**مقيسٌ في CI (الفاحصُ الثابت 2026-12-03):** فرعُ «بلا أثر» كان يقرأ اسمًا غيرَ معرَّف ⇒ انهيار."""
    app, visitor = public
    sess = visitor()
    app.try_now(sess)
    _chat, _src, raw, _note = _answer(app, sess, monkeypatch, cited_row_ids=[9], used_row_nos=[],
                                      unsupported_citations=[9])
    assert list(raw["value"]["#"]) == [9]
    assert app.show_evidence_in_table(False, sess)["#"].tolist() == [9]
