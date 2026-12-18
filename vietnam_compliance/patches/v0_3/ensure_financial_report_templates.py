"""Patch migrate: tạo mẫu BCTC VN (B01-DN/B02-DN theo TT99) trên site đã cài app.

Site nâng cấp từ bản trước chưa có 2 Financial Report Template trong DB.
`sync_financial_report_templates()` của ERPNext quét thư mục
`financial_report_template/` của mọi app đã cài và chỉ insert khi mẫu chưa
tồn tại nên patch idempotent — chạy lại không tạo trùng. Cùng đường với
`after_install` cho site cài mới.
"""


def execute() -> None:
    from vietnam_compliance.vietnam_compliance.setup import (
        ensure_financial_report_templates,
    )

    ensure_financial_report_templates()
