"""PositionStore: when the position goes to flash."""
from persist import PositionStore


class FakeStepper:
    def __init__(self, position=100, moving=False):
        self.position, self.is_moving = position, moving


def test_writes_once_when_resting_and_not_again(tmp_path):
    path = tmp_path / 'position.txt'
    stepper, now = FakeStepper(), [0]
    store = PositionStore(stepper, str(path), clock=lambda: now[0])
    assert store.save_if_due() and path.read_text() == '100'
    assert not store.save_if_due()                     # unchanged: no flash wear
    stepper.position = 250
    assert store.save_if_due() and path.read_text() == '250'
    assert not (tmp_path / 'position.txt.tmp').exists()


def test_while_moving_writes_at_most_every_few_seconds(tmp_path):
    path = tmp_path / 'position.txt'
    stepper, now = FakeStepper(moving=True), [0]
    store = PositionStore(stepper, str(path), moving_s=5, clock=lambda: now[0])
    store.save_if_due()
    for t, pos in ((1, 150), (4, 300)):
        now[0], stepper.position = t, pos
        assert not store.save_if_due()
    now[0] = 6
    assert store.save_if_due() and path.read_text() == '300'
    stepper.position, stepper.is_moving = 400, False   # the move ends: written at once
    now[0] = 7
    assert store.save_if_due() and path.read_text() == '400'


def test_load_rejects_missing_and_bad_files(tmp_path):
    path = tmp_path / 'position.txt'
    store = PositionStore(None, str(path))
    assert store.load(1000) is None
    for text, want in (('500', 500), ('0', 0), ('1000', 1000), ('1001', None), ('-1', None),
                       ('x', None), ('', None)):
        path.write_text(text)
        assert store.load(1000) == want


def test_a_flash_error_does_not_raise(tmp_path):
    store = PositionStore(FakeStepper(), str(tmp_path / 'no' / 'position.txt'))
    assert store.save_if_due() is False
