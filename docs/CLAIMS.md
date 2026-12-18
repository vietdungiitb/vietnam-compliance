# CLAIMS.md — đăng ký quyền sửa file

> Repo `vietdungiitb/vietnam-compliance` chưa có sổ claim; file này được tạo theo
> `MANDATORY-WORKFLOW.md` (Tầng 1) để khoá phạm vi phiên sửa lỗi tuân thủ 26/11/2026.
> Chỉ append ở cuối. File `in-progress` của agent khác → DỪNG.

## Định dạng

`- [trạng thái] WBS/task | owner | ngày | danh sách file`

---

- [in-progress] COMPLIANCE-VN-20261126 | fix/compliance-vn-20261126 | 2026-11-26 | vietnam_compliance/vietnam_compliance/setup.py, vietnam_compliance/payroll/pit_calculator.py, vietnam_compliance/payroll/insurance_calculator.py, vietnam_compliance/payroll/utils.py, vietnam_compliance/e_invoicing/base_provider.py, vietnam_compliance/e_invoicing/utils.py, vietnam_compliance/e_invoicing/*_provider.py, vietnam_compliance/vietnam_compliance/print_format_defaults.py, vietnam_compliance/vietnam_compliance/print_format/vn_hoa_don_ban_hang/vn_hoa_don_ban_hang.json, vietnam_compliance/vietnam_compliance/report/**/*.py, tests/**, docs/**
- [done] COMPLIANCE-VN-20261126 | fix/compliance-vn-20261126 | 2026-11-26 | re-audit AGREE; pytest 25267 passed; ruff clean; transaction R-OPS/KTT/migrate chuyen tiep
- [in-progress] ENV-STAGING | fix/compliance-vn-20261126 | 2026-11-26 | khoa-moi-truong-dung-chung: bench migrate + smoke test tren VPS staging erp.edusuccess.vn (book ~30p)
- [done] ENV-STAGING | fix/compliance-vn-20261126 | 2026-11-26 | deploy 10/10 PASS, rebuild no-cache, migrate PASS, 4 report OK, site health 0 loi; claim dong
- [in-progress] ENV-STAGING | fix/compliance-vn-20261126 | 2026-11-26 | wave 2: patch v0_3 + BCTC TT99 + PIT luy ke, rebuild/migrate/verify
- [done] ENV-STAGING | fix/compliance-vn-20261126 | 2026-11-26 | wave 2 done: 20 custom field, dedupe PIT, BS/PL OK, render KCT OK, health 0; claim dong
- [in-progress] BCTC-TT99-20261218 | feat/bctc-tt99-20261218 | 2026-12-18 | vietnam_compliance/vietnam_compliance/financial_report_template/**, vietnam_compliance/accounting/chart_of_accounts/__init__.py, vietnam_compliance/vietnam_compliance/setup.py, vietnam_compliance/patches.txt, vietnam_compliance/patches/v0_3/ensure_financial_report_templates.py, tests/test_financial_report_templates.py, docs/PLAN_BCTC_TT99_20261218.md, docs/CLAIMS.md | Them mau Financial Report Template B01-DN/B02-DN theo TT99 (loc account_number), sua Patch 2 de sync template VN, patch migrate + after_install sync. Plan: docs/PLAN_BCTC_TT99_20261218.md
- [done] BCTC-TT99-20261218 | feat/bctc-tt99-20261218 | 2026-12-18 | B3 x2 (beam#max, subq-go#max) DISAGREE vong 1+2 -> sua het blocker (ma TT99 chinh thuc, reference_code MS<ma>, tach TK229, BDS?T theo ten, MS111 gom 112); B8 x2 (muse-free#max, deepseek-free#max) vong 3 PASS sau khi siet test so hoc/dau/balance_type/pin MSTMP (mutation tu kiem do khi sua sai). Test dich 13 passed, toan repo xanh, ruff sach. Plan: docs/PLAN_BCTC_TT99_20261218.md
