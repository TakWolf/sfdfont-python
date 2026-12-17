from collections.abc import Callable
from functools import lru_cache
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
def metric_font(request: pytest.FixtureRequest, font_copy: Callable[[str], SfdFont]) -> SfdFont:
    return font_copy(request.param)


@pytest.fixture(params=['DejaVuSerif.sfd', 'VKern.sfd', 'NimbusLGCUni-Regular.sfd'])
def layout_font(request: pytest.FixtureRequest, font_copy: Callable[[str], SfdFont]) -> SfdFont:
    return font_copy(request.param)


@pytest.fixture(scope='session')
def font_copy(assets_dir: Path) -> Callable[[str], SfdFont]:
    # Share parsing work for the four reused samples, but never expose the cached model.
    @lru_cache(maxsize=4)
    def load(name: str) -> SfdFont:
        return SfdFont.load(assets_dir.joinpath('fontforge', name))

    def copy_font(name: str) -> SfdFont:
        return load(name).deepcopy()

    return copy_font
