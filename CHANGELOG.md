# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [0.1.0] - unreleased

### Added
- `weighted_quintiles`: weighted household consumption quintiles on a household basis (default) or a population basis,
  with cut-points, quintile assignment and a weighted summary.
- Optional `ppp_rate` (local currency per PPP dollar, supplied by the user) to report cut-points and welfare values
  in PPP dollars; quintile membership is unchanged.
- Input validation for missing values, zero and negative weights, negative welfare and invalid columns.
- Tests with synthetic data, an example script, README, MIT license and citation file.
