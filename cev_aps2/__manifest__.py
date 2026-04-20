# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html)

{
    "name": "CEV APS",
    "version": "1.0.0",
    "author": "LiemNC",
    "website": "https://github.com/",
    "license": "LGPL-3",
    "category": "Generic Modules",
    "depends": [
        "cev_mrp2",
        "resource",
        "field_lock_icon",
        "planning"
    ],
    "data": [
        "data/data.xml",
        "security/ir.model.access.csv",
        "views/mrp_views.xml",
        "views/planned_operation.xml",
        "views/mrp_report.xml",
        "views/resource_view.xml",
        "wizards/no_solution_view.xml"

    ],
    "assets": {
        "web.assets_backend": [
            'cev_aps2/static/src/xml/*.xml',
        ],
        "web.assets_backend_lazy": [
            'cev_aps2/static/src/**',
        ],
    },
    "installable": True,
}
