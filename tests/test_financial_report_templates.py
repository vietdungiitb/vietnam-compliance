"""Mẫu Financial Report Template B01-DN/B02-DN theo TT99 (Phụ lục IV).

Test thuần Python (không cần site): validate schema 2 template JSON, quy ước
reference_code dạng identifier (engine safe_eval theo tên biến), mã số chính
thức, filter khớp TK thật trong 3 chart VN của repo, coverage/disjointness,
và hành vi Patch 2 bằng stub sys.modules.

Fail-before: viết trước khi tạo file template và sửa Patch 2 — phải đỏ vì
thiếu file JSON và Patch 2 cũ return sớm không sync template VN.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TPL_DIR = ROOT / "vietnam_compliance" / "vietnam_compliance" / "financial_report_template"
BS_FILE = TPL_DIR / "bao_cao_tinh_hinh_tai_chinh_tt99" / "bao_cao_tinh_hinh_tai_chinh_tt99.json"
PL_FILE = TPL_DIR / "bao_cao_ket_qua_kinh_doanh_tt99" / "bao_cao_ket_qua_kinh_doanh_tt99.json"
COA_DIR = ROOT / "vietnam_compliance" / "accounting" / "chart_of_accounts"
CHART_FILES = ("vn_tt99.json", "vn_tt200.json", "vn_tt133.json")

VN_CHART = "Vietnam - Hệ thống tài khoản TT99/2025"

#: TK không trình bày trực tiếp trên B01/B02 — whitelist kèm lý do (coverage).
WHITELIST_PREFIXES = (
    "911",  # tổng hợp kết chuyển kết quả kinh doanh
    "621",
    "622",
    "623",
    "627",
    "631",  # chi phí sản xuất tập hợp, vốn hoá vào 154/632
    "6111",
    "6112",  # mua hàng theo kiểm kê định kỳ, kết chuyển vào giá vốn/tồn kho
    "441",
    "461",
    "466",  # nguồn vốn đầu tư XDCB/kinh phí sự nghiệp (TT200), ngoài B01-DN thông thường
)


def load_template(path: Path) -> dict:
    assert path.exists(), f"thiếu file template: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def load_templates() -> dict[str, dict]:
    return {"BS": load_template(BS_FILE), "PL": load_template(PL_FILE)}


# ---------------------------------------------------------------------------
# Đọc cây tài khoản -> danh sách lá (số TK, tên TK, gợi ý root_type)
# ---------------------------------------------------------------------------


def _root_hint(top: str) -> str | None:
    if top.startswith(("Doanh thu", "Thu nhập")):
        return "Income"
    if top.startswith(("Chi phí", "Xác định")):
        return "Expense"
    return None


def chart_leaves(fname: str) -> list[dict]:
    data = json.loads((COA_DIR / fname).read_text(encoding="utf-8"))
    leaves: list[dict] = []

    def walk(node: dict, segments: list[str]) -> None:
        child_dicts = [v for v in node.values() if isinstance(v, dict)]
        number = node.get("account_number")
        if number and not child_dicts:
            last = segments[-1] if segments else ""
            name = re.sub(r"^\d+\s*-\s*", "", last)
            leaves.append(
                {
                    "account_number": str(number),
                    "account_name": name,
                    "root_type": _root_hint(segments[0]) if segments else None,
                }
            )
        for key, value in node.items():
            if isinstance(value, dict):
                walk(value, [*segments, key])

    walk(data["tree"], [])
    return leaves


@pytest.fixture(scope="module")
def charts() -> dict[str, list[dict]]:
    return {fname: chart_leaves(fname) for fname in CHART_FILES}


# ---------------------------------------------------------------------------
# Đánh giá filter của engine bằng Python thuần (like/not like/or/and/=)
# ---------------------------------------------------------------------------


def _like(pattern: str, value: str) -> bool:
    regex = "^" + re.escape(pattern).replace("%", ".*") + "$"
    return re.match(regex, value, flags=re.IGNORECASE) is not None


def _cond_match(cond: list, acc: dict) -> bool:
    field, op, expected = cond[0], cond[1], cond[2]
    actual = acc.get(field)
    if actual is None:
        return False
    if op == "=":
        return str(actual) == str(expected)
    if op == "!=":
        return str(actual) != str(expected)
    if op == "like":
        return _like(str(expected), str(actual))
    if op == "not like":
        return not _like(str(expected), str(actual))
    if op == "in":
        return actual in expected
    raise AssertionError(f"toán tử không hỗ trợ trong test: {op}")


def _filter_match(parsed, acc: dict) -> bool:
    if isinstance(parsed, dict):
        key = next(iter(parsed))
        results = [_filter_match(c, acc) for c in parsed[key]]
        return all(results) if key == "and" else any(results)
    return _cond_match(parsed, acc)


def _iter_conds(parsed):
    if isinstance(parsed, dict):
        for conds in parsed.values():
            for c in conds:
                yield from _iter_conds(c)
    else:
        yield parsed


def account_rows(tpl: dict) -> list[dict]:
    return [r for r in tpl.get("rows", []) if r.get("data_source") == "Account Data"]


def row_matches(row: dict, leaves: list[dict]) -> list[dict]:
    parsed = ast.literal_eval(row["calculation_formula"])
    return [acc for acc in leaves if _filter_match(parsed, acc)]


# ---------------------------------------------------------------------------
# Schema + reference_code + công thức
# ---------------------------------------------------------------------------


def test_template_schema():
    for path, report_type in ((BS_FILE, "Balance Sheet"), (PL_FILE, "Profit and Loss Statement")):
        tpl = load_template(path)
        assert tpl["doctype"] == "Financial Report Template"
        assert tpl["name"] == tpl["template_name"]
        assert tpl["report_type"] == report_type
        assert tpl["module"] == "Vietnam Compliance"
        assert tpl["disabled"] == 0
        assert path.name == f"{path.parent.name}.json", path
        assert tpl["rows"], "template không có row nào"


def test_reference_codes_are_identifiers_and_formulas_reference_declared():
    for tpl in load_templates().values():
        rows = tpl["rows"]
        codes = [r.get("reference_code") for r in rows if r.get("reference_code")]
        assert len(codes) == len(set(codes)), "reference_code trùng"
        for row in account_rows(tpl):
            code = row.get("reference_code")
            assert code and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", code), row
        declared = set(codes)
        for row in rows:
            if row.get("data_source") == "Calculated Amount":
                formula = row.get("calculation_formula") or ""
                refs = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", formula))
                assert refs, f"công thức không tham chiếu dòng nào: {row.get('display_name')}"
                assert refs <= declared, f"công thức tham chiếu code lạ: {refs - declared}"


#: Công thức kỳ vọng cho mọi dòng Calculated Amount (oracle độc lập theo
#: Phụ lục IV; bắt cả đổi dấu và cắt/thừa số hạng — mutation từng chứng minh
#: sentinel-only bỏ sót hai lỗi này).
EXPECTED_CALC_FORMULAS = {
    "MS110": "MS111",
    "MS100": "MS110+MS120+MS130+MS140+MS160",
    "MS200": "MS220+MS230+MS240+MS250+MS260+MS270",
    "MS280": "MS100+MS200",
    "MS310": "MS311+MS313+MS314+MS315+MS316+MS317+MS318+MS320+MS321+MS323",
    "MS330": "MS338+MS339+MS340+MS342+MS343+MS344",
    "MS300": "MS310+MS330",
    "MS420": "MS420A+MS420B+MSTMP",
    "MS400": "MS411+MS412+MS413+MS414+MS415+MS416+MS417+MS418+MS419+MS420",
    "MS440": "MS300+MS400",
    "MSBALANCECHECK": "MS280-MS440",
    "MS10": "MS01+MS02",
    "MS20": "MS10+MS11",
    "MS30": "MS20+MS22+MS23+MS25+MS26",
    "MS40": "MS31+MS32",
    "MS50": "MS30+MS40",
    "MS60": "MS50+MS51+MS52",
}


def test_calculated_formulas_match_expected_oracle():
    seen: dict[str, str] = {}
    for tpl in load_templates().values():
        for row in tpl["rows"]:
            if row.get("data_source") == "Calculated Amount":
                normalized = re.sub(r"\s+", "", row["calculation_formula"] or "")
                seen[row["reference_code"]] = normalized
    assert seen == EXPECTED_CALC_FORMULAS


def test_sentinel_eval_formulas_are_not_constants():
    for tpl in load_templates().values():
        for row in tpl["rows"]:
            if row.get("data_source") != "Calculated Amount":
                continue
            formula = row["calculation_formula"]
            refs = sorted(set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", formula)))
            ctx1 = {code: (i + 1) * 7 for i, code in enumerate(refs)}
            ctx2 = {code: (i + 3) * 11 for i, code in enumerate(refs)}
            v1 = eval(formula, {"__builtins__": {}}, dict(ctx1))  # noqa: S307 - sentinel nội bộ
            v2 = eval(formula, {"__builtins__": {}}, dict(ctx2))  # noqa: S307
            assert v1 != v2, f"công thức như hằng số (không thể là mã số trần): {formula}"


BS_ASSET_CODES = {
    "MS111",
    "MS120",
    "MS130",
    "MS140",
    "MS160",
    "MS220",
    "MS230",
    "MS240",
    "MS250",
    "MS260",
    "MS270",
}
BS_LIAB_EQUITY_CODES = {
    "MS311",
    "MS313",
    "MS314",
    "MS315",
    "MS316",
    "MS317",
    "MS318",
    "MS320",
    "MS321",
    "MS323",
    "MS338",
    "MS339",
    "MS340",
    "MS342",
    "MS343",
    "MS344",
    "MS411",
    "MS412",
    "MS413",
    "MS414",
    "MS415",
    "MS416",
    "MS417",
    "MS418",
    "MS419",
    "MS420A",
    "MS420B",
    "MSTMP",
}


def test_balance_type_and_reverse_sign_convention():
    templates = load_templates()
    for row in account_rows(templates["BS"]):
        assert row["balance_type"] == "Closing Balance", row["reference_code"]
        code = row["reference_code"]
        if code in BS_ASSET_CODES:
            assert row["reverse_sign"] == 0, code
        else:
            assert code in BS_LIAB_EQUITY_CODES, f"code BS lạ: {code}"
            assert row["reverse_sign"] == 1, code
    for row in account_rows(templates["PL"]):
        assert row["balance_type"] == "Period Movement (Debits - Credits)", row["reference_code"]
        assert row["reverse_sign"] == 1, row["reference_code"]
    for tpl in templates.values():
        for row in tpl["rows"]:
            if row.get("data_source") == "Calculated Amount":
                assert row["reverse_sign"] == 0, row["reference_code"]
                assert row.get("balance_type") in ("", None), row["reference_code"]


def _ma_of(row: dict) -> str | None:
    m = re.search(r"\((\d+[a-z]?)\)\s*$", row.get("display_name") or "")
    return m.group(1) if m else None


def test_official_ma_fixture():
    templates = load_templates()
    bs_ma = {_ma_of(r) for r in templates["BS"]["rows"]}
    required_bs = {
        "100",
        "110",
        "111",
        "120",
        "130",
        "140",
        "160",
        "200",
        "220",
        "230",
        "240",
        "250",
        "260",
        "270",
        "280",
        "300",
        "310",
        "311",
        "313",
        "314",
        "315",
        "316",
        "317",
        "318",
        "320",
        "321",
        "323",
        "330",
        "338",
        "339",
        "340",
        "342",
        "343",
        "344",
        "400",
        "411",
        "412",
        "413",
        "414",
        "415",
        "416",
        "417",
        "418",
        "419",
        "420",
        "420a",
        "420b",
        "440",
    }
    assert required_bs <= bs_ma, f"thiếu mã B01: {sorted(required_bs - bs_ma)}"
    pl_ma = {_ma_of(r) for r in templates["PL"]["rows"]}
    required_pl = {
        "01",
        "02",
        "10",
        "11",
        "20",
        "22",
        "23",
        "25",
        "26",
        "30",
        "31",
        "32",
        "40",
        "50",
        "51",
        "52",
        "60",
    }
    assert required_pl <= pl_ma, f"thiếu mã B02: {sorted(required_pl - pl_ma)}"
    assert any(r.get("reference_code") == "MSBALANCECHECK" for r in templates["BS"]["rows"]), (
        "BS thiếu dòng kiểm tra cân đối MSBALANCECHECK"
    )


# ---------------------------------------------------------------------------
# Filter khớp TK thật + coverage + disjointness
# ---------------------------------------------------------------------------


ALLOWED_FILTER_FIELDS = {
    "account_number",
    "account_name",
    "root_type",
    "account_type",
    "account_category",
    "company",
    "is_group",
    "disabled",
}
ALLOWED_FILTER_OPS = {"=", "!=", "like", "not like", "in"}
ALLOWED_ROOT_TYPES = {"Asset", "Liability", "Equity", "Income", "Expense"}


def test_every_filter_condition_is_valid_and_matches_real_account(charts):
    union = [acc for leaves in charts.values() for acc in leaves]
    for tpl in load_templates().values():
        for row in account_rows(tpl):
            parsed = ast.literal_eval(row["calculation_formula"])
            for cond in _iter_conds(parsed):
                assert cond[0] in ALLOWED_FILTER_FIELDS, f"field lạ: {cond}"
                assert cond[1] in ALLOWED_FILTER_OPS, f"op lạ: {cond}"
                if cond[1] == "in":
                    assert isinstance(cond[2], list), f"op 'in' cần list: {cond}"
                if cond[0] == "root_type":
                    values = cond[2] if cond[1] == "in" else [cond[2]]
                    assert set(values) <= ALLOWED_ROOT_TYPES, f"root_type lạ: {cond}"
                    assert any(_cond_match(cond, acc) for acc in union), (
                        f"root_type không khớp TK thật nào: {cond}"
                    )
                if cond[0] in ("account_number", "account_name") and cond[1] in ("=", "like"):
                    assert any(_cond_match(cond, acc) for acc in union), (
                        f"điều kiện không khớp TK thật nào: {cond} (dòng {row.get('reference_code')})"
                    )


def test_coverage_and_single_match_per_template(charts):
    templates = load_templates()
    for fname, leaves in charts.items():
        # Mỗi lá khớp tối đa 1 dòng trong từng template (chống double-count).
        matched_by: dict[str, int] = {acc["account_number"]: 0 for acc in leaves}
        for tpl in templates.values():
            per_template: dict[str, int] = {acc["account_number"]: 0 for acc in leaves}
            for row in account_rows(tpl):
                for acc in row_matches(row, leaves):
                    per_template[acc["account_number"]] += 1
            for number, count in per_template.items():
                assert count <= 1, f"{fname} TK {number} khớp {count} dòng trong cùng template"
            for number, count in per_template.items():
                if count:
                    matched_by[number] += 1
        for acc in leaves:
            if matched_by[acc["account_number"]] == 0:
                assert any(acc["account_number"].startswith(p) for p in WHITELIST_PREFIXES), (
                    f"{fname} TK {acc['account_number']} ({acc['account_name']}) chưa được map/whitelist"
                )


def test_mstmp_provisional_filter_is_pinned(charts):
    """Dòng tạm tính 420b phải gom đúng Income+Expense, không hơn không kém.

    Mutation từng lọt lưới: đổi thành ["Income"] hoặc ["Asset"] vẫn xanh vì
    coverage chéo template che mất — pin exact điều kiện + tập khớp.
    """
    bs = load_templates()["BS"]
    rows = [r for r in account_rows(bs) if r.get("reference_code") == "MSTMP"]
    assert len(rows) == 1
    conds = list(_iter_conds(ast.literal_eval(rows[0]["calculation_formula"])))
    assert conds == [["root_type", "in", ["Income", "Expense"]]]
    leaves = charts["vn_tt99.json"]
    matched = {a["account_number"] for a in row_matches(rows[0], leaves)}
    expected = {a["account_number"] for a in leaves if a["root_type"] in ("Income", "Expense")}
    assert matched == expected


# ---------------------------------------------------------------------------
# Patch 2: stub frappe + erpnext, nạp module chart_of_accounts thật
# ---------------------------------------------------------------------------


def _stub_modules(*, sync_app_raises: bool = False, sync_app_missing: bool = False):
    saved = {
        k: v
        for k, v in sys.modules.items()
        if k == "frappe" or k.startswith("erpnext") or k.startswith("vietnam_compliance")
    }
    for k in saved:
        del sys.modules[k]
    calls: dict[str, list] = {"sync_app": [], "orig": [], "log_error": []}

    frappe = types.ModuleType("frappe")
    frappe.flags = types.SimpleNamespace(in_import=False)
    frappe.whitelist = lambda *a, **k: lambda fn: fn  # noqa: ARG005
    frappe.log_error = lambda *a, **k: calls["log_error"].append((a, k))
    frappe.get_traceback = lambda: "TB"
    sys.modules["frappe"] = frappe

    def mod(name: str) -> types.ModuleType:
        m = types.ModuleType(name)
        sys.modules[name] = m
        return m

    for name in (
        "erpnext",
        "erpnext.accounts",
        "erpnext.accounts.doctype",
        "erpnext.accounts.doctype.account",
        "erpnext.accounts.doctype.account.chart_of_accounts",
        "erpnext.accounts.doctype.financial_report_template",
        "erpnext.setup",
        "erpnext.setup.doctype",
        "erpnext.setup.doctype.company",
    ):
        mod(name)
    coa = mod("erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts")
    coa.get_chart = lambda chart, existing_company=None: {}  # noqa: ARG005
    frt = mod("erpnext.accounts.doctype.financial_report_template.financial_report_template")

    def orig(chart=None, existing=None):
        calls["orig"].append((chart, existing))

    frt.sync_financial_report_templates = orig
    if not sync_app_missing:

        def sync_app(app_name):
            calls["sync_app"].append(app_name)
            if sync_app_raises:
                raise RuntimeError("boom")

        frt._sync_templates_for = sync_app
    comp = mod("erpnext.setup.doctype.company.company")
    comp.sync_financial_report_templates = orig

    import vietnam_compliance.accounting.chart_of_accounts as cm

    def restore():
        for k in [
            k
            for k in sys.modules
            if k == "frappe" or k.startswith("erpnext") or k.startswith("vietnam_compliance")
        ]:
            del sys.modules[k]
        sys.modules.update(saved)

    return cm, frt, frappe, calls, restore


def test_patch2_vn_chart_syncs_only_vn_templates():
    cm, frt, _frappe, calls, restore = _stub_modules()
    try:
        frt.sync_financial_report_templates(VN_CHART, None)
        assert calls["sync_app"] == ["vietnam_compliance"]
        assert calls["orig"] == []
    finally:
        restore()


def test_patch2_standard_chart_delegates_to_original():
    cm, frt, _frappe, calls, restore = _stub_modules()
    try:
        frt.sync_financial_report_templates("Standard", None)
        assert calls["orig"] == [("Standard", None)]
        assert calls["sync_app"] == []
    finally:
        restore()


def test_patch2_sync_error_is_logged_swallowed_and_flag_reset():
    cm, frt, frappe, calls, restore = _stub_modules(sync_app_raises=True)
    try:
        frappe.flags.in_import = True
        frt.sync_financial_report_templates(VN_CHART, None)  # không được lan exception
        assert calls["log_error"], "lỗi sync phải được ghi log"
        assert frappe.flags.in_import is False
    finally:
        restore()


def test_patch2_fallback_when_private_api_missing():
    cm, frt, _frappe, calls, restore = _stub_modules(sync_app_missing=True)
    try:
        frt.sync_financial_report_templates(VN_CHART, None)
        assert calls["orig"] == [(None, None)]
    finally:
        restore()
