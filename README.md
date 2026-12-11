# stationxml-validator

[![PyPI](https://img.shields.io/pypi/v/stationxml-validator.svg)](https://pypi.org/project/stationxml-validator/)
[![Python versions](https://img.shields.io/pypi/pyversions/stationxml-validator.svg)](https://pypi.org/project/stationxml-validator/)
[![CI](https://github.com/EarthScope-Labs/stationxml-validator-py/actions/workflows/ci.yml/badge.svg)](https://github.com/EarthScope-Labs/stationxml-validator-py/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/stationxml-validator.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/github/1490824965.svg)](https://doi.org/10.5281/zenodo.25075895)

Validate [FDSN StationXML](https://www.fdsn.org/xml/station/) metadata against the FDSN StationXML 1.1 schema and
the EarthScope metadata completeness rules, and check the responses of StationXML, dataless SEED, SEED RESP and SAC
poles-and-zeros files. Responses are read and evaluated with
[seismic-response](https://github.com/EarthScope-Labs/seismic-response), so their numbers are checked as well as
their structure. `stationxml-validator --rules` is the canonical definition of the checks performed.

## Installation

```sh
pip install stationxml-validator
```

Validating dataless SEED requires [ObsPy](https://www.obspy.org) for the conversion to StationXML:

```sh
pip install 'stationxml-validator[seed]'
```

Python 3.11 or later is required.

## Command line

```sh
stationxml-validator <FILE> [OPTIONS]
python -m stationxml_validator <FILE> [OPTIONS]
```

`FILE` is a StationXML, dataless SEED, RESP or SAC PZ file, or a directory, which is searched recursively. Files
are recognized by their content, not their name. A file given directly in none of these formats is an error; in a
directory, such files (for example `.DS_Store` or notes) are skipped with a warning.

StationXML is first validated against the StationXML 1.1 schema, then checked against the rules; a document that
fails the schema is reported as a schema error. Dataless SEED is converted to StationXML with ObsPy (the `seed`
extra) and checked against the rules. RESP and SAC PZ files hold only a response, so only the response rules are
applied to them, less the few that need channel metadata; `--rules` lists them.

| Option | Description |
| --- | --- |
| `--input`, `-i <path>` | Input file or directory (the path may also be given on its own) |
| `--output`, `-o <path>` | Write results to this file instead of stdout |
| `--ignore-warnings` | Report errors only |
| `--ignore-rules <ids>` | Comma separated rule IDs to skip, e.g. `--ignore-rules 222,223` |
| `--continue-on-error` | Log input that cannot be read and continue with the next file |
| `--offline` | Do not look up temporary network epochs; list their year as unknown |
| `--rules`, `-r` | Print the rules |
| `--units`, `-u` | Print the accepted unit names |
| `--verbose` / `--debug` | Log more detail to stderr |
| `--version`, `-v` | Print the version |
| `--help`, `-h` | Print usage |

`--rules`, `--units` and `--version` take no other arguments.

Each rule violation is printed as one CSV row, without quoting and without a header line. The columns are
`RuleId,Type,Network,Station,Channel,Location,StartDate,EndDate,Message`, for example:

```
412,Error,XX,TPASS,BDF,00,2018-08-06T00:00:00,2500-12-31T23:59:59,Product of stage gains 80000.0 must equal total gain 10.0
```

A document without violations prints `PASSED`, followed by the networks it contains. Temporary networks (codes
starting with a digit or X, Y or Z) are listed with the start year of their registered FDSN epoch, for example
`5D:5D2009`. The year is looked up with the [FDSN networks web service](https://www.fdsn.org/ws/networks/1/); set
`FDSN_NETWORKS_URL` to use a different service URL. If the service cannot be reached, the lookup is retried with
backoff, which can take up to about a minute, and the file is reported as an error instead of `PASSED`. On a host without internet
access, use `--offline`; temporary networks are then listed with an unknown year, for example `5D:5Dunknown`.
This lookup is the only network access the tool makes. Validation itself, including from Python, makes none.

The exit status is 0 when validation ran, whether or not rules failed, and 1 for invalid arguments, input that
cannot be read or a failed network lookup (unless `--continue-on-error`). When the reader of the output stops
early, as in `stationxml-validator big.xml | head`, the tool stops quietly with status 1.

## Python

```python
from stationxml_validator import validate

results = validate("station.xml", ignore_rules=[222])
for rule_id, violations in sorted(results.items()):
    for violation in violations:
        channel = violation.channel.code if violation.channel else ""
        print(rule_id, violation.severity.value, channel, violation.description)
```

`validate` accepts a path, bytes, a binary file object or a document returned by `read_document`, and returns a
mapping of rule id to `Violation`s; an empty mapping means the document passed. Dataless SEED is read from a path
only, and needs the `seed` extra. Each violation has a `severity` (`Severity.ERROR` or `Severity.WARNING`), a
`description`, and the `network`, `station` and `channel` it applies to.

`validate` raises `SchemaValidationError` for documents that are not well-formed or do not conform to the schema,
`UnrecognizedFileError` for input in none of the supported formats, and `StationXMLError` for input that cannot be
read otherwise. `UnrecognizedFileError` is a `StationXMLError`, and all of them are
`seismic_response.SeismicResponseError`s.

To add or remove rules, use a `Validator` and its `registry`:

```python
from stationxml_validator import Validator, read_file
from stationxml_validator.conditions import CodeCondition
from stationxml_validator.model import Network

validator = Validator(ignore_warnings=True)
validator.registry.remove(222)
validator.registry.add(901, CodeCondition("Network code must be IU", pattern="IU"), Network)
results = validator.validate(read_file("station.xml"))
```

A condition implements `evaluate_network`, `evaluate_station`, `evaluate_channel` or `evaluate_response` for the
levels it applies to, and returns a list of violations.

## Rules

`stationxml-validator --rules` is the canonical definition of the tests performed. For each rule it gives what is
checked, whether the rule reports errors, warnings or both, and which channels and responses it skips. It also
says which rules apply to RESP and SAC PZ files. Rule IDs are grouped by the level they apply to: 1xx network,
2xx station, 3xx channel and 4xx response. `--ignore-rules` skips rules by ID and `--ignore-warnings` drops
warnings.

## Development

```sh
python -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/pytest --cov
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Publishing a GitHub release publishes the package to PyPI if the release's tag is `v` followed by the
package version (for example v0.2.0) and the tagged commit is on main.

## Contributing

Open pull requests against the `develop` branch, not `main`. Before you open one, make sure the tests and the
lint checks in [Development](#development) pass.

## History

This package succeeds the Java [StationXML Validator](https://github.com/iris-edu/StationXML-Validator), whose
last release was 1.9.0. It keeps that validator's rule IDs and messages, so results from the two can be compared.
For some rules, the Java logic was a bug or did not match the rule's published description. Those rules now do
what `--rules` describes.

New response rules were added. They check the numbers of a response, which the Java validator never evaluated:
the instrument sensitivity against the product of the stage gains, poles/zeros normalization, FIR coefficient
sums, stage gain frequencies, conjugate pairs of poles and zeros, pole stability, the delay of symmetric FIR
filters, and the values of response lists. They use the checks in `seismic_response.checks`, which
`seismic-response check` also runs without this package. RESP and SAC PZ files can now be validated against the
response rules too.

Every difference from the Java validator is listed in
[deviations.md](https://github.com/EarthScope/stationxml-validator-py/blob/main/deviations.md).

### Comparing with the Java validator

`tools/compare_stationxml_validator.py` runs the Java validator jar and this package on the same files and
reports where their output differs. It ignores the rules the Java validator lacks and the rules whose Java logic
is fixed here (listed in deviations.md). It runs files in parallel and resumes an interrupted run. Arguments
after `--` go to both validators:

```sh
.venv/bin/python tools/compare_stationxml_validator.py /path/to/stationxml --jobs 8 --out compare-out -- --ignore-warnings
```

Run it with `--help` for the location of the jar and the other options. See `compare-out/report.md` for the
summary, and add `--diffs` for a diff per differing file.

When both validators reject a document, their schema errors are compared by line, kind of error (for example
unexpected element, facet violation, invalid value, not well-formed) and subject (the element, attribute or
offending value). The wording and the column are not compared, because Xerces and libxml2 word errors differently
and libxml2 reports no column for schema errors.

## License

Apache License 2.0. See [LICENSE](https://github.com/EarthScope/stationxml-validator-py/blob/main/LICENSE).
