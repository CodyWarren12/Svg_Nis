# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestSvgPayrollEngine(TransactionCase):
    def test_compute_progressive_annual_tax(self):
        engine = self.env["svg.payroll.engine"]
        company = self.env.company
        company.svg_paye_personal_allowance_annual = 0.0
        self.env["svg.paye.bracket"].search([("company_id", "=", company.id)]).unlink()
        self.env["svg.paye.bracket"].create(
            {
                "company_id": company.id,
                "sequence": 10,
                "date_from": "2024-01-01",
                "income_from": 0.0,
                "income_to": 20000.0,
                "rate": 0.0,
            }
        )
        self.env["svg.paye.bracket"].create(
            {
                "company_id": company.id,
                "sequence": 20,
                "date_from": "2024-01-01",
                "income_to": False,
                "income_from": 20000.0,
                "rate": 10.0,
            }
        )
        tax = engine.compute_progressive_annual_tax(25000.0, company, "2024-06-01")
        self.assertAlmostEqual(tax, (25000.0 - 20000.0) * 0.10, places=2)
