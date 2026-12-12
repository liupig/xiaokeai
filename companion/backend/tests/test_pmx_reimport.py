"""PMX imports must distinguish changes to textures, even when the mesh is unchanged."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from sqlmodel import Session, SQLModel, create_engine, select

from app.models import Asset
from app.services import catalog, extractor, importer


def test_repeat_import_reuses_whole_pmx_package(tmp_path: Path, monkeypatch):
    assets = tmp_path / "assets"
    models = assets / "models"
    models.mkdir(parents=True)
    monkeypatch.setattr(importer, "MODELS_DIR", models)
    monkeypatch.setattr(catalog, "MODELS_DIR", models)
    monkeypatch.setattr(catalog, "ASSETS_DIR", assets)
    monkeypatch.setattr(extractor, "TMP_DIR", tmp_path / "tmp")
    engine = create_engine(f"sqlite:///{tmp_path / 'app.db'}")
    SQLModel.metadata.create_all(engine)

    def package(name, texture):
        path = tmp_path / name
        with ZipFile(path, "w") as z:
            z.writestr("角色/model.pmx", b"PMX ")
            z.writestr("角色/textures/face.png", texture)
        return path

    def install(path):
        with Session(engine) as session:
            model, = importer.import_downloaded(session, path, label="角色")
            return model.id

    first = package("original.zip", b"blue")
    with ThreadPoolExecutor(2) as workers:
        a, b = workers.map(install, (first, first))
    assert a == b
    assert install(package("renamed.zip", b"blue")) == a
    updated = install(package("update.zip", b"pink"))
    assert updated != a
    assert install(first) == a
    with Session(engine) as session:
        rows = session.exec(select(Asset).order_by(Asset.id)).all()
        assert [m.label for m in rows] == ["角色", "角色（版本 2）"]
        for item, data in zip(rows, (b"blue", b"pink")):
            pmx = assets / item.path
            assert catalog.register_model(session, pmx).id == item.id
            assert (pmx.parent / "textures/face.png").read_bytes() == data
    assert len([p for p in models.iterdir() if p.is_dir()]) == 2
