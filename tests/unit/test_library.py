"""Testes da biblioteca (doc 11 - Biblioteca e historico)."""

from __future__ import annotations

from xapp_studio_bass.infrastructure.database import Database


def test_add_e_list_tracks(tmp_path):
    db = Database(tmp_path / "test.db")
    id1 = db.add_track(
        {
            "path": "/a.mp3",
            "title": "Musica A",
            "artist": "Artista A",
            "duration_s": 120.0,
            "format": "mp3",
        }
    )
    id2 = db.add_track(
        {
            "path": "/b.mp3",
            "title": "Musica B",
            "artist": "Artista B",
            "duration_s": 180.0,
            "format": "flac",
        }
    )

    tracks = db.list_tracks()
    assert len(tracks) == 2
    assert tracks[0]["title"] == "Musica A"
    assert tracks[1]["title"] == "Musica B"
    db.close()


def test_upsert_por_caminho(tmp_path):
    db = Database(tmp_path / "test.db")
    id1 = db.add_track({"path": "/a.mp3", "title": "Titulo 1", "artist": "A"})
    id2 = db.add_track({"path": "/a.mp3", "title": "Titulo 2", "artist": "B"})
    assert id1 == id2  # mesmo caminho = upsert

    t = db.get_track(id1)
    assert t["title"] == "Titulo 2"
    assert t["artist"] == "B"
    db.close()


def test_busca_por_titulo_e_artista(tmp_path):
    db = Database(tmp_path / "test.db")
    db.add_track({"path": "/a.mp3", "title": "Musica Especial", "artist": "Artista X"})
    db.add_track({"path": "/b.mp3", "title": "Outra Musica", "artist": "Especialista Y"})

    # Busca por titulo
    r = db.list_tracks(query="Especial")
    assert len(r) == 2  # "Musica Especial" e "Especialista Y"

    # Busca por artista
    r = db.list_tracks(query="Artista X")
    assert len(r) == 1
    assert r[0]["title"] == "Musica Especial"
    db.close()


def test_remove_track(tmp_path):
    db = Database(tmp_path / "test.db")
    id1 = db.add_track({"path": "/a.mp3", "title": "Musica A"})
    id2 = db.add_track({"path": "/b.mp3", "title": "Musica B"})

    db.remove_track(id1)
    tracks = db.list_tracks()
    assert len(tracks) == 1
    assert tracks[0]["title"] == "Musica B"
    db.close()


def test_library_service_list(tmp_path):
    from xapp_studio_bass.services.library import LibraryService

    db = Database(tmp_path / "test.db")
    service = LibraryService(db)
    service.add_track({"path": "/a.mp3", "title": "Musica A", "artist": "Artista"})

    tracks = service.list_tracks()
    assert len(tracks) == 1
    assert tracks[0]["title"] == "Musica A"
    db.close()
