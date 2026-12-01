"""**بوّابات الانكشاف: توجد · وقابلةٌ للتنفيذ · وتَعَضّ فعلًا** (قاعدة ٧ — سمٌّ لكلّ بوابة).

الحادثةُ التي وُلدت منها: سِرٌّ + أرقامٌ حقيقيّة دخلت **التزامًا**، فنُقّي التاريخُ **ثلاث مرّات**،
ثم قِيس أنّ الكائناتَ لا تزال مرئيّةً عبر `refs/pull/*` (**١١٣** مرجعاً · **٦٥٤** التزاماً · **١٢٣**
شكلاً من مبالغَ حقيقيّة) — وهي **غيرُ قابلةٍ للفكّ من جهة العميل**. ⇒ المنعُ **قبل وجود الكائن**.

وهذه الضوابطُ تقيس **البوّابةَ نفسَها** (لا المنتَج): لو حُذف الخطّاف أو فُقد إذنُ التنفيذ أو
أُفرِغ نصُّه، تسقط هنا — قبل أن تُصدَّق دعوى الحماية.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".githooks"
PRE_COMMIT = HOOKS / "pre-commit"
PRE_PUSH = HOOKS / "pre-push"


def _git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)


def test_both_hooks_exist_and_are_executable():
    """**بوّابةٌ بلا خطّافٍ مُنفَّذٍ = دعوى حمايةٍ كاذبة** (والخطّافاتُ تُقرأ من `.githooks` بـ`core.hooksPath`)."""
    assert HOOKS.is_dir(), "مجلّدُ الخطّافات مفقود"
    for h in (PRE_COMMIT, PRE_PUSH):
        assert h.is_file(), f"خطّافٌ مفقود: {h.name}"
        assert os.access(h, os.X_OK), f"خطّافٌ غيرُ قابلٍ للتنفيذ: {h.name} (chmod +x)"
    # **والإعدادُ المحلّيّ لا ينتقل مع الاستنساخ** (أمسكه المدقّق في مراجعة ٥٣: نسخةٌ نقيّة ⇒ ضابطٌ يسقط).
    # فالمقصودُ هنا: ألّا يُشير إلى مكانٍ آخر؛ وكونُه غيرَ مضبوطٍ **حالٌ معلومة**: الخطّافاتُ لا تحرس تلك
    # النسخة، وCI وحدَه يعمل عند الجميع (وهذا مكتوبٌ في `docs/QA_CHECKLIST.md` و`docs/OPERATIONS.md`).
    cfg = _git("config", "core.hooksPath", cwd=ROOT).stdout.strip()
    assert cfg in (".githooks", str(HOOKS), ""), \
        f"`core.hooksPath` يشير إلى مكانٍ غير متوقَّع ⇒ الخطّافاتُ لا تُشغَّل (القيمة: {cfg!r})"


def test_each_hook_documents_its_own_install_line():
    """**بوّابةٌ لا تُركَّب لا تحرس**: كلُّ ملفّ خطّافٍ يحمل سطرَ التركيب بنفسه (فيُقرأ من مكانه)."""
    line = "git config core.hooksPath .githooks"
    for h in (PRE_COMMIT, PRE_PUSH):
        assert line in h.read_text(encoding="utf-8"), f"{h.name} لا يوثّق سطرَ التركيب ⇒ يُنسى في نسخةٍ نقيّة"


def test_the_pre_commit_gate_bites_on_a_staged_evidence_file(tmp_path):
    """**السمُّ**: ملفُّ أدلّة/سرٍّ في الفهرس ⇒ الخطّافُ يرفض (rc=1) ويسمّي الصنف.

    (وهو الصنفُ الذي كلّف ثلاثَ تنقيات: `data/.amount-guard-key` والقائمةُ المنشورة.)
    """
    repo = tmp_path / "r"
    repo.mkdir()
    _git("init", "-q", cwd=repo)
    _git("config", "user.email", "t@t", cwd=repo)
    _git("config", "user.name", "t", cwd=repo)
    (repo / "data").mkdir()
    (repo / "data" / ".amount-guard-key").write_text("x\n", encoding="utf-8")
    _git("add", "-f", "data/.amount-guard-key", cwd=repo)

    r = subprocess.run([str(PRE_COMMIT)], cwd=str(repo), capture_output=True, text=True)
    assert r.returncode == 1, f"الخطّافُ مرّر ملفَّ أدلّةٍ مُدرَجًا (rc={r.returncode})"
    assert "أدلّة" in r.stdout and "amount-guard-key" in r.stdout


def test_the_pre_commit_gate_passes_an_empty_index(tmp_path):
    """**الضابطُ الموجب**: فهرسٌ فارغٌ ⇒ لا يُعطّل التزامًا (وإلا صار حافزَ `--no-verify`)."""
    repo = tmp_path / "r2"
    repo.mkdir()
    _git("init", "-q", cwd=repo)
    r = subprocess.run([str(PRE_COMMIT)], cwd=str(repo), capture_output=True, text=True)
    assert r.returncode == 0, f"الخطّافُ عطّل فهرسًا فارغًا (rc={r.returncode}): {r.stdout[:200]}"


def test_the_pre_commit_gate_fails_closed_when_the_scanner_is_absent(tmp_path):
    """**وضعُه عند الغياب مُعلَن: يفشل مُغلَقًا** — نسخةٌ بلا `tools/amount_guard.py` لا تمرّ بصمت.

    (وهو الفرقُ المقصود عن `pre-push`: الغائبُ هناك **أداةُ تطوير** (`pyflakes`) فلا تُسقِط شيئًا،
    وهنا **ماسحُ أمن**؛ وتمريرُ ما لم يُمسح هو بعينه الفشلُ المفتوح الذي أُمسك في حيّاز الانكشاف.)
    """
    repo = tmp_path / "r3"
    repo.mkdir()
    _git("init", "-q", cwd=repo)
    _git("config", "user.email", "t@t", cwd=repo)
    _git("config", "user.name", "t", cwd=repo)
    (repo / "a.txt").write_text("نصٌّ بريء\n", encoding="utf-8")
    _git("add", "a.txt", cwd=repo)
    r = subprocess.run([str(PRE_COMMIT)], cwd=str(repo), capture_output=True, text=True)
    assert r.returncode != 0, "خطّافُ أمنٍ مرّر ملفًّا بلا أن يمسحه ⇒ فشلٌ مفتوح"


# ---------------------------------------------------------------------------------------------
# R62-F1: **الخطّافُ لا يُسقط دفعاً مشروعاً** — يُنفَّذ الخطّافُ **الحقيقيّ** (لا نصٌّ منسوخ)
# بمدخلاتٍ مقيسةٍ من git نفسِه. الحادثة: سطرُ التذكير كان آخرَ سطرٍ بلا `exit 0` ⇒ خروجُ الخطّاف
# = خروجُه ⇒ دفعُ وسمٍ/حذفِ فرعٍ/دفعٍ بلا جديد يُرفض صامتاً، ويُصنع بذلك حافزُ `--no-verify`
# الذي يُسقط الحارسَين الأمنيّين — وهو ما حذّر منه رأسُ الخطّاف نفسُه.
# ---------------------------------------------------------------------------------------------
_Z = "0" * 40          # sha الوجهة لمرجعٍ جديد — يُبنى ولا يُكتب (قاعدةُ الأرقام الطويلة)
_A = "f191a935c6ebe3536337678e91104ca5e2310c40"
_B = "17fc94a76958d96b385dfdcdd01b56c88a1a45a3"
_PUSH_SHAPES = (
    ("update", f"refs/heads/main {_A} refs/heads/main {_Z}"),
    ("tag", f"refs/tags/v1 {_A} refs/tags/v1 {_Z}"),
    ("delete", f"(delete) {_Z} refs/heads/old {_A}"),
    ("detached-head", f"HEAD {_B} refs/heads/new {_Z}"),
    ("no-op (stdin فارغ)", ""),
)


def _pre_push_sandbox(tmp_path: Path) -> Path:
    """نسخةٌ تحمل الخطّافَ الحقيقيَّ وأدواتٍ بديلة (تُخرج 0) ⇒ يُقاس **خروجُ الخطّاف** لا حرّاسُه."""
    repo = tmp_path / "pushbox"
    (repo / "tools").mkdir(parents=True)
    _git("init", "-q", cwd=repo)
    _git("config", "user.email", "t@t", cwd=repo)
    _git("config", "user.name", "t", cwd=repo)
    _git("config", "core.hooksPath", ".githooks", cwd=repo)
    hooks = repo / ".githooks"
    hooks.mkdir()
    shutil.copy2(PRE_PUSH, hooks / "pre-push")                    # الخطّافُ الحقيقيّ كما هو
    for name in ("publish_guard.py", "amount_guard.py", "static_gate.py"):
        (repo / "tools" / name).write_text("raise SystemExit(0)\n", encoding="utf-8")
    shutil.copy2(ROOT / "tools" / "ci_report.py", repo / "tools" / "ci_report.py")   # والأداةُ الحقيقيّة
    (repo / "f.txt").write_text("x\n", encoding="utf-8")
    _git("add", "-A", cwd=repo)
    _git("commit", "-qm", "init", cwd=repo)
    return repo


@pytest.mark.parametrize("name,stdin", _PUSH_SHAPES)
def test_the_pre_push_hook_never_blocks_a_legitimate_push(tmp_path, name, stdin):
    """**الحاجبُ نفسُه:** كلُّ شكلِ دفعٍ مشروعٍ يخرج **صفراً**، والتذكيرُ يذكر ما يُقاس."""
    repo = _pre_push_sandbox(tmp_path)
    r = subprocess.run([str(repo / ".githooks" / "pre-push"), "origin", "git@example.invalid:x/y.git"],
                       cwd=str(repo), input=stdin, capture_output=True, text=True)
    assert r.returncode == 0, f"{name}: الخطّافُ أسقط دفعاً مشروعاً (rc={r.returncode}) — {r.stdout[-200:]}"
    assert "تذكيرُ الدفع" in r.stdout, f"{name}: والتذكيرُ موجود (لا صمت)"


def test_a_real_tag_push_passes_through_the_hook(tmp_path):
    """**الواقعةُ كما وقعت:** `git push` لوسمٍ — بمُدخَل git الحقيقيّ، بلا `--no-verify`."""
    bare = tmp_path / "rem.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True, text=True)
    repo = _pre_push_sandbox(tmp_path)
    _git("remote", "add", "origin", str(bare), cwd=repo)
    _git("tag", "v1", cwd=repo)
    r = subprocess.run(["git", "push", "origin", "v1"], cwd=str(repo), capture_output=True, text=True)
    assert r.returncode == 0, f"دفعُ وسمٍ رُفض بلا سبب: {r.stderr[-300:]}"
    assert "تذكيرُ الدفع" in r.stdout + r.stderr


def test_a_push_that_publishes_no_commit_does_not_run_the_static_gate(tmp_path):
    """2026-12-01: a branch deletion was refused by static_gate over a local file that no
    push publishes. A deletion (or no refs) publishes no code ⇒ the gate is skipped,
    **said aloud**; a push that publishes a commit still runs it and still blocks."""
    probe = subprocess.run(["python3", "-c", "import pyflakes"], capture_output=True)
    if probe.returncode != 0:
        pytest.skip("the hook's interpreter has no pyflakes ⇒ it skips static_gate anyway")
    repo = _pre_push_sandbox(tmp_path)
    (repo / "tools" / "static_gate.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
    hook = [str(repo / ".githooks" / "pre-push"), "origin", "git@example.invalid:x/y.git"]

    for stdin in (f"(delete) {_Z} refs/heads/old {_A}", ""):
        r = subprocess.run(hook, cwd=str(repo), input=stdin, capture_output=True, text=True)
        assert r.returncode == 0, f"a push with nothing to publish was blocked: {r.stdout[-300:]}"
        assert "static_gate تخطّى" in r.stdout, "the skip is declared, not silent"

    r = subprocess.run(hook, cwd=str(repo), input=f"refs/heads/main {_A} refs/heads/main {_Z}",
                       capture_output=True, text=True)
    assert r.returncode == 1, "a push that publishes a commit still runs the gate"
