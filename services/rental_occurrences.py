"""Calculations for approved rental adjustments. No payments or external actions."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
import re
import unicodedata

CATEGORIES = {
    'paralisacao': 'Paralisação para manutenção',
    'inicio': 'Início de locação durante a semana',
    'devolucao': 'Devolução antecipada',
    'substituicao': 'Substituição temporária',
    'sinistro': 'Sinistro / indisponibilidade',
    'negociado': 'Desconto negociado',
    'correcao': 'Correção de aluguel',
    'outro': 'Outra ocorrência contratual',
}

def money(value):
    amount = Decimal(str(value).replace(',', '.'))
    if not amount.is_finite() or abs(amount) > Decimal('9999999999.99'):
        raise ValueError('Valor inválido.')
    return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def reference_key(value):
    key = re.sub(r'[^A-Z0-9]', '', unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().upper())
    if not key:
        raise ValueError('Informe uma referência identificável.')
    return 'DOC:' + key

def calculate(original, before, *, mode, direction, fixed=None, percent=None, start=None, end=None, hours=None, duration_minutes=None, charged=None):
    original, before = money(original), money(before)
    if original <= 0 or before <= 0 or direction not in ('discount', 'increase'):
        raise ValueError('Base ou tipo de ajuste inválido.')
    minutes = None
    equivalent_minutes = None
    charged_rent = None
    if mode == 'time':
        if direction != 'discount' or not isinstance(start, datetime) or not isinstance(end, datetime):
            raise ValueError('Informe o intervalo de indisponibilidade.')
        delta = end - start
        minutes = delta.days * 1440 + delta.seconds // 60
        if delta.microseconds or delta.seconds % 60 or not 0 < minutes <= 10080:
            raise ValueError('Intervalo inválido; máximo de uma semana.')
        amount = money(original * Decimal(minutes) / 10080)
    elif mode == 'duration':
        if direction != 'discount':
            raise ValueError('Duração admite somente abatimento.')
        h = Decimal(str(hours or '0'))
        m = Decimal(str(duration_minutes or '0'))
        if not h.is_finite() or not m.is_finite() or h != h.to_integral_value() or m != m.to_integral_value() or h < 0 or not 0 <= m < 60 or h > 168:
            raise ValueError('Informe horas inteiras e minutos de 0 a 59.')
        minutes = int(h * 60 + m)
        if not 0 < minutes <= 10080:
            raise ValueError('Duração inválida; máximo de uma semana.')
        amount = money(original * Decimal(minutes) / 10080)
    elif mode == 'charged':
        if direction != 'discount':
            raise ValueError('Aluguel informado admite somente abatimento.')
        charged_rent = money(charged)
        if not 0 < charged_rent < before:
            raise ValueError('Informe o aluguel bruto ajustado, positivo e inferior ao aluguel anterior ao ajuste.')
        amount = before - charged_rent
        equivalent_minutes = int((amount * Decimal(10080) / original).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    elif mode == 'percent':
        pct = Decimal(str(percent).replace(',', '.'))
        if not pct.is_finite() or not 0 < pct <= 100:
            raise ValueError('Percentual inválido.')
        amount = money(original * pct / 100)
    elif mode == 'fixed':
        amount = money(fixed)
    else:
        raise ValueError('Método inválido.')
    if amount <= 0:
        raise ValueError('Ajuste deve ser positivo.')
    change = -amount if direction == 'discount' else amount
    result = money(before + change)
    if result <= 0:
        raise ValueError('O aluguel ajustado deve ser positivo; isenção integral exige tratamento específico.')
    return dict(original=str(original), before=str(before), amount=str(change), after=str(result), minutes=minutes, equivalent_minutes=equivalent_minutes, charged_rent=str(charged_rent) if charged_rent is not None else None)

def estimate_from_paid_share(weekly_rent, owner_pct, paid_share):
    """Estimate downtime from final vehicle-level rental share; no ledger changes."""
    rent = money(weekly_rent)
    paid = money(paid_share)
    pct = Decimal(str(owner_pct))
    if rent <= 0 or not pct.is_finite() or not 0 < pct <= 100:
        raise ValueError('Aluguel semanal ou percentual histórico inválido.')
    raw_share = rent * pct / 100
    expected = money(raw_share)
    if expected <= 0 or paid <= 0 or paid > expected:
        raise ValueError('O repasse de aluguel informado deve ser positivo e não superar o previsto.')
    difference = expected - paid
    # Compute from the exact contractual rate, not the rounded display rate.
    minutes = int((difference * Decimal(10080) / raw_share).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    return dict(weekly=str(rent), pct=str(pct), expected=str(expected), paid=str(paid),
                difference=str(difference), hourly=str(money(raw_share/168)),
                minutes=minutes, hours=minutes//60, remaining_minutes=minutes%60)
