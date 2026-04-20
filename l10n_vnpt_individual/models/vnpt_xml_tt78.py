# -*- coding: utf-8 -*-
"""Sinh XML hóa đơn TT78 cho VNPT — logic thuần, dễ test."""
import html
import logging

from odoo.tools import float_round

_logger = logging.getLogger(__name__)


def escape_xml(text):
    if not text:
        return ''
    text = ' '.join(str(text).split())
    return html.escape(text)


def number_to_words_vn(number):
    if not number:
        return 'Không đồng'
    ones = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    tens = ['', 'mười', 'hai mươi', 'ba mươi', 'bốn mươi', 'năm mươi',
            'sáu mươi', 'bảy mươi', 'tám mươi', 'chín mươi']

    def convert_hundreds(n):
        if n == 0:
            return ''
        if n < 10:
            return ones[n]
        if n < 100:
            ten = n // 10
            one = n % 10
            if one == 0:
                return tens[ten]
            if one == 5 and ten > 0:
                return tens[ten] + ' lăm'
            if one == 1 and ten > 1:
                return tens[ten] + ' mốt'
            return tens[ten] + ' ' + ones[one]
        hundred = n // 100
        remainder = n % 100
        if remainder == 0:
            return ones[hundred] + ' trăm'
        if remainder < 10:
            return ones[hundred] + ' trăm lẻ ' + ones[remainder]
        return ones[hundred] + ' trăm ' + convert_hundreds(remainder)

    def convert_chunk(n, unit):
        if n == 0:
            return ''
        return convert_hundreds(n) + ' ' + unit

    number = int(round(number))
    if number == 0:
        return 'Không đồng'

    result = ''
    if number >= 1000000000:
        result += convert_chunk(number // 1000000000, 'tỷ')
        number %= 1000000000
    if number >= 1000000:
        result += ' ' + convert_chunk(number // 1000000, 'triệu')
        number %= 1000000
    if number >= 1000:
        result += ' ' + convert_chunk(number // 1000, 'nghìn')
        number %= 1000
    if number > 0:
        result += ' ' + convert_hundreds(number)
    result = result.strip()
    if result:
        result = result[0].upper() + result[1:]
    return result + ' đồng'


def build_tt78_invoice_xml(
    fkey,
    seller,
    partner,
    lines,
    order_discount_total,
    currency_rounding=1.0,
    currency_code='VND',
    expected_totals=None,
):
    """
    :param fkey: str
    :param seller: dict name, vat, street, phone, email, bank_name, bank_account
    :param partner: dict company_name, person_name, vat, street, ref, phone, email, company_registry
    :param lines: list of dicts product_code, product_name, uom_name, qty, price_unit,
                  is_free, line_discount_pct, tax_rate
    :param order_discount_total: float (phân bổ chiết khấu đơn hàng — module này mặc định 0)
    """
    esc = escape_xml

    order_discount_int = int(float_round(order_discount_total, precision_rounding=currency_rounding))

    def _line_th_tien(ln):
        return int(float_round(ln['qty'] * ln['price_unit'], precision_rounding=currency_rounding))

    base_total = sum(
        _line_th_tien(ln)
        for ln in lines
        if not ln.get('is_free') and ln['price_unit'] > 0
    )
    line_discount_amounts = [0] * len(lines)
    if order_discount_int > 0 and base_total > 0:
        eligible = [
            (i, _line_th_tien(lines[i]))
            for i in range(len(lines))
            if not lines[i].get('is_free') and lines[i]['price_unit'] > 0
        ]
        running = 0
        for j, (i, lb) in enumerate(eligible):
            if j == len(eligible) - 1:
                line_discount_amounts[i] = order_discount_int - running
            else:
                amt = int(float_round(lb * order_discount_total / base_total, precision_rounding=currency_rounding))
                line_discount_amounts[i] = amt
                running += amt

    effective_order_discount_rate = (
        round(order_discount_int / base_total * 100, 2)
        if order_discount_int > 0 and base_total > 0 else 0.0
    )

    products_xml_list = []
    total_untaxed = 0
    total_tax = 0
    main_tax_rate = 0

    for idx, ln in enumerate(lines):
        tax_rate = ln.get('tax_rate', 0)
        if not main_tax_rate:
            main_tax_rate = tax_rate

        sluong_val = ln['qty']
        dgia_val = ln['price_unit']
        th_tien = int(float_round(sluong_val * dgia_val, precision_rounding=currency_rounding))

        loyalty_discount = line_discount_amounts[idx]
        line_own_discount = int(float_round(
            th_tien * (ln.get('line_discount_pct') or 0.0) / 100,
            precision_rounding=currency_rounding,
        ))
        line_discount_amount = loyalty_discount + line_own_discount
        line_own_pct = ln.get('line_discount_pct') or 0.0
        line_discount_pct = round(line_own_pct + effective_order_discount_rate, 2) if th_tien > 0 else 0

        taxable_base = th_tien - line_discount_amount
        line_tax = int(float_round(
            taxable_base * tax_rate / 100,
            precision_rounding=currency_rounding,
        )) if tax_rate > 0 else 0
        line_total = taxable_base + line_tax

        total_untaxed += taxable_base
        total_tax += line_tax

        products_xml_list.append(
            f'<HHDVu>'
            f'<TChat>1</TChat>'
            f'<STT>{idx + 1}</STT>'
            f'<MHHDVu>{esc(ln.get("product_code", ""))}</MHHDVu>'
            f'<THHDVu>{esc(ln.get("product_name", ""))}</THHDVu>'
            f'<DVTinh>{esc(ln.get("uom_name", "Cái"))}</DVTinh>'
            f'<SLuong>{sluong_val}</SLuong>'
            f'<DGia>{f"{round(dgia_val, 3):.3f}".rstrip("0").rstrip(".")}</DGia>'
            f'<TLCKhau>{line_discount_pct}</TLCKhau>'
            f'<STCKhau>{line_discount_amount}</STCKhau>'
            f'<ThTien>{th_tien}</ThTien>'
            f'<TSuat>{int(tax_rate)}</TSuat>'
            f'<TThue>{line_tax}</TThue>'
            f'<TSThue>{line_total}</TSThue>'
            f'</HHDVu>'
        )

    total_amount = total_untaxed + total_tax

    if expected_totals:
        exp_tax = expected_totals.get('tax')
        exp_total = expected_totals.get('total')
        if exp_tax is not None and abs(total_tax - float(exp_tax)) > 0.5:
            _logger.warning('VNPT tax mismatch: got %s vs expected %s', total_tax, exp_tax)
        if exp_total is not None and abs(total_amount - float(exp_total)) > 0.5:
            _logger.warning('VNPT total mismatch: got %s vs expected %s', total_amount, exp_total)

    thtt_ltsuat_xml = (
        f'<THTTLTSuat>'
        f'<LTSuat>'
        f'<TSuat>{int(main_tax_rate)}</TSuat>'
        f'<ThTien>{total_untaxed}</ThTien>'
        f'<TThue>{total_tax}</TThue>'
        f'</LTSuat>'
        f'</THTTLTSuat>'
    )

    buyer_company = partner.get('company_name', '')
    buyer_person = partner.get('person_name', '')

    return (
        f'<DSHDon>'
        f'<HDon>'
        f'<key>{esc(fkey)}</key>'
        f'<DLHDon>'
        f'<TTChung>'
        f'<DVTTe>{currency_code}</DVTTe>'
        f'<TGia>1</TGia>'
        f'<HTTToan>TM/CK</HTTToan>'
        f'</TTChung>'
        f'<NDHDon>'
        f'<NBan>'
        f'<Ten>{esc(seller.get("name", ""))}</Ten>'
        f'<MST>{esc(seller.get("vat", ""))}</MST>'
        f'<DChi>{esc(seller.get("street", ""))}</DChi>'
        f'<SDThoai>{esc(seller.get("phone", ""))}</SDThoai>'
        f'<DCTDTu>{esc(seller.get("email", ""))}</DCTDTu>'
        + (f'<STKNHang>{esc(seller["bank_account"])}</STKNHang>' if seller.get('bank_account') else '')
        + (f'<TNHang>{esc(seller["bank_name"])}</TNHang>' if seller.get('bank_name') else '')
        + f'</NBan>'
        f'<NMua>'
        f'<Ten>{esc(buyer_company or buyer_person)}</Ten>'
        f'<MST>{esc(partner.get("vat", ""))}</MST>'
        f'<HVTNMHang>{esc(buyer_person)}</HVTNMHang>'
        f'<DChi>{esc(partner.get("street", ""))}</DChi>'
        f'<MKHang>{esc(partner.get("ref", "KL"))}</MKHang>'
        f'<SDThoai>{esc(partner.get("phone", ""))}</SDThoai>'
        f'<DCTDTu>{esc(partner.get("email", ""))}</DCTDTu>'
        f'<MDVQHNSach>{esc(partner.get("company_registry", ""))}</MDVQHNSach>'
        f'</NMua>'
        f'<DSHHDVu>{"".join(products_xml_list)}</DSHHDVu>'
        f'<TToan>'
        f'{thtt_ltsuat_xml}'
        f'<TgTCThue>{total_untaxed}</TgTCThue>'
        f'<TgTThue>{total_tax}</TgTThue>'
        f'<TgTTTBSo>{total_amount}</TgTTTBSo>'
        f'<TgTTTBChu>{esc(number_to_words_vn(total_amount))}</TgTTTBChu>'
        f'</TToan>'
        f'</NDHDon>'
        f'</DLHDon>'
        f'</HDon>'
        f'</DSHDon>'
    )
