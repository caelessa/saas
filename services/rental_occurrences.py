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

def calculate(original, before, *, mode, direction, fixed=None, percent=None, start=None, end=None):
    original, before = money(original), money(before)
    if original <= 0 or before <= 0 or direction not in ('discount', 'increase'):
        raise ValueError('Base ou tipo de ajuste inválido.')
    minutes = None
    if mode == 'time':
        if direction != 'discount' or not isinstance(start, datetime) or not isinstance(end, datetime):
            raise ValueError('Informe o intervalo de indisponibilidade.')
        delta = end - start
        minutes = delta.days * 1440 + delta.seconds // 60
        if delta.microseconds or delta.seconds % 60 or not 0 < minutes <= 10080:
            raise ValueError('Intervalo inválido; máximo de uma semana.')
        amount = money(original * Decimal(minutes) / 10080)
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
    return dict(original=str(original), before=str(before), amount=str(change), after=str(result), minutes=minutes)
