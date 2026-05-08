# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SvgPayeBracket(models.Model):
    _name = "svg.paye.bracket"
    _description = "Saint Vincent & Grenadines PAYE tax bracket"
    _order = "company_id, sequence, income_from"

    name = fields.Char(string="Label", compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="cascade",
    )
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    date_from = fields.Date(required=True)
    date_to = fields.Date(
        help="Leave empty for an open-ended (current) table.",
    )
    income_from = fields.Monetary(
        string="Annual taxable income from (XCD)",
        currency_field="currency_id",
        required=True,
    )
    income_to = fields.Monetary(
        string="Annual taxable income to (XCD)",
        currency_field="currency_id",
        help="Leave empty for the top (no upper limit) band.",
    )
    rate = fields.Float(
        string="Rate (%)",
        digits=(16, 4),
        required=True,
    )
    currency_id = fields.Many2one(
        related="company_id.currency_id",
        store=True,
    )

    @api.depends("income_from", "income_to", "rate")
    def _compute_name(self):
        for rec in self:
            upper = rec.income_to
            to_txt = f"{upper:,.2f}" if upper is not False else "inf"
            lo = rec.income_from or 0.0
            rec.name = f"[{lo:,.2f} – {to_txt}] @ {(rec.rate or 0.0):.4f}%"

    @api.constrains("income_from", "income_to")
    def _check_band(self):
        for rec in self:
            if rec.income_to is not False and rec.income_to <= rec.income_from:
                raise ValidationError("PAYE band upper limit must be greater than lower limit.")
