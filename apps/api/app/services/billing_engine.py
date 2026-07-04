def parse_increment(spec: str) -> tuple[int, int]:
    minimum, block = spec.split("/")
    return int(minimum), int(block)


def billed_seconds(duration_seconds: int, increment: str = "60/6", grace_seconds: int = 0) -> int:
    """Billing 60/6: minutes below `minimum` round up to `minimum`; above it,
    round up to the next `block`-second increment. A call shorter than
    `grace_seconds` (contractual grace period) is billed as zero.
    """
    minimum, block = parse_increment(increment)
    if duration_seconds <= 0:
        return 0
    if grace_seconds and duration_seconds < grace_seconds:
        return 0
    if duration_seconds <= minimum:
        return minimum
    extra = duration_seconds - minimum
    blocks = -(-extra // block)  # ceil division without importing math
    return minimum + blocks * block
