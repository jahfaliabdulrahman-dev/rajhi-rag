"""ملاحظاتُ تجربة المالك (2026-12-02) — كلُّ إصلاحٍ يحرسه ضابطٌ هنا.

١. فلترُ التاريخ كان لا يعمل حين يُكتب التاريخُ بشكل الجدول (`2013/11/01`)، ولا اختيارَ سريعَ للشهر.
٢. سطرُ إجماليات الصفحة قُرئ صفًّا فعُرض «⚠ مشبوه» (صفّ ١٣) — وهو ليس حركة.
٣. أسئلةٌ: قال الوكيلُ «بلا تاريخ» لصفٍّ مؤرَّخ، وقدّم رصيدًا (٢٤٬٨٢٦) على أنه إيداع، ولم يجد أداةً
   لـ«أكبر من ٢٠ ألفًا» و«أقلّ من ١٠ ريالات».
"""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

ROWS = [
    {"page": 1, "date": "", "movement": None, "balance": "0.00", "side": "", "type": "",
     "desc": "الرصيد الافتتاحي", "kind": "opening", "opening": True},
    {"page": 1, "date": "20150514", "movement": "5000.00", "balance": "24,826.00",
     "side": "credit", "type": "", "desc": "ايداع الصراف الالي Cash Deposit", "kind": "txn"},
    {"page": 1, "date": "20150515", "movement": "20000.00", "balance": "4,826.00",
     "side": "debit", "type": "", "desc": "التحويل من الحساب الى حساب", "kind": "txn"},
    {"page": 1, "date": "20150726", "movement": "21000.00", "balance": "25,826.00",
     "side": "credit", "type": "", "desc": "ايداع نقدي", "kind": "txn"},
    {"page": 1, "date": "20150801", "movement": "9.00", "balance": "25,817.00",
     "side": "debit", "type": "", "desc": "رسوم", "kind": "txn"},
    # سطرُ إجماليات قرأه القارئ صفًّا: لا فرقَ رصيد (الحركةُ المشتقّة صفر)
    {"page": 1, "date": "", "movement": "0", "balance": "25,817.00",
     "side": "", "type": "", "desc": "", "kind": "txn"},
]


def _tools(trace=None):
    pytest.importorskip("langchain_core")
    from statement_qa.qa_tools import make_qa_tools

    return {t.name: t for t in make_qa_tools([dict(r) for r in ROWS], trace=trace)}


# ── ١. فلترُ التاريخ ───────────────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def app():
    pytest.importorskip("gradio")
    import app as app_module

    return app_module


@pytest.mark.parametrize("typed, iso", [
    ("2013/11/01", "2013-11-01"),      # بشكل الجدول — كان يُرفض بصمت
    ("2013-11-01", "2013-11-01"),
    ("2013/11/1", "2013-11-01"),
    ("01/11/2013", "2013-11-01"),      # يومٌ/شهرٌ/سنة
    ("1-11-2013", "2013-11-01"),
    ("٢٠١٣/١١/٠١", "2013-11-01"),
])
def test_the_date_filter_reads_what_people_type(app, typed, iso):
    assert app._date_arg(typed) == iso


def test_an_impossible_date_is_still_refused(app):
    assert app._date_arg("31/02/2013") == ""
    assert app._date_arg("غدًا") == ""


def test_a_month_fills_its_whole_range(app):
    assert app.month_range("2013/11") == ("2013/11/01", "2013/11/30")
    assert app.month_range("2016/02") == ("2016/02/01", "2016/02/29")
    assert app.month_range("") == ("", "")


# ── ٢. سطرُ الإجماليات ليس «مشبوهًا» ────────────────────────────────────────────────────
def test_a_totals_line_read_as_a_row_is_named_not_flagged():
    from statement_qa.render import NON_MOVEMENT_LABEL, is_non_movement, row_record

    line = {"page": 1, "kind": "txn", "movement": "0", "balance": "100.00", "side": "",
            "ok": False, "desc": "", "date": "20131129", "date_source": "inherited"}
    assert is_non_movement(line)
    rec = row_record(13, line, {})
    assert rec["الحالة"] == NON_MOVEMENT_LABEL and "مشبوه" not in rec["الحالة"]
    assert rec["التاريخ"] == "—" and rec["مدين"] == rec["دائن"] == ""
    # والحركةُ الحقيقيّةُ المخالفةُ للسلسلة تبقى «مشبوهة»
    bad = {**line, "movement": "750.00", "side": "debit"}
    assert not is_non_movement(bad)
    assert "مشبوه" in row_record(14, bad, {})["الحالة"]


