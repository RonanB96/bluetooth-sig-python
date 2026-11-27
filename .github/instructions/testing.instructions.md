---
description: Test structure, fixtures, edge cases, and pytest commands
globs: "**/tests/**/*.py,**/test_*.py,**/*_test.py"
alwaysApply: false
applyTo: "**/tests/**/*.py,**/test_*.py,**/*_test.py,tests/c/**/*"
---

# Testing Requirements

## Characteristic Test Pattern

Inherit from `CommonCharacteristicTests` (in `tests/unit/gatt/characteristics/test_characteristic_common.py`). It provides standard tests automatically — you only override three fixtures:

```python
class TestFooCharacteristic(CommonCharacteristicTests):
    @pytest.fixture
    def characteristic(self) -> FooCharacteristic:
        return FooCharacteristic()

    @pytest.fixture
    def expected_uuid(self) -> str:
        return "2AXX"

    @pytest.fixture
    def valid_test_data(self) -> list[CharacteristicTestData]:
        return [
            CharacteristicTestData(bytearray([0x42]), 66, "example value"),
        ]
```

For characteristics with dependencies, also override `dependency_test_data` returning `list[DependencyTestData]`.

## Coverage Policy

Every new function: success + 2 failure cases minimum.

## Required Edge Cases

- Empty: `bytearray([])`
- Boundaries: min, max, just outside
- Sentinels if applicable for the characteristic

## Commands

```bash
python -m pytest tests/ -v                                   # All
python -m pytest -k "battery" -v                             # Filter
python -m pytest --lf                                        # Last failed
python -m pytest tests/ --cov=bluetooth_sig --cov-fail-under=85
```

Tests must be deterministic.

## C11 Runtime Tests

- Use cmocka with the standalone CMake/CTest project under `tests/c/`; do not add
  another C framework or compile production `.c` files as C++.
- Add one focused `unit` target for every handwritten runtime translation unit.
  Static helpers are tested through the owning source's public or private contract;
  never include a production `.c` file.
- Use isolated C fakes for external dependencies in unit targets. Use real
  cooperating modules for `integration` and `btsig::btsig` for `system`.
- Assert observable values, status, bounds, mutation preservation, and interaction
  effects with independent wire vectors. Do not chase line coverage or duplicate
  production algorithms in expected-value helpers.
- Keep generated C and SIG YAML read-only. Verify the unit manifest, CTest labels,
  GCC, Clang, and opt-in ASan/UBSan builds for touched C surfaces.
