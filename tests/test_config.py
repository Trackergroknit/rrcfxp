from pathlib import Path

from oflow.config import load_config


def test_capstone_configuration_loads() -> None:
    root = Path(__file__).resolve().parents[1]
    cfg = load_config(root / "configs" / "capstone.yaml")
    assert cfg.author == "Sajeev Jayaparagasam"
    assert cfg.data.train_dates[-1] < cfg.data.validation_dates[0]
    assert cfg.data.validation_dates[-1] < cfg.data.test_dates[0]
    assert cfg.data.feature_grid_ms % cfg.data.execution_grid_ms == 0
