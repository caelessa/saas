"""Conservative field extraction for Brazilian traffic notices (preview only)."""
import re
import unicodedata
from datetime import datetime
from decimal import Decimal

# PDF text layers frequently concatenate the end of a value with the next label.
_LABELS = {
    'agency_code': ('CODIGO DO ORGAO AUTUADOR',),
    'agency': ('ORGAO AUTUADOR',),
    'competent_code': ('CODIGO DO ORGAO COMPETENTE',),
    'competent': ('ORGAO COMPETENTE',),
    'auto': ('IDENTIFICACAO DO AUTO DE INFRACAO (NUMERO DO AIT)', 'NUMERO DO AUTO DE INFRACAO', 'NUMERO DO AIT', 'AUTO DE INFRACAO'),
    'notice_date': ('DATA DA NOTIFICACAO DA AUTUACAO', 'DATA DA NOTIFICACAO DA PENALIDADE'),
    'defense': ('DATA LIMITE PARA INTERPOSICAO DE DEFESA PREVIA', 'DATA LIMITE PARA RECURSO'),
    'identification_due': ('DATA LIMITE PARA IDENTIFICACAO DO CONDUTOR INFRATOR', 'DATA LIMITE PARA IDENTIFICACAO DO CONDUTOR', 'PRAZO PARA INDICACAO DO CONDUTOR'),
    'payment_due': ('DATA LIMITE PARA PAGAMENTO DA MULTA', 'DATA LIMITE PARA PAGAMENTO', 'DATA DE VENCIMENTO', 'VENCIMENTO DA MULTA'),
    'plate': ('PLACA',), 'species': ('ESPECIE',), 'country': ('PAIS',),
    'model': ('MARCA/MODELO/VERSAO',), 'name': ('NOME DO PROPRIETARIO', 'NOME'),
    'cnh': ('CNH',), 'cpf': ('CPF/CNPJ', 'CPF'), 'uf': ('UF/PAIS', 'UF'),
    'location': ('LOCAL DA INFRACAO',), 'date': ('DATA DA INFRACAO', 'DATA'),
    'time': ('HORA DA INFRACAO', 'HORA'), 'municipality_code': ('CODIGO DO MUNICIPIO',),
    'municipality': ('NOME DO MUNICIPIO',), 'infraction_code': ('CODIGO DA INFRACAO',),
    'split': ('DESDOBRAMENTO',), 'amount': ('VALOR ORIGINAL DA MULTA', 'VALOR DA MULTA'),
    'description': ('DESCRICAO DA INFRACAO',), 'measurement': ('MEDICAO REALIZADA',),
    'considered': ('VALOR CONSIDERADO',), 'limit': ('LIMITE REGULAMENTADO',),
    'renainf': ('NUMERO RENAINF MULTA ORIGINAL', 'NUMERO RENAINF'),
    'footer': ('OBSERVACOES', 'GERADO EM'),
}
# Labels can follow numbers or uppercase values without whitespace. Prefer the longest
# complete label, then validate the whole extracted value rather than guessing substrings.
_VARIANTS = sorted(((alias, key) for key, aliases in _LABELS.items() for alias in aliases), key=lambda a: -len(a[0]))
# Generic DATA/HORA/NOME etc must not cut ordinary words (e.g. HORARIO, NOME within SOBRENOME).
_GENERIC = {'DATA', 'HORA', 'NOME', 'UF', 'CPF', 'CNH', 'PAIS', 'PLACA', 'ESPECIE'}
_PATTERNS = []
for index, (alias, key) in enumerate(_VARIANTS):
    pattern = r'\s+'.join(re.escape(part) for part in alias.split())
    if alias in _GENERIC:
        pattern += r'(?![A-Z])'
        if alias in {'DATA','HORA','NOME','PLACA'}:
            pattern = r'(?<![A-Z])' + pattern
    _PATTERNS.append(f'(?P<L{index}>{pattern})')
_TOKEN = re.compile('|'.join(_PATTERNS))


def _normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.upper()) if not unicodedata.combining(c))


def _fields(text):
    text = _normalized(text)
    matches = list(_TOKEN.finditer(text))
    result = {}
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        value = ' '.join(text[match.end():end].strip(' \t\r\n:').split())
        key = _VARIANTS[int(match.lastgroup[1:])][1]
        result.setdefault(key, []).append(value)
    return result


def _unique(values, pattern, convert=lambda v: v):
    found = set()
    for value in values:
        if re.fullmatch(pattern, value):
            try:
                found.add(convert(value))
            except (ValueError, ArithmeticError):
                pass
    return next(iter(found)) if len(found) == 1 else None


def _date(value):
    return datetime.strptime(value, '%d/%m/%Y').date().isoformat()


def _money(value):
    amount = Decimal(re.sub(r'^R\$\s*', '', value).replace('.', '').replace(',', '.'))
    if not 0 < amount <= Decimal('9999999999.99'):
        raise ValueError()
    return str(amount.quantize(Decimal('.01')))


def _parse(text):
    fields = _fields(text)
    def pick(key, pattern, convert=lambda v: v):
        return _unique(fields.get(key, []), pattern, convert)
    out = {}
    plate = pick('plate', r'[A-Z]{3}[- ]?[0-9][A-Z0-9][0-9]{2}', lambda v: re.sub(r'[- ]', '', v))
    auto = pick('auto', r'(?=[A-Z0-9./-]*\d)[A-Z0-9./-]{5,80}')
    agency = pick('agency', r'[A-Z0-9][A-Z0-9 .,/&()\-]{2,149}')
    if agency in {'NAO DISPONIVEL', 'NAO SE APLICA'}:
        agency = None
    agency = agency or pick('agency_code', r'\d{5,8}')
    description = pick('description', r'[A-Z][A-Z0-9 .,/;:()\-]{4,499}')
    if description in {'NAO DISPONIVEL', 'NAO SE APLICA'}:
        description = None
    amount = pick('amount', r'(?:R\$\s*)?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}', _money)
    day = pick('date', r'\d{2}/\d{2}/\d{4}', _date)
    hour = pick('time', r'(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?', lambda v: v[:5])
    for key, value in [('plate', plate), ('auto', auto), ('agency', agency), ('description', description), ('amount', amount), ('happened', f'{day}T{hour}' if day and hour else None), ('identification_due', pick('identification_due', r'\d{2}/\d{2}/\d{4}', _date)), ('payment_due', pick('payment_due', r'\d{2}/\d{2}/\d{4}', _date))]:
        if value:
            out[key] = value
    return out


def parse_fine_notice(text):
    """Use the PDF text layer first; do not mix CNH-region OCR noise into it."""
    primary, sep, fallback = (text or '')[:100000].partition('--- OCR DA IMAGEM ---')
    result = _parse(primary)
    # Only use the image as a standalone fallback when the text layer yielded no fields.
    if not result and sep:
        fallback = re.split(r'--- CPF CNH CATEGORIA ---|--- ZONA DE LEITURA MECÂNICA ---', fallback)[0]
        return _parse(fallback)
    return result
