# fmi-ls-param-attr

A prototype of an FMI 3.0 layered standard for variable attributes that depend on parameters.

> This is a prototype for discussion. It is not a product of the Modelica Association Project FMI and is not endorsed by it.

In Modelica the `min`, `max` and `nominal` of a variable are parameters, so they can depend on the parameters of the model:

```modelica
Real h(min = h_b, max = h_t, nominal = h_t - h_b);
```

In FMI 3.0 they are literal numbers in the `modelDescription.xml`, which are wrong as soon as an importer changes `h_b` or `h_t`.

This layered standard brings FMI in line with the Modelica rule.
The FMU names, in a manifest, the variable that holds the value of such an attribute:

```xml
<Variable valueReference="1">    <!-- h -->
  <Min valueReference="7"/>      <!-- h_b -->
  <Max valueReference="8"/>      <!-- h_t -->
  <Nominal valueReference="9"/>  <!-- h_range = h_t - h_b, a calculated parameter -->
</Variable>
```

An importer reads the values with `fmi3GetFloat64`, as for any variable.
No function is added to the FMI API, and nothing is added to the `modelDescription.xml`.

The specification is [docs/index.adoc](docs/index.adoc).

## Repository structure

- `docs` -- the specification
- `schema` -- the XML schema of the manifest
- `reference-FMUs` -- a hand-written reference FMU, `Tank`
- `tools/check_manifest.py` -- checks the rules of the specification that the schema cannot express
- `.ci` -- tests of the reference FMU

## Build and test

The reference FMU:

```bash
cmake -S reference-FMUs -B build/cmake
cmake --build build/cmake
python3 tools/check_manifest.py build/cmake/fmus/Tank.fmu
pip install fmpy pytest
pytest .ci/test_tank.py
```

The specification:

```bash
docker run --rm -v $PWD:/documents/ asciidoctor/docker-asciidoctor \
    asciidoctor --destination-dir /documents/build/docs --failure-level WARN docs/index.adoc
```

## License

The specification is released under [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), the code and the schema under the 2-Clause BSD License, see [LICENSE.txt](LICENSE.txt).

The files in `reference-FMUs/include` and `reference-FMUs/src` and `reference-FMUs/CMakeLists.txt` are taken, with small changes, from [fmi-ls-dae](https://github.com/modelica/fmi-ls-dae) and the [Reference FMUs](https://github.com/modelica/Reference-FMUs) of the Modelica Association Project FMI.
