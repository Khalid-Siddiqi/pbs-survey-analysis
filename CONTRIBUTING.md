# Contributing to PBS Survey Analysis

Thank you for helping. Everyone is welcome: economists, students, analysts and programmers. You do not need to be an expert. Fixing a typo in the documentation is a real contribution.

## Ways to contribute

- **Report a bug.** Use the *Bug report* form under [Issues](https://github.com/Khalid-Siddiqi/pbs-survey-analysis/issues/new/choose).
- **Suggest a feature.** Use the *Feature request* form, and say which statistical definition it should follow, with a reference if you can.
- **Improve the documentation or the examples.**
- **Write code.** Issues labelled `good first issue` are small and well described, a good place to start.

## Setting up the project

You need Python 3.10 or newer and Git.

```bash
# 1. Fork the repository on GitHub (button at the top right), then download your fork
git clone https://github.com/<your-username>/pbs-survey-analysis.git
cd pbs-survey-analysis

# 2. Create a virtual environment and install the package with the test tools
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
python -m pip install -e ".[dev]"

# 3. Check that everything works
python -m pytest
```

`-e` installs the package in *editable* mode: your changes to `src/` take effect immediately, without reinstalling.

## Making a change

1. Create a branch: `git checkout -b short-description-of-change`
2. Make the change.
   - Code goes in `src/pbs_survey_analysis/`.
   - Tests go in `tests/`.
3. Add or update tests. Every new behaviour needs a test that uses **synthetic data**.
4. Run `python -m pytest` and make sure all tests pass.
5. Add a line under "Unreleased" in [`CHANGELOG.md`](CHANGELOG.md).
6. Commit, push to your fork, and open a **pull request**. Describe what changed and why.

GitHub runs the tests automatically on every pull request. The maintainer reviews every pull request before it is merged.

## Rules that keep the library trustworthy

- **Never commit PBS microdata,** or any file derived from it. Tests use small, made-up data only.
- **No invented numbers.** Survey variable names, PPP rates, poverty lines and class thresholds are not built into the library. Users supply them, and the documentation explains how.
- **Keep households and individuals separate.** State clearly whether a result is per household or per person, and which weight it uses.
- **Readable code.** Use type hints, a docstring for every public function, and clear error messages. Readable code is better than clever code.
- **Small pull requests.** One change per pull request is easier to review.

## Code of conduct

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## For the maintainer: making a release

1. Update the version in `pyproject.toml` **and** `src/pbs_survey_analysis/__init__.py`. Use 0.1.1 for fixes and 0.2.0 for new features. A published version number can never be reused.
2. Move the "Unreleased" entries in `CHANGELOG.md` under the new version and date, and update `date-released` and `version` in `CITATION.cff`.
3. Commit and push to `main`.
4. On GitHub, go to **Releases → Draft a new release**, create the tag `vX.Y.Z` and publish.

The *Publish to PyPI* workflow then checks that the tag matches the version, runs the tests, builds the package and uploads it to PyPI.
