"""Read the parameter-dependent attributes of the Tank reference FMU.

The path of the FMU is given by the environment variable TANK_FMU.
"""
import ctypes
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fmpy import extract, read_model_description
from fmpy.fmi3 import FMU3Model

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from check_attributes import MANIFEST_PATH, annotations, check  # noqa: E402

FMU = os.environ.get("TANK_FMU", "build/cmake/fmus/Tank.fmu")
N_OUT = 2


@pytest.fixture
def tank():
    unzipdir = extract(FMU)
    model_description = read_model_description(FMU)
    xml = ET.parse(Path(unzipdir) / "modelDescription.xml").getroot()
    manifest = ET.parse(Path(unzipdir) / MANIFEST_PATH).getroot()
    fmu = FMU3Model(
        guid=model_description.instantiationToken,
        unzipDirectory=unzipdir,
        modelIdentifier=model_description.modelExchange.modelIdentifier,
        instanceName="tank",
    )
    fmu.instantiate()
    yield fmu, xml, manifest
    fmu.freeInstance()
    shutil.rmtree(unzipdir, ignore_errors=True)


def variables(xml):
    """The variables of the modelDescription.xml by name."""
    return {v.get("name"): v for v in xml.find("ModelVariables")}


def vr(xml, name):
    return int(variables(xml)[name].get("valueReference"))


def size(xml, vr_):
    """The number of elements of the variable with value reference vr_."""
    variable = next(v for v in xml.find("ModelVariables") if int(v.get("valueReference")) == vr_)
    n = 1
    for dimension in variable.findall("Dimension"):
        n *= int(dimension.get("start"))
    return n


def attribute_variables(xml, name):
    """The value references that hold the attributes of the variable `name`,
    from its annotation in the modelDescription.xml."""
    (annotation,) = annotations(variables(xml)[name])
    return {e.tag.lower(): int(e.get("valueReference")) for e in annotation}


def get(fmu, xml, vr_):
    return fmu.getFloat64([vr_], nValues=size(xml, vr_))


def test_rules(tank):
    _, xml, manifest = tank
    assert check(xml, manifest) == []


def test_manifest_announces_only(tank):
    _, _, manifest = tank
    assert manifest.tag == "fmiLayeredStandardManifest"
    assert len(manifest) == 0


def test_given_attributes(tank):
    _, xml, _ = tank
    assert set(attribute_variables(xml, "h")) == {"min", "max", "nominal", "start"}
    # the min of q_out holds for all elements and is a literal in the modelDescription.xml
    assert set(attribute_variables(xml, "q_out")) == {"max", "nominal"}


def test_default_parameters_match_literals(tank):
    fmu, xml, _ = tank
    fmu.enterInitializationMode()
    h = variables(xml)["h"]
    for attribute, vr_ in attribute_variables(xml, "h").items():
        assert get(fmu, xml, vr_) == [float(h.get(attribute))]

    # per-element values: the literal max holds for all elements, nominal has no literal
    q_out = variables(xml)["q_out"]
    attributes = attribute_variables(xml, "q_out")
    assert max(get(fmu, xml, attributes["max"])) == pytest.approx(float(q_out.get("max")))
    assert q_out.get("nominal") is None


def test_constant_attribute_without_running(tank):
    """A constant attribute variable can be read from the modelDescription.xml alone."""
    fmu, xml, _ = tank
    nominal = attribute_variables(xml, "q_out")["nominal"]
    holder = next(v for v in xml.find("ModelVariables") if int(v.get("valueReference")) == nominal)
    from_xml = [float(x) for x in holder.get("start").split()]
    assert from_xml == [0.5, 0.25]
    fmu.enterInitializationMode()
    assert get(fmu, xml, nominal) == from_xml


def test_attributes_follow_parameters(tank):
    fmu, xml, _ = tank
    h = attribute_variables(xml, "h")
    q_out = attribute_variables(xml, "q_out")

    fmu.enterInitializationMode()
    fmu.setFloat64([vr(xml, "h_b"), vr(xml, "h_t"), vr(xml, "q_in")], [1.0, 5.0, 0.6])
    assert get(fmu, xml, h["min"]) == [1.0]
    assert get(fmu, xml, h["max"]) == [5.0]
    assert get(fmu, xml, h["nominal"]) == [4.0]
    assert get(fmu, xml, h["start"]) == [5.0]
    assert get(fmu, xml, q_out["max"]) == pytest.approx([0.4 * 4.0, 0.2 * 4.0])

    # the steady state h = h_b + q_in/sum(c), found from the guess h_t
    assert get(fmu, xml, vr(xml, "h")) == pytest.approx([1.0 + 0.6 / 0.6])
    assert get(fmu, xml, vr(xml, "q_out")) == pytest.approx([0.4, 0.2])
    assert get(fmu, xml, vr(xml, "der(h)")) == pytest.approx([0.0])
    fmu.exitInitializationMode()

    # the nominal of a continuous state agrees with fmi3GetNominalsOfContinuousStates
    fmu.enterContinuousTimeMode()
    nominals = (ctypes.c_double * 1)()
    fmu.getNominalsOfContinuousStates(nominals, 1)
    assert list(nominals) == [4.0]

    # an attribute held by a tunable variable follows the tunable parameter
    fmu.enterEventMode()
    fmu.setFloat64([vr(xml, "c")], [0.5, 0.3])
    assert get(fmu, xml, q_out["max"]) == pytest.approx([0.5 * 4.0, 0.3 * 4.0])


def test_guess_set_by_importer(tank):
    """The importer can replace the guess of h before Initialization Mode, not after."""
    fmu, xml, _ = tank
    fmu.setFloat64([vr(xml, "h")], [2.5])
    fmu.enterInitializationMode()
    fmu.setFloat64([vr(xml, "q_in")], [0.3])
    assert get(fmu, xml, vr(xml, "h")) == pytest.approx([0.5 + 0.3 / 0.6])
    with pytest.raises(Exception):
        fmu.setFloat64([vr(xml, "h")], [1.0])
