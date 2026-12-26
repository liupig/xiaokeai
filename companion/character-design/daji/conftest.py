"""Keep standalone PMX import checks out of repository-wide pytest discovery."""

# Each rebuild invokes work/test_import.py directly with local assets and its own DB.
collect_ignore_glob = ["work", "v[0-9]*/work"]
