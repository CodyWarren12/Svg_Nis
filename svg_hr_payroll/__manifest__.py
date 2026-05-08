# -*- coding: utf-8 -*-
{
    "name": "Saint Vincent & Grenadines — NIS & PAYE",
    "summary": "Configurable NIS and PAYE calculation for Odoo Enterprise Payroll (SVG).",
    "version": "17.0.1.0.0",
    "category": "Human Resources/Payroll",
    "author": "Custom",
    "license": "LGPL-3",
    "description": """
Saint Vincent and the Grenadines payroll deductions for Odoo Enterprise (hr_payroll).

Company-level NIS rate and weekly insurable ceiling; PAYE marginal bands with effective dates.
Salary rules SVG_NIS and SVG_PAYE attach to a sample structure — add your gross/basic rules
to that structure or copy these rules into your production structure.

Validate all parameters with NIS SVG and the Ministry of Finance PAYE tax table before go-live.
""",
    "depends": [
        "hr",
        "hr_payroll",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/svg_hr_payroll_security.xml",
        "data/hr_salary_rule_category.xml",
        "data/hr_payroll_structure_svg.xml",
        "data/hr_salary_rules_svg.xml",
        "data/svg_paye_bracket_data.xml",
        "views/res_company_views.xml",
        "views/svg_paye_bracket_views.xml",
    ],
    "installable": True,
    "application": False,
}
