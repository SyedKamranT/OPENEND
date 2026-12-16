"""Offline controls for the matched load-histogram pilot."""

from random import Random

from openend.benchmark import Instance, reference_pack
from openend.histogram_live import decode, instances, pack


def test_model_output_strictly_bounded():
    assert decode('{"curve": 1, "exact": 0, "hist": -16}') == (1, 0, -16)
    for raw in ('{"curve": true, "exact": 0, "hist": 0}',
                '{"curve": 1, "exact": 0, "hist": 17}',
                '{"curve": 1, "exact": 0, "hist": 1, "hist": 2}',
                '{"curve": 1, "exact": 0, "hist": 1, "more": 2}'):
        assert decode(raw) is None


def test_masking_only_removes_histogram_feature():
    rng = Random(77)
    for seed in range(10):
        instance = Instance(str(seed), "test", 11, tuple(rng.randint(1, 8) for _ in range(75)))
        assert pack(instance, (2, -4, 16), False) == pack(instance, (2, -4, 0), True)
        assert pack(instance, (0, 0, 0)) == reference_pack("best_fit", instance)


def test_probe_disagrees_without_using_train_or_eval():
    sample = next(instances("behavior_probe", 1))
    assert pack(sample, (0, 0, 16))[1] != pack(sample, (0, 0, 16), False)[1]
    assert next(instances("train", 1)).items != next(instances("fresh_dev", 1)).items
