from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from repositories import protocol as protocol_repo, sample as sample_repo
from schemas.sample import SampleProtocolSummary
from services.test_object import resolve_protocol_display_abbreviation
from utils.protocol.formatting import format_protocol_display


async def get_protocols_by_sample_ids(
    db: AsyncSession, sample_ids: list[int]
) -> dict[int, list[SampleProtocolSummary]]:
    """Получить протоколы для списка проб."""
    all_protocols = await protocol_repo.get_protocols_by_sample_ids(db, sample_ids)
    protocol_sample_ids: set[int] = set(sample_ids)
    for protocol in all_protocols:
        if protocol.samples:
            protocol_sample_ids.update(protocol.samples)

    samples_list = await sample_repo.get_samples_by_ids(db, list(protocol_sample_ids))
    samples_by_id = {sample.id: sample for sample in samples_list}
    result: dict[int, list[SampleProtocolSummary]] = {sample_id: [] for sample_id in sample_ids}

    for protocol in all_protocols:
        if not protocol.samples:
            continue
        ordered_samples = [samples_by_id[sample_id] for sample_id in protocol.samples if sample_id in samples_by_id]
        protocol_abbreviation = await resolve_protocol_display_abbreviation(
            db,
            protocol.protocol_abbreviation,
            ordered_samples,
        )
        formatted_protocol_number = format_protocol_display(
            protocol.test_protocol_number,
            protocol.test_protocol_date,
            protocol.is_accredited,
            protocol_abbreviation,
        )
        for sample_id in protocol.samples:
            if sample_id not in result:
                continue
            result[sample_id].append(
                SampleProtocolSummary(
                    id=protocol.id,
                    test_protocol_number=protocol.test_protocol_number,
                    test_protocol_date=protocol.test_protocol_date,
                    is_accredited=protocol.is_accredited,
                    formatted_protocol_number=formatted_protocol_number,
                )
            )

    return result
