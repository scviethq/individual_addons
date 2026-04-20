{
    "name": "Variant Description Flow",
    "version": "1.0",
    "summary": "Show product variant description on sale order lines and invoices",
    "depends": [
        "product",
        "sale",
        "account",
    ],
    "data": [
        "views/product_views.xml",
        "views/sale_order_views.xml",
        "views/invoice_views.xml",
        "reports/invoice_report.xml",
    ],
    "installable": True,
    "application": False,
}