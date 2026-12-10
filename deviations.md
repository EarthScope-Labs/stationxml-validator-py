# Deviations

`stationxml_validator` and the `stationxml-validator` command were originally
modeled on the Java StationXML Validator 1.9.0. Rule logic is ported from the Java
StationXML Validator 1.9.0 as it behaves, not as the rules are described, except
where that behavior was a bug. This file lists every difference between this port
and the Java validator. Java paths are relative to
`src/main/java/edu/iris/dmc/station/` unless noted.

## Rule descriptions

`stationxml-validator --rules` is the description of the rules. It is written for this
package and states what each rule checks, including its severity and the channels it
skips. Java's descriptions, in `docs/tests.md`, are not reproduced; where Java's logic
differed from them, this package follows the description and the difference is listed
under [Rules that differ from the Java validator](#rules-that-differ-from-the-java-validator).

### 401: stage sequence
When the last stage number equals the stage count minus one (zero-based numbering),
one `Invalid stage sequence number N` error is reported and no other stage is checked,
as in `conditions/StageSequenceCondition.java:56-58`.

### Restrictions in `docs/tests.md`
The restriction columns in `docs/tests.md` do not always match the restrictions the
registry wires up. For example, 222 lists C1 and C2, but distance is a station rule
and has no restrictions, and 411 lists C1, C2 and R1, but `RuleEngineRegistry.java:247`
passes none. The code is authoritative here.

### Disabled rules still documented
Rules 322, 406, 417, 424 and 425 are documented in `docs/tests.md` but are not
registered in Java. They are ported here and also left unregistered.

## Rules that differ from the Java validator

`tools/compare_stationxml_validator.py` passes the rules below to `--ignore-rules` for
both validators, as their results differ by design.

- **101, 201, 301:** codes are A-Z and 0-9 only. Java's pattern `[A-Z0-9_\*\?]`
  (`RuleEngineRegistry.java:84,108,143`) also accepted `_`, `*` and `?`.
- **302:** the location code pattern is `[A-Z0-9]{0,2}|  |--`. Java's
  `([A-Z0-9\*\ ]{0,2})?` (`RuleEngineRegistry.java:151`) rejected `--` and accepted
  `*` and codes mixing spaces and characters, such as `" A"`.
- **111, 211:** each epoch is compared with every later epoch of the same code.
  `conditions/EpochOverlapCondition.java` compared adjacent epochs only, so of
  2000-2020, 2005-2006 and 2010-2011 it did not report 2000-2020 with 2010-2011.
- **210, 310:** a station or channel without a startDate is an error. Java reported
  it only when an endDate was given.
- **332:** the dip of an N channel must be within -5..5.
  `conditions/OrientationCondition.java:75` tested `dip < 5 || dip > -5`, which is
  true for every dip, so Java never reported the dip.
- **333:** the azimuth bounds are inclusive. `conditions/OrientationConditionE.java:68`
  rejected an azimuth of exactly 85, 95, 265 or 275.
- **334:** the azimuth is 355..360 or 0..5 and the dip -90..-85 or 85..90, inclusive.
  `conditions/OrientationConditionZ.java:68-72` rejected an azimuth of exactly 5 or
  355 and accepted a dip strictly inside -95..-85 or 85..95.
- **402:** single-stage responses are checked, and an empty unit name is not a unit.
  `conditions/UnitCondition.java:54` skipped responses with fewer than two stages, and
  `rules/UnitTable.java` ended with two `""` entries.
- **410:** a response without an InstrumentSensitivity passes; 416 reports it.
  `conditions/EmptySensitivityCondition.java:46` failed it. As in Java, a negative
  value passes, as it records reversed polarity.
- **412:** the product of the stage gains and the sensitivity are compared as
  magnitudes, `abs(|a| - |b|) / |a| < 0.05` with `a` the product, so polarity is not
  compared. `rules/Util.java:8` divided by the signed product, so a negative product,
  for example from a polarity-reversing stage, always passed. A StageGain without a
  Frequency makes the rule pass, as a gain at another frequency does; Java left that
  gain out of the product.
- **413:** a StageGain without a Value or a Frequency is an error.
  `conditions/StageGainNonZeroCondition.java:67-68` checked only for a value of 0. As in
  Java, a negative gain passes.
- **414:** a response without an InstrumentSensitivity is checked against its stage
  gains only. Java treated a missing InstrumentSensitivity as one normalized at 0 Hz.
- **416:** a response with stages but no Polynomial stage needs an InstrumentSensitivity,
  whatever the order of its stages. `conditions/InstrumentSensitivityCondition.java:51-65`
  passed at the first Polynomial stage when an InstrumentPolynomial was present, and
  otherwise failed at any non-polynomial stage.

## Errors the Java validator raised that this package reports

Java threw a `NullPointerException` on each of these inputs, which ended the run, or
under `--continue-on-error` skipped the rest of the file. Each one now has a result:

- **305:** a missing SampleRate on a channel with a response is a warning.
- **222:** a channel without coordinates gets the warning
  `Chan: CODE Loc: LOC has no Latitude or Longitude` and is skipped.
- **422:** a Decimation without InputSampleRate gives
  `[stage NN] must include Decimation:Samplerate` and the next stage is checked.
- **111/211:** epochs without a start date sort first instead of raising.

## Behavior that differs from the Java validator

- **Command line fixes:**
  - `--version` prints the version of this package.
  - `--verbose` and `--debug` take effect.
  - With `--continue-on-error`, an error while printing one file's results no longer
    skips the files after it.
- **402:** reports the null-output-unit error for stage numbers of 10 and above. Java's
  formatting branch for those stages never added it.
- **403:** the message names the closest earlier stage that has units. Java named
  stage N-1, or N-2 after any stage without units.
- **404:** an incomplete FIR stage gets one error. Java also added
  `Gain and|or decimation are missing`.
- **421:** the message names the stage that carries the last decimation. Java used the
  total stage count.
- **422:** the message names the stage the previous decimation came from. Java named
  stage N-1. A Decimation whose InputSampleRate is not positive or whose Factor is
  below 1 is also an error, and the next stage is not compared with it.
- **424 (unregistered):** a decimation stage without units no longer stops the check
  of the remaining stages.
- **425 (unregistered):** analog Coefficients stages numbered 10 and above are labeled
  `CoefficientsType:CfTransferFunctionType`. Java labeled them `PolesZeros`.
- **222:** distance is computed with the haversine formula on a sphere of radius
  6371.0 km. Java used the spherical law of cosines with 111.18957696 km per degree
  (60 nautical miles, converted through statute miles), a radius of 6370.69 km, so
  reported distances are about 0.005% larger. Java's formula returned NaN, and so
  passed, for coincident or nearly coincident coordinates; the haversine formula
  gives a distance for any coordinates.
- **Message formatting:** messages use Python formatting, so they differ from Java's
  in form but not in meaning. `tools/compare_stationxml_validator.py` normalizes these differences
  before it compares rows.
  - Numbers print as Python `repr`, e.g. `10000000.0`, `1e-05`, `inf`, where Java
    printed `1.0E7`, `1.0E-5`, `Infinity`.
  - Missing values print as `None` where Java printed `null`.
  - Stage numbers are always zero padded to two digits.
  - Each message has one wording. Java's wording for stage numbers of 10 and above
    differed, e.g. `stage [10]` for `Stage [10]` (403) and `Channel:Samplerate:` for
    `Chan:Samplerate` (421).
  - Dates in 110, 210 and 310 messages print as `yyyy-MM-ddTHH:mm:ss` in UTC, like
    every other date. Java printed a `ZonedDateTime`, e.g. `2018-08-06T00:00Z[UTC]`.
- **Command line:** options are parsed with `argparse`. They are case sensitive, the
  help text differs, and `--help` may be combined with other options. Usage errors
  print the usage line to stderr and exit with status 1.
- **Python API:** the Java classes are not mirrored. Conditions return a list of
  `Violation`s instead of `Success`, `Error`, `Warning` or `NestedMessage` results, and
  `Validator` and `RuleRegistry` replace `RuleEngineService` and `RuleEngineRegistry`.
  The validator, not each condition, skips channels exempted by a rule's
  restrictions. `RuleRegistry.get` does not remove the rule; Java's `getRule` did.
- **Output formats:** the XML and HTML output streams and the report format are not
  ported. Java's XML stream was a stub, and none of them could be selected from the
  command line.
- **Parser messages:** schema and well-formedness errors come from libxml2 rather than
  Xerces. They are given as `line N, column M: message`, and the wording differs, e.g.
  `Opening and ending tag mismatch: Station` instead of
  `The element type "Station" must be terminated by the matching end-tag`.
  libxml2 reports column 0 for schema errors. Text inside an element that may only
  contain elements is reported at the element's start tag, where Xerces reports its end
  tag.
- **Tie ordering:** messages are sorted by rule id and description. Rows that tie, for
  example the same message on several channels, keep the order the rules produced
  them in. Java left ties in `HashSet` identity order, which can change from one run
  to the next on the same file.
- **Logging:**
  - Log lines use Python level names, e.g. `[ERROR]` where Java printed `[SEVERE]`.
  - Stack traces are logged only with `--verbose` or `--debug`.
  - The FDSN networks lookup logs at the command line's level.
  - Logger names are Python module names, e.g. `stationxml_validator.cli`.
- **Line endings:** every output line ends with the platform line ending. Java used it
  for CSV rows, but wrote `\n` in the `PASSED` summary and the blank line after the
  rows.
- **Temporary network URL:** the networks service URL is overridden with the
  `FDSN_NETWORKS_URL` environment variable instead of a Java system property.
- **Input files:** StationXML, dataless SEED, RESP and SAC PZ are read. A file that is
  not StationXML is read as dataless SEED only if it starts with a SEED volume header.
  RESP and SAC PZ carry no network, station or channel
  metadata, so only the response rules are applied to them, except 411 and 421, which
  need the channel sample rate. SAC PZ also skips 420, as it has no decimation, and 431
  and 433, as its normalization and gain frequency (1 Hz) are set when it is read; its
  single stage gain is taken as the instrument sensitivity. A file in none of these
  formats is an error, or in a directory is skipped with a warning. Java read every file
  that was not StationXML as SEED, so a stray file in a directory stopped the run.
  Directory files are also processed in sorted order, where Java used `Files.walk` order.
- **Temporary network lookups:** a failed lookup is not retried for later files in the
  same run, and `--offline` skips the lookup. Java had neither.
- **Dataless SEED:** read through ObsPy (the `seed` extra) instead of the IRIS SEED
  converter, and the converted documents differ. For
  `tests/data/S.AUGRF.dataless.fromMichelleSalmon`, Java reports PASSED. Python
  reports rule 304 (no sensor description) and rule 402 warnings, because ObsPy keeps
  units such as `M/S` and `COUNTS` as written in the volume.

## Rules added in this package

These rules check the numbers of the response with `seismic_response.checks`, which
`seismic-response check` also runs. They are absent from the Java validator,
and `tools/compare_stationxml_validator.py` ignores them when comparing the two. They
skip channels the other response rules skip (restrictions C1, C2 and R1), and leave to
rules 411-414 the problems those rules report. A channel whose response cannot be read
for evaluation gets a 430 warning, `Response not checked: <reason>`, and no other rule
of this group.

| Rule | Severity | Check |
|---|---|---|
| 430 | Warning | InstrumentSensitivity:Value equals the product of the stage gains, each carried to InstrumentSensitivity:Frequency through the response of its stage. Unlike 412, it also checks stages whose gains are given at other frequencies. |
| 431 | Warning | A LAPLACE PolesZeros NormalizationFactor gives a gain of 1 at NormalizationFrequency. The message notes when PzTransferFunctionType looks to have Hz and rad/s swapped. |
| 432 | Warning | FIR coefficients sum to 1, or note a high-pass filter when they sum to about 0. |
| 433 | Warning | StageGain:Frequency is below the output Nyquist frequency of a digital stage (its input sample rate over twice its decimation factor) and within 3 dB of the stage's passband. |
| 434 | Warning | Complex poles and zeros occur in conjugate pairs. |
| 435 | Error / Warning | Poles are stable: Real < 0 for LAPLACE, modulus < 1 for DIGITAL. A pole on the boundary is a warning, except an integrator (a LAPLACE pole at 0, a DIGITAL pole at 1). |
| 436 | Warning | The Decimation:Delay of a symmetric FIR is (number of coefficients - 1)/2 input samples, within one sample. |
| 437 | Warning | ResponseList frequencies are positive and increasing; amplitudes are finite and not negative, phases finite. |
