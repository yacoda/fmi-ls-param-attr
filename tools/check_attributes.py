#!/usr/bin/env python3
"""Check the fmi-ls-param-attr annotations and manifest of an FMU against the
rules of the specification that the XML schemas cannot express.

Usage: check_attributes.py model.fmu
       check_attributes.py modelDescription.xml fmi-ls-manifest.xml
"""
import sys
import xml.etree.ElementTree as ET
import zipfile

LS_NAME = "com.yacoda.fmi-ls-param-attr"
MANIFEST_PATH = "extra/" + LS_NAME + "/fmi-ls-manifest.xml"
LS_NAMESPACE = "{http://fmi-standard.org/fmi-ls-manifest}"

FLOAT_TYPES = {"Float32", "Float64"}
INTEGER_TYPES = {"Int8", "UInt8", "Int16", "UInt16", "Int32", "UInt32", "Int64", "UInt64"}
ATTRIBUTE_CAUSALITIES = {"parameter", "calculatedParameter", "structuralParameter"}
ATTRIBUTES = ("Min", "Max", "Nominal", "Start")


def dimensions(variable):
    return [(d.get("start"), d.get("valueReference")) for d in variable.findall("Dimension")]


def annotations(variable):
    """The annotations of type LS_NAME of a variable."""
    return [a for a in variable.findall("Annotations/Annotation") if a.get("type") == LS_NAME]


def check(model_description, manifest):
    """Return the list of rule violations, empty if the FMU is valid."""
    errors = []
    variables = {v.get("valueReference"): v for v in model_description.find("ModelVariables")}

    name = manifest.get(LS_NAMESPACE + "fmi-ls-name")
    if name != LS_NAME:
        errors.append(f"fmi-ls-name of the manifest is '{name}', expected '{LS_NAME}'")

    for vr, target in variables.items():
        found = annotations(target)
        if not found:
            continue
        where = f"Variable '{target.get('name')}'"
        if len(found) > 1:
            errors.append(f"{where} has more than one annotation of type {LS_NAME}")

        elements = list(found[0])
        attributes = [e for e in elements if e.tag in ATTRIBUTES]
        for e in elements:
            if e.tag not in ATTRIBUTES:
                errors.append(f"{where}: unknown element <{e.tag}> in the annotation")
        if not attributes:
            errors.append(f"{where}: the annotation has none of Min, Max, Nominal and Start")
        for tag in ATTRIBUTES:
            if sum(e.tag == tag for e in attributes) > 1:
                errors.append(f"{where}: the annotation has more than one {tag}")

        for attribute in attributes:
            what = f"{where}, {attribute.tag}"
            allowed = FLOAT_TYPES if attribute.tag in ("Nominal", "Start") else FLOAT_TYPES | INTEGER_TYPES | {"Enumeration"}
            if target.tag not in allowed:
                errors.append(f"{what}: not allowed for a variable of type {target.tag}")
            if attribute.tag == "Start" and target.get("initial") != "approx":
                errors.append(f"{what}: only allowed for a variable with initial=\"approx\", "
                              f"not {target.get('initial', 'the default initial')}")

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
            if (holder.get("causality", "local") not in ATTRIBUTE_CAUSALITIES
                    and holder.get("variability") != "constant"):
                errors.append(f"{what}: '{holder.get('name')}' has causality "
                              f"{holder.get('causality', 'local')}, expected parameter, "
                              f"calculatedParameter, structuralParameter or a constant")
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
        n = sum(bool(annotations(v)) for v in model_description.find("ModelVariables"))
        print("OK:", n, "variable(s) with parameter-dependent attributes")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