def test_the_kpi_does_not_count_a_totals_line_as_suspect(app):
    rows = [{"ok": False, "kind": "txn", "movement": "0", "balance": "1"},
            {"ok": False, "kind": "txn", "movement": "5", "balance": "1"},
            {"ok": True, "kind": "txn", "movement": "5", "balance": "1"}]
    assert app._n_suspect(rows) == 1


# ── ٣. أدواتُ الأسئلة ──────────────────────────────────────────────────────────────────
def test_every_listed_row_carries_its_date():
    out = _tools()["search_rows"].invoke({"keyword": "ايداع"})
    assert "بتاريخ 2015-05-14" in out and "بتاريخ 2015-07-26" in out


def test_deposits_above_a_threshold_are_movements_not_balances():
    """«إيداعاتٌ أكبر من ٢٠ ألفًا»: ٢١٬٠٠٠ وحدَه — لا الرصيدُ ٢٤٬٨٢٦ ولا التحويلُ الصادر."""
    out = _tools()["search_rows"].invoke({"side": "دائن", "amount_min": 20000.01})
    assert out.startswith("1 حركة") and "21,000.00" in out and "24,826.00 —" not in out


def test_small_movements_exclude_the_totals_line():
    t = _tools()
    out = t["search_rows"].invoke({"amount_max": 9.99})
    assert out.startswith("1 حركة") and "9.00" in out
    assert "العدد = 1" in t["count_movements"].invoke({"amount_max": 9.99})
    assert "المجموع = 20,000.00" in t["sum_movements"].invoke({"side": "مدين", "amount_min": 10000})


def test_the_highest_balance_says_it_is_a_balance_after_a_movement():
    out = _tools()["balance_extremes"].invoke({})
    assert "أعلى رصيد = 25,826.00" in out
    assert "بتاريخ 2015-07-26" in out and "مبلغها 21,000.00" in out
    assert "والرصيدُ ليس مبلغَ حركة" in out


# ── المرحلة ١: ما يراه المستخدم ─────────────────────────────────────────────────────────
def test_the_reading_certificate_speaks_the_users_language_and_keeps_the_details(app):
    rows = [{"kind": "txn", "movement": "5", "balance": "1", "ok": True, "page": 1},
            {"kind": "txn", "movement": "0", "balance": "1", "ok": False, "page": 1},   # سطرُ إجماليات
            {"kind": "txn", "movement": "7", "balance": "1", "ok": False, "page": 2}]
    tech = "✅ تمّت قراءة صفحتين • الكلفة: $0.1 · نداءات 3 • تحقق الفوتر: 2/2 مطابق"
    out = app.reading_certificate(rows, {1: "ok", 2: "ok"}, 2, tech)
    head, _, details = out.partition("<details>")
    assert "صفحتان · 2 حركة" in head and "صفٌّ واحد يحتاج نظرتك" in head
    assert "نداءات" not in head and "الكلفة" not in head          # لا لغةَ محرّكٍ في الواجهة
    assert "نداءات 3" in details and "تحقق الفوتر: 2/2 مطابق" in details   # والتفصيلُ باقٍ بالحرف
    clean = app.reading_certificate(rows[:1], {1: "ok"}, 1)
    assert clean.startswith("### ✓") and "لا صفَّ يحتاج نظرتك" in clean


def test_a_question_that_ran_out_of_steps_gets_one_helpful_message():
    from types import SimpleNamespace

    from statement_qa.render import LIMIT_HIT_MESSAGE, answer_text

    res = SimpleNamespace(answer="لم أصل إلى جوابٍ ضمن حدّ الخطوات", limit_hit=True,
                          tools_failed=True, truncated=False, ungrounded=False)
    shown = answer_text(res, page_of={}, verdicts={})
    assert shown == LIMIT_HIT_MESSAGE and "حدّ الخطوات" not in shown
