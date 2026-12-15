# Contributing to Unlisted

Open a focused pull request against develop. Describe the user problem, your changes and the checks you ran. Use fictional data for examples, screenshots and regression tests. For sensitive reports follow SECURITY.md.

Use a clean checkout with Bash, Python 3, Node, OpenSSL and Docker Compose v2. Run bash ci.sh from the repository root. The Docker build runs backend tests with temporary storage and mocked mail. Never point tests at a live campaign. After frontend changes regenerate the standalone demo with python3 demo.py.

Keep sending opt-in. Test changes to scheduling and mail handling for duplicates, uncertain delivery, expired approvals and inbox failures. Keep upstream changes separate and preserve attribution. Contributions are made under the project MIT licence.

Maintainers merge tested changes into main. Bump VERSION, the app and both Compose defaults together. Dispatch the Unlisted workflow on main once per version. Verify the release assets, version tag and latest image before announcing an update.
