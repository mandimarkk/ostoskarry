import pytest
from sqlalchemy.exc import OperationalError
from codes.tietokantayhteys_moduuli import muodosta_engine
from sqlalchemy import text

def test_muodosta_engine_success():
    """
    Testaa, että tietokantayhteys muodostuu onnistuneesti.
    Vaatii, että .env-arvot tai oletusasetukset ovat toimivat.
    """
    engine = muodosta_engine()
    assert engine is not None

    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            assert result.scalar() == 1
    except Exception as e:
        assert False, f"Yhteystesti epäonnistui: {e}"

def test_muodosta_engine_fails():
    # Syötetään suoraan virheelliset tiedot
    engine = muodosta_engine(
        host="localhost",
        tietokanta="virhedb",
        kayttaja="virheuser",
        salasana="virhesalasana",
        portti=5432
    )

    # Tietokantayhteyden pitäisi epäonnistua
    assert engine is None
