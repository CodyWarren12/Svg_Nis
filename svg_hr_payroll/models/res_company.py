# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    svg_nis_employee_rate = fields.Float(
        string="NIS employee rate (%)",
        digits=(16, 4),
        default=6.5,
        help="Employee National Insurance contribution as a percentage of insurable "
        "earnings (verify current rate with National Insurance Services SVG).",
    )
    svg_nis_weekly_ceiling = fields.Monetary(
        string="NIS insurable ceiling (per week)",
        currency_field="currency_id",
        default=1200.0,
        help="Maximum weekly insurable earnings subject to NIS. Converted to each payslip "
        "period using calendar days / 7 (verify current ceiling with NIS SVG).",
    )
    svg_nis_base_rule_codes = fields.Char(
        string="Payslip codes for NIS insurable base",
        default="BASIC,GROSS",
        help="Comma-separated hr.salary.rule codes. The sum of matching payslip lines "
        "(when positive) is the insurable base. If nothing matches, contract wage is prorated.",
    )
    svg_paye_personal_allowance_annual = fields.Monetary(
        string="PAYE extra annual allowance",
        currency_field="currency_id",
        default=0.0,
        help="Additional amount deducted from annualised taxable income before applying "
        "brackets. Leave 0 if the PAYE table already includes a personal allowance in the bands.",
    )
    svg_paye_taxable_rule_codes = fields.Char(
        string="Payslip codes for PAYE taxable base",
        default="BASIC,GROSS",
        help="Comma-separated salary rule codes summed to form gross for PAYE. "
        "If 'SVG_NIS' is in the list, NIS line totals are included—normally omit it.",
    )
    svg_paye_subtract_nis_from_taxable = fields.Boolean(
        string="Subtract NIS from PAYE taxable base",
        default=True,
        help="If enabled, employee NIS withheld in the same payslip is subtracted from "
        "the PAYE taxable base before tax (common statutory treatment; confirm with your advisor).",
    )
    svg_paye_pay_periods_per_year = fields.Integer(
        string="PAYE pay periods per year",
        default=12,
        help="Used to turn annual tax into withholding per payslip (e.g. 12 for monthly).",
    )
    svg_paye_bracket_ids = fields.One2many(
        "svg.paye.bracket",
        "company_id",
        string="PAYE bands",
    )
    svg_payroll_note = fields.Text(
        string="SVG payroll notes",
        default="Verify all rates, ceilings, and PAYE bands against NIS SVG "
        "(https://www.nissvg.org) and the Ministry of Finance PAYE table "
        "(https://finance.gov.vc/finance/index.php/paye-tax-table). "
        "Effective dates on PAYE bracket lines must be maintained when the government updates tables.",
    )
