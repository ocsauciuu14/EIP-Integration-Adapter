import json
from pathlib import Path

from shared.schemas import (
    CanonicalMessage,
    EnrichedMessage,
    FinanceMessage
)


def load_json(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8-sig")
    )


canonical = CanonicalMessage(
    **load_json("samples/expected/canonical.json")
)

enriched = EnrichedMessage(
    **load_json("samples/expected/enriched.json")
)

finance = FinanceMessage(
    **load_json("samples/expected/finance.json")
)

# Kiem tra du lieu goc duoc giu nguyen
assert canonical.model_dump() == enriched.model_dump(
    exclude={
        "price_per_credit",
        "tuition_amount",
        "currency"
    }
)

# Kiem tra cong thuc hoc phi
assert enriched.tuition_amount == (
    enriched.credits * enriched.price_per_credit
)

# Kiem tra ket qua loc du lieu
assert finance.model_dump() == enriched.model_dump(
    exclude={"student_name", "email"}
)

print("PASS: CanonicalMessage")
print("PASS: EnrichedMessage")
print("PASS: FinanceMessage")
print("PASS: Kiem tra cong thuc hoc phi")
print("PASS: Kiem tra tinh nhat quan du lieu")