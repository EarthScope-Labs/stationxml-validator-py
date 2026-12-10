# Response fixtures

Copied unchanged from the test data of
[seismic-response](https://github.com/EarthScope-Labs/seismic-response) (`tests/data`, commit c3b3e98),
where they are documented in more detail:

* From `real/`: `RESP.IU.ANMO.00.BHZ`, `RESP.IM.ATTU..BHE` (response list), `RESP.Z.CGV..HYZ` and
  `station-3.xml`, taken from the test data of the [evalresp](https://github.com/EarthScope/evalresp)
  project (GNU LGPL v3).
* From `synthetic/`: the lowercase `*.resp` files and `sacpz_II_PFO_BHZ.pz`. They are
  small RESP files covering filter types and code paths the real data does not.
* From `evalresp/`: `RESP.UW.LON9.T1.HAX`, `RESP.XX.GAINFIRST..BHZ`, `RESP.XX.NYQ.00.ZZZ` and the
  `station-*.xml` files, copied from the evalresp test data (GNU LGPL v3): gain-only stages, a
  digital stage normalized above Nyquist, polynomial responses, response lists in StationXML,
  precision, and analog poles and zeros at zero frequency and with excess poles.

`tests/test_response_fixtures.py` checks that rules 430-437 report exactly what
`seismic_response.checks.check_file` finds for each file.
