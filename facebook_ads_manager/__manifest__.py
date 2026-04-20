{
    # Thông tin cơ bản của module
    "name": "Facebook Ads Manager",
    "summary": "Quản lý nội dung quảng cáo và kết nối Facebook Ads (Odoo 18).",
    "description": """
Module quản lý nội dung quảng cáo Facebook:
- Cấu hình App Facebook Marketing API.
- Quản lý nội dung bài viết quảng cáo.
- Chuẩn bị cho việc đẩy quảng cáo sang Facebook Ads Manager.
    """,
    "author": "Your Company",
    "website": "https://www.example.com",
    "category": "Marketing",
    "version": "18.0.1.0.0",

    # Phụ thuộc kỹ thuật
    "depends": [
        "base",
        "web",
        "mail",
    ],

    "data": [
        "security/ir.model.access.csv",
        "views/fb_config_views.xml",
        "views/fb_post_views.xml",
        "views/fb_campaign_rel_views.xml",
        "views/menu_views.xml",
    ],

    "application": True,
    "installable": True,
    "license": "LGPL-3",
}
