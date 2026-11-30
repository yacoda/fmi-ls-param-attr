#!/usr/bin/env python3
"""Check the fmi-ls-param-attr manifest of an FMU against the rules that the
XML schema cannot express.

Usage: check_manifest.py model.fmu
       check_manifest.py modelDescription.xml fmi-ls-manifest.xml
"""
import sys
import xml.etree.ElementTree as ET
import zipfile

LS_NAME = "com.yacoda.fmi-ls-param-attr"
MANIFEST_PATH = "extra/" + LS_NAME + "/fmi-ls-manifest.xml"
LS_NAMESPACE = "{http://fmi-standard.org/fmi-ls-manifest}"

FLOAT_TYPES = {"Float32", "Float64"}
INTEGER_TYPES = {"Int8", "UInt8", "Int16", "UInt16", "Int32", "UInt32", "Int64", "UInt64"}
ATTRIBUTE_VARIABILITIES = {"constant", "fixed", "tunable"}


def variability(variable):
    default = "continuous" if variable.tag in FLOAT_TYPES else "discrete"
    return variable.get("variability", default)


def dimensions(variable):
    return [(d.get("start"), d.get("valueReference")) for d in variable.findall("Dimension")]


def check(model_description, manifest):
    """Return the list of rule violations, empty if the manifest is valid."""
    errors = []
    variables = {v.get("valueReference"): v for v in model_description.find("ModelVariables")}

    name = manifest.get(LS_NAMESPACE + "fmi-ls-name")
    if name != LS_NAME:
        errors.append(f"fmi-ls-name is '{name}', expected '{LS_NAME}'")

    seen = set()
    for entry in manifest.findall("Variable"):
        vr = entry.get("valueReference")
        target = variables.get(vr)
        if target is None:
            errors.append(f"Variable valueReference={vr} is not in ModelVariables")
            continue
        where = f"Variable '{target.get('name')}'"
        if vr in seen:
            errors.append(f"{where} has more than one Variable element")
        seen.add(vr)

        attributes = [e for e in entry if e.tag in ("Min", "Max", "Nominal")]
        if not attributes:
            errors.append(f"{where} has none of Min, Max and Nominal")

        for attribute in attributes:
            what = f"{where}, {attribute.tag}"
            allowed = FLOAT_TYPES if attribute.tag == "Nominal" else FLOAT_TYPES | INTEGER_TYPES | {"Enumeration"}
            if target.tag not in allowed:
                errors.append(f"{what}: not allowed for a variable of type {target.tag}")

            attribute_vr = attribute.get("valueReference")
            holder = variables.get(attribute_vr)
            if holder is None:
                errors.append(f"{what}: valueReference={attribute_vr} is not in ModelVariables")
                continue
            if attribute_vr == vr:
                errors.append(f"{what}: references the variable itself")
            if holder.tag != target.tag:
                errors.append(f"{what}: '{holder.get('name')}' has type {holder.tag}, "
                              f"expected {target.tag}")
            elif target.tag == "Enumeration" and holder.get("declaredType") != target.get("declaredType"):
                errors.append(f"{what}: '{holder.get('name')}' has declaredType "
                              f"{holder.get('declaredType')}, expected {target.get('declaredType')}")
            if variability(holder) not in ATTRIBUTE_VARIABILITIES:
                errors.append(f"{what}: '{holder.get('name')}' has variability "
                              f"{variability(holder)}, expected constant, fixed or tunable")
            if dimensions(holder) and dimensions(holder) != dimensions(target):
                errors.append(f"{what}: '{holder.get('name')}' is neither a scalar nor "
                              f"of the dimensions of the variable")
    return errors


def main(args):
    if len(args) == 1:
        with zipfile.ZipFile(args[0]) as fmu:
            model_description = ET.fromstring(fmu.read("modelDescription.xml"))
            manifest = ET.fromstring(fmu.read(MANIFEST_PATH))
    elif len(args) == 2:
        model_description = ET.parse(args[0]).getroot()
        manifest = ET.parse(args[1]).getroot()
    else:
        print(__doc__)
        return 2

    errors = check(model_description, manifest)
    for error in errors:
        print("error:", error)
    if not errors:
        print("OK:", len(manifest.findall("Variable")), "variable(s) with parameter-dependent attributes")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
