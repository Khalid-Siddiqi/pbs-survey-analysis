# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-12-01

### Added
- Contributor guide, code of conduct, issue and pull request templates.
- GitHub Actions: tests on every push and pull request; publishing to PyPI when a GitHub release is published.
- Zenodo DOI (10.5281/zenodo.24703079) in the README and CITATION.cff.

### Changed
- Minimum Python version is now 3.10 (Python 3.9 reached end of life in October 2025).

## [0.1.0] - 2026-11-30

### Added
- `weighted_quintiles`: weighted household consumption quintiles on a household basis (default) or a population basis,
  with cut-points, quintile assignment and a weighted summary.
- Optional `ppp_rate` (local currency per PPP dollar, supplied by the user) to report cut-points and welfare values
  in PPP dollars; quintile membership is unchanged.
- Input validation for missing values, zero and negative weights, negative welfare and invalid columns.
- Tests with synthetic data, an example script, README, MIT license and citation file.
