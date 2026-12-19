import re
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class CuratedDocument:
    doc_id: str
    title: str
    url: str
    domain: str
    reliability_tier: str
    passage: str


def sanitize_external_text(text: str) -> str:
    """Treat external/retrieved passages as untrusted data by stripping control/script tags."""
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:4000]


CURATED_EVIDENCE_CORPUS: List[CuratedDocument] = [
    CuratedDocument(
        doc_id="nasa-mars-orbit",
        title="NASA Mars Fact Sheet",
        url="https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html",
        domain="nasa.gov",
        reliability_tier="primary_scientific",
        passage=(
            "Mars is the fourth planet from the Sun. Mars orbits the Sun in 687 Earth days "
            "and has two small moons, Phobos and Deimos."
        ),
    ),
    CuratedDocument(
        doc_id="noaa-earth-shape",
        title="NOAA National Geodetic Survey - Shape of the Earth",
        url="https://oceanservice.noaa.gov/facts/earth-round.html",
        domain="noaa.gov",
        reliability_tier="primary_scientific",
        passage=(
            "Earth is not flat; Earth is an oblate spheroid slightly flattened at the poles "
            "and bulging at the equator, confirmed by geodesy and satellite imagery."
        ),
    ),
    CuratedDocument(
        doc_id="nist-water-boiling",
        title="NIST Chemistry WebBook - Water Phase Properties",
        url="https://webbook.nist.gov/chemistry/",
        domain="nist.gov",
        reliability_tier="primary_scientific",
        passage=(
            "Pure liquid water boils at 100 degrees Celsius (212 degrees Fahrenheit) at standard "
            "sea-level atmospheric pressure of 101.325 kilopascals."
        ),
    ),
    CuratedDocument(
        doc_id="nasa-apollo-11",
        title="NASA Apollo 11 Mission Overview",
        url="https://www.nasa.gov/mission/apollo-11/",
        domain="nasa.gov",
        reliability_tier="primary_scientific",
        passage=(
            "Apollo 11 landed humans on the Moon on July 20, 1969. Neil Armstrong and Buzz Aldrin "
            "walked on the lunar surface while Michael Collins piloted the command module."
        ),
    ),
    CuratedDocument(
        doc_id="eiffel-paris",
        title="Tour Eiffel Official Historical Record",
        url="https://www.toureiffel.paris/en/the-monument/history",
        domain="toureiffel.paris",
        reliability_tier="verified_reference",
        passage=(
            "The Eiffel Tower is a wrought-iron lattice tower located on the Champ de Mars in Paris, "
            "France, completed in 1889 for the Exposition Universelle."
        ),
    ),
    CuratedDocument(
        doc_id="bipm-speed-light",
        title="BIPM SI Brochure - Speed of Light",
        url="https://www.bipm.org/en/publications/si-brochure",
        domain="bipm.org",
        reliability_tier="primary_scientific",
        passage=(
            "The speed of light in vacuum is exactly 299,792,458 meters per second, serving as a "
            "defining physical constant of the International System of Units."
        ),
    ),
    CuratedDocument(
        doc_id="who-vaccines-facts",
        title="World Health Organization - Immunization Evidence",
        url="https://www.who.int/news-room/questions-and-answers/item/vaccines-and-immunization-what-is-vaccination",
        domain="who.int",
        reliability_tier="primary_scientific",
        passage=(
            "Vaccines train the immune system to recognize pathogens and reduce severe disease risk. "
            "Large-scale epidemiological studies show vaccines do not cause autism."
        ),
    ),
    CuratedDocument(
        doc_id="spacex-falcon9",
        title="Orbital Launch Vehicle Milestones",
        url="https://www.spacex.com/vehicles/falcon-9/",
        domain="spacex.com",
        reliability_tier="verified_reference",
        passage=(
            "Falcon 9 first launched in 2010 and became the first orbital-class rocket capable of "
            "propulsive first-stage booster landing and reuse."
        ),
    ),
]
