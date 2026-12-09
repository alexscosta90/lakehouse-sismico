from xml.etree import ElementTree

from seismic_dashboard.components.profile_education import seismogram_svg


def test_conceptual_wave_has_more_displacement_at_a_higher_magnitude():
    def amplitudes(magnitude):
        document = ElementTree.fromstring(seismogram_svg(magnitude))
        trace = document.find("{http://www.w3.org/2000/svg}polyline")
        assert trace is not None
        return [float(point.split(",")[1]) for point in trace.attrib["points"].split()]

    lower = amplitudes(4)
    higher = amplitudes(7)

    assert len(lower) == len(higher) == 241
    assert min(higher) < min(lower) < 120 < max(lower) < max(higher)
    assert all(0 <= point <= 240 for point in higher)
