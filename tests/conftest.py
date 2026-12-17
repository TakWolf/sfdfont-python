from pathlib import Path

import pytest

from sfdfont import SfdFont


@pytest.fixture(scope='session')
def project_root_dir() -> Path:
    return Path(__file__).parents[1]


@pytest.fixture(scope='session')
def assets_dir(project_root_dir: Path) -> Path:
    return project_root_dir.joinpath('assets')


@pytest.fixture(params=['BoxesAndBounds.sfd', 'NimbusLGCUni-Regular.sfd', 'DejaVuSerif.sfd'])
def metric_font(request: pytest.FixtureRequest, assets_dir: Path) -> SfdFont:
    return SfdFont.load(assets_dir.joinpath('fontforge', request.param))


@pytest.fixture(params=['DejaVuSerif.sfd', 'VKern.sfd', 'NimbusLGCUni-Regular.sfd'])
def layout_font(request: pytest.FixtureRequest, assets_dir: Path) -> SfdFont:
    return SfdFont.load(assets_dir.joinpath('fontforge', request.param))
