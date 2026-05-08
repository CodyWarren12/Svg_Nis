# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.tools.float_utils import float_compare, float_round


class SvgPayrollEngine(models.AbstractModel):
    """Computation helpers for SVG NIS and PAYE (used from salary rule Python code)."""

    _name = "svg.payroll.engine"
    _description = "SVG Payroll Engine"

    @api.model
    def _parse_code_list(self, codes_csv):
        if not codes_csv:
            return []
        return [c.strip().upper() for c in codes_csv.split(",") if c.strip()]

    @api.model
    def _sum_payslip_lines(self, payslip, codes):
        """Sum signed `total` on lines whose salary rule code is in `codes`."""
        if not codes or not payslip:
            return 0.0
        lines = payslip.line_ids.filtered(lambda l: l.code and l.code.upper() in codes)
        return float_round(sum(lines.mapped("total")), 2)

    @api.model
    def _contract_period_wage(self, payslip):
        """Prorate monthly contract wage to the payslip date range when no line totals exist."""
        contract = payslip.contract_id
        if not contract or not contract.wage:
            return 0.0
        day_count = (payslip.date_to - payslip.date_from).days + 1
        if day_count <= 0:
            return 0.0
        # Odoo contract.wage is commonly the monthly gross for monthly payroll.
        if (contract.schedule_pay or "monthly") == "monthly":
            month_days = 30.4167
            factor = day_count / month_days
        else:
            # Weekly/other: spread weekly wage if you use schedule_pay weekly.
            factor = day_count / 7.0
        return float_round(contract.wage * factor, 2)

    @api.model
    def get_insurable_earnings(self, payslip):
        """Insurable cash for NIS: optional work-entry input, then configured rule codes, else wage."""
        if not payslip:
            return 0.0
        company = payslip.company_id
        # Explicit work entry / other input (if hr_payroll input type created with this code)
        input_lines = getattr(payslip, "input_line_ids", None)
        if input_lines:
            for line in input_lines:
                if line.code and line.code.upper() == "SVG_INSURABLE" and line.amount:
                    return float_round(line.amount, 2)

        codes = self._parse_code_list(company.svg_nis_base_rule_codes)
        total = self._sum_payslip_lines(payslip, codes)
        if float_compare(total, 0.0, 2) > 0:
            return total
        return self._contract_period_wage(payslip)

    @api.model
    def get_paye_gross_from_payslip(self, payslip):
        """Gross components for PAYE before optional NIS subtraction."""
        company = payslip.company_id
        codes = self._parse_code_list(company.svg_paye_taxable_rule_codes)
        total = self._sum_payslip_lines(payslip, codes)
        if float_compare(total, 0.0, 2) > 0:
            return max(total, 0.0)
        return max(self._contract_period_wage(payslip), 0.0)

    @api.model
    def _period_factor_to_annual(self, payslip, periods_per_year):
        """Scale period amounts to an annual equivalent using pay frequency."""
        if not payslip:
            return 0.0
        periods_per_year = periods_per_year or 12
        return float(periods_per_year)

    @api.model
    def _nis_period_ceiling(self, company, payslip):
        """Convert weekly ceiling to this payslip window length (calendar days / 7)."""
        weekly = company.svg_nis_weekly_ceiling or 0.0
        if weekly <= 0.0:
            return 0.0
        day_count = (payslip.date_to - payslip.date_from).days + 1
        week_fraction = day_count / 7.0
        return float_round(weekly * week_fraction, 2)

    @api.model
    def compute_nis_amount(self, insurable_period_amount, company, payslip):
        """NIS = rate% of min(insurable, period ceiling). Returns a positive currency amount."""
        rate = company.svg_nis_employee_rate or 0.0
        ceiling = self._nis_period_ceiling(company, payslip)
        base = max(insurable_period_amount, 0.0)
        if ceiling > 0.0:
            base = min(base, ceiling)
        return float_round(base * rate / 100.0, 2)

    @api.model
    def compute_progressive_annual_tax(self, taxable_annual_income, company, ref_date):
        """
        Apply SVG marginal bands on **annual** taxable income (after any standalone allowance field).
        Brackets must be ordered by income_from; segments are [income_from, income_to].
        """
        income = max(taxable_annual_income, 0.0)
        income -= company.svg_paye_personal_allowance_annual or 0.0
        income = max(income, 0.0)
        if not ref_date:
            ref_date = fields.Date.today()
        Br = self.env["svg.paye.bracket"]
        bands = Br.search(
            [
                ("company_id", "=", company.id),
                ("date_from", "<=", ref_date),
                "|",
                ("date_to", "=", False),
                ("date_to", ">=", ref_date),
            ],
            order="income_from, sequence, id",
        )
        tax = 0.0
        for band in bands:
            lo = band.income_from or 0.0
            hi = band.income_to
            upper = income if hi is False else min(income, hi)
            if upper <= lo:
                continue
            tax += (upper - lo) * (band.rate or 0.0) / 100.0
        return float_round(tax, 2)

    @api.model
    def nis_employee_amount(self, payslip):
        """Total employee NIS for the payslip (for use in salary rule Python code)."""
        payslip.ensure_one()
        company = payslip.company_id.sudo()
        base = self.get_insurable_earnings(payslip)
        return self.compute_nis_amount(base, company, payslip)

    @api.model
    def paye_employee_amount(self, payslip):
        """
        PAYE withholding for this payslip using annualisation:
        (annualised taxable) -> progressive tax -> divided by periods_per_year.
        """
        payslip.ensure_one()
        company = payslip.company_id.sudo()
        gross = self.get_paye_gross_from_payslip(payslip)
        taxable_period = gross
        if company.svg_paye_subtract_nis_from_taxable:
            nis_line = self._sum_payslip_lines(payslip, ["SVG_NIS"])
            # If NIS line is absent or zero (rule order), use engine fall-back.
            if float_compare(nis_line, 0.0, 2) == 0 and float_compare(gross, 0.0, 2) > 0:
                nis_amt = self.nis_employee_amount(payslip)
            else:
                nis_amt = abs(nis_line)
            taxable_period = max(gross - nis_amt, 0.0)
        ppy = max(company.svg_paye_pay_periods_per_year or 12, 1)
        annual_estimate = taxable_period * self._period_factor_to_annual(payslip, ppy)
        ref = payslip.date_to or payslip.date_from
        annual_tax = self.compute_progressive_annual_tax(annual_estimate, company, ref)
        return float_round(annual_tax / ppy, 2)
