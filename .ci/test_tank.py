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
from check_manifest import MANIFEST_PATH, check  # noqa: E402

FMU = os.environ.get("TANK_FMU", "build/cmake/fmus/Tank.fmu")


@pytest.fixture
def tank():
    unzipdir = extract(FMU)
    model_description = read_model_description(FMU)
    manifest = ET.parse(Path(unzipdir) / MANIFEST_PATH).getroot()
    fmu = FMU3Model(
        guid=model_description.instantiationToken,
        unzipDirectory=unzipdir,
        modelIdentifier=model_description.modelExchange.modelIdentifier,
        instanceName="tank",
    )
    fmu.instantiate()
    yield fmu, model_description, manifest, unzipdir
    fmu.freeInstance()
    shutil.rmtree(unzipdir, ignore_errors=True)


def attribute_variables(model_description, manifest, name):
    """The value references that hold the attributes of the variable `name`."""
    vr = {v.name: v.valueReference for v in model_description.modelVariables}[name]
    entry = manifest.find(f"Variable[@valueReference='{vr}']")
    return {e.tag.lower(): int(e.get("valueReference")) for e in entry if e.tag != "Annotations"}


def test_manifest_rules(tank):
    _, _, manifest, unzipdir = tank
    assert check(ET.parse(Path(unzipdir) / "modelDescription.xml").getroot(), manifest) == []


def test_given_attributes(tank):
    _, model_description, manifest, _ = tank
    assert set(attribute_variables(model_description, manifest, "h")) == {"min", "max", "nominal"}
    # the min of q_out is a literal in the modelDescription.xml
    assert set(attribute_variables(model_description, manifest, "q_out")) == {"max"}


def test_default_parameters_match_literals(tank):
    fmu, model_description, manifest, _ = tank
    fmu.enterInitializationMode()
    for variable in model_description.modelVariables:
        if variable.name not in ("h", "q_out"):
            continue
        for attribute, vr in attribute_variables(model_description, manifest, variable.name).items():
            assert fmu.getFloat64([vr]) == [float(getattr(variable, attribute))]


def test_attributes_follow_parameters(tank):
    fmu, model_description, manifest, _ = tank
    vr = {v.name: v.valueReference for v in model_description.modelVariables}
    h = attribute_variables(model_description, manifest, "h")
    q_out = attribute_variables(model_description, manifest, "q_out")

    fmu.enterInitializationMode()
    fmu.setFloat64([vr["h_b"], vr["h_t"]], [1.0, 5.0])
    assert fmu.getFloat64([h["min"], h["max"], h["nominal"]]) == [1.0, 5.0, 4.0]
    assert fmu.getFloat64([q_out["max"]]) == [pytest.approx(0.4 * 4.0)]
    fmu.exitInitializationMode()

    # the nominal of a continuous state agrees with fmi3GetNominalsOfContinuousStates
    fmu.enterContinuousTimeMode()
    nominals = (ctypes.c_double * 1)()
    fmu.getNominalsOfContinuousStates(nominals, 1)
    assert list(nominals) == [4.0]

    # an attribute held by a tunable variable follows the tunable parameter
    fmu.enterEventMode()
    fmu.setFloat64([vr["c"]], [0.5])
    assert fmu.getFloat64([q_out["max"]]) == [pytest.approx(0.5 * 4.0)]
