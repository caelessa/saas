"""Prazos de apuração de recebimentos e pagamento dos repasses."""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class SettlementPeriod:
    start: date
    end: date
    payment_on: date | None

    @property
    def last_day(self) -> date:
        return self.end - timedelta(days=1)


def settlement_period(reference, schedules):
    """Retorna o período que contém a referência. A data final é exclusiva.

    As configurações vêm em ordem crescente de vigência. A transição começa
    no fim do período anterior e pode gerar um período de menos de sete dias.
    """
    active = next((item for item in reversed(schedules) if item.effective_on <= reference), None)
    upcoming = next((item for item in schedules if item.effective_on > reference), None)
    start_weekday = active.start_weekday if active else 0
    nominal_start = reference - timedelta(days=(reference.weekday() - start_weekday) % 7)
    start = max(nominal_start, active.effective_on) if active else nominal_start
    end = nominal_start + timedelta(days=7)
    if upcoming:
        end = min(end, upcoming.effective_on)

    payment_on = None
    if active and active.payment_weekday is not None:
        payment_on = end + timedelta(days=(active.payment_weekday - end.weekday()) % 7)
    return SettlementPeriod(start, end, payment_on)
